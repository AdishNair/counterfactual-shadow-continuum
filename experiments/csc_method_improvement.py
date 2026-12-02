"""Archive diagnosis, development selection and fresh SUMO method evaluation."""
import argparse
from collections import defaultdict
from dataclasses import asdict, replace
from itertools import combinations
import json
import math
from pathlib import Path
import shutil
from statistics import mean
import time

from csc.contracts import Config
from csc.os_metrics import process_metrics
from csc.sumo_interventions import ACTION_CHOICES
from experiments.action_transfer_analyze import (
    bootstrap, fit_calibration, gated, prepare, system, uniform,
)
from experiments.action_transfer_models import ResidualPredictor
from experiments.action_transfer_study import ROOT, SAFETY_BYTES, collect, collect_episode, configuration, run
from experiments.sumo_lane_predictor import lane_snapshot, lane_trace, live_snapshot, predict
from experiments.sumo_o5 import environment, seal, sha, write

OPTIONS = {'lane_only': {'travel': False, 'startup': 0}, 'lane_travel': {'startup': 0},
           'lane_startup': {}, 'lane_slow': {'rate': .38}, 'lane_fast': {'rate': .58}}


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def checked(raw, name, hashes):
    path = raw / name
    if sha(path) != hashes[name]:
        raise ValueError(f'artifact hash mismatch: {name}')
    return load(path)


def evidence(raw):
    manifest = load(raw / 'manifest.json')
    if manifest['status'] != 'passed':
        raise ValueError('incomplete collection')
    hashes = manifest['sha256']
    rows, spec = (checked(raw, n, hashes) for n in ('dataset.json', 'frozen.json'))
    expected = {(e['episode_id'], e['seed'], e['split'], epoch)
                for e in spec['episodes'] for epoch in range(spec['windows_per_episode'])}
    actual = {(r['episode_id'], r['seed'], r['split'], r['epoch']) for r in rows}
    if expected != actual or len(rows) != len(expected):
        raise ValueError('invalid episode denominator')
    return rows, spec, hashes


def by_episode(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row['episode_id']].append(row)
    return groups


def augment(raw, rows, hashes, frozen_model=None):
    for row in rows:
        window = raw / row['episode_id'] / f"window-{row['epoch']}"
        snapshot_path = window / 'state.xml'
        if sha(snapshot_path) != row['snapshot_sha256'] or row['snapshot_sha256'] != hashes[snapshot_path.relative_to(raw).as_posix()]:
            raise ValueError('decision snapshot hash mismatch')
        snapshot = lane_snapshot(snapshot_path)
        lanes, pending = snapshot
        s = row['state']
        counts = [sum(speed < .1 for side in pair for _, speed in lanes[side]) for pair in ('NS', 'EW')]
        if counts != [s['queue_ns'], s['queue_ew']] or sum(pending.values()) != s['policy_context']['pending_at_capture']:
            raise ValueError('lane projection disagrees with authoritative captured counts')
        row['lane_snapshot'] = snapshot
        for model, opts in OPTIONS.items():
            row['predictions'][model] = predict(s, snapshot, **opts)
        if frozen_model is not None:
            live = checked(raw, (window / 'decision-model.json').relative_to(raw).as_posix(), hashes)
            if (live['anchor_hash'] != row['anchor']['snapshot_id'] or live['model'] != frozen_model or
                    live['at'] >= row['reference_completed_at'] or
                    live['predictions'] != row['predictions'][frozen_model] or
                    not row['authoritative_trajectory_preserved']):
                raise ValueError('offline reconstruction disagrees with captured online prediction')


def best(pred):
    return max(ACTION_CHOICES, key=pred.__getitem__)


def sign(x):
    return (x > 1e-9) - (x < -1e-9)


def metrics(rows, predictions):
    absolute, differential, positive, regret, pred_delta, actual_delta = [], [], [], [], [], []
    ranking, balanced = [], defaultdict(list)
    action_mae = defaultdict(list)
    for r, pred in zip(rows, predictions, strict=True):
        ref = r['reference']
        p = r['production_action']
        regret.append(max(ref.values()) - ref[best(pred)])
        alt = max((a for a in ACTION_CHOICES if a != p), key=pred.__getitem__)
        pred_delta.append(pred[alt] - pred[p])
        actual_delta.append(ref[alt] - ref[p])
        for a in ACTION_CHOICES:
            error = abs(pred[a] - ref[a])
            absolute.append(error)
            action_mae[a].append(error)
            if a == p:
                continue
            d, t = pred[a] - pred[p], ref[a] - ref[p]
            differential.append(abs(d - t))
            if sign(t):
                balanced[sign(t)].append(sign(d) == sign(t))
            if sign(d) > 0:
                positive.append(sign(t) < 0)
        for a, b in combinations(ACTION_CHOICES, 2):
            t, d = sign(ref[a] - ref[b]), sign(pred[a] - pred[b])
            if t:
                ranking.append(.5 if not d else float(d == t))
    return dict(windows=len(rows), mae=mean(absolute), mae_by_action={a: mean(v) for a, v in action_mae.items()},
                differential_mae=mean(differential), pairwise_accuracy=mean(ranking) if ranking else None,
                beneficial_recall=mean(balanced[1]) if balanced[1] else None,
                harmful_recall=mean(balanced[-1]) if balanced[-1] else None,
                false_positive_harm=sum(positive), positive_predictions=len(positive),
                regret=mean(regret), predicted_best_alternative_advantage=mean(pred_delta),
                reference_best_predicted_alternative_advantage=mean(actual_delta))


def selected(r, pred):
    p = r['production_action']
    a = max((a for a in ACTION_CHOICES if a != p), key=pred.__getitem__)
    return a, pred[a] - pred[p], r['reference'][a] - r['reference'][p]


def scale(r, a, action_aware):
    if not action_aware:
        return 1.
    return 1 + abs(ACTION_CHOICES.index(a) - ACTION_CHOICES.index(r['production_action'])) / 4


def gate_threshold(calibration, model, method):
    groups = by_episode(calibration)
    scores = []
    for episode, rows in groups.items():
        if method.startswith('decision'):
            rows = [rows[int(uniform('epoch:' + episode) * len(rows))]]
        residuals = []
        for r in rows:
            a, d, truth = selected(r, r['predictions'][model])
            residuals.append((d - truth) / scale(r, a, method == 'decision_action'))
        scores.append(max(residuals))
    rank = math.ceil(.8 * (len(scores) + 1))
    return max(0., sorted(scores)[rank - 1]) if rank <= len(scores) else math.inf


def gate_result(rows, choices):
    advised, gains, violations = [], [], []
    groups = defaultdict(list)
    for r, (take, truth, violation) in zip(rows, choices, strict=True):
        gain = truth if take else 0.
        gains.append(gain)
        groups[r['episode_id']].append(gain)
        if take:
            advised.append(truth)
        if violation is not None:
            violations.append(violation)
    return dict(coverage=len(advised) / len(rows), advised=len(advised),
                harmful=sum(v < -1e-9 for v in advised), harm_per_advised=mean(v < -1e-9 for v in advised) if advised else None,
                harm_per_all=sum(v < -1e-9 for v in advised) / len(rows), utility=mean(gains),
                utility_ci=bootstrap([mean(v) for v in groups.values()]),
                violations=sum(violations) if violations else None, violation_denominator=len(violations))


GATE_CANDIDATES = ('fixed_30', 'selected_episode', 'decision', 'decision_action')


def candidate_choices(rows, calibration, model):
    scores = sorted((selected(r, r['predictions'][model])[1], uniform(r['row_id'])) for r in calibration)
    fixed = scores[-math.ceil(.30 * len(scores))]
    methods = {}
    thresholds = {}
    for method in ('positive', *GATE_CANDIDATES):
        q = gate_threshold(calibration, model, method) if method.startswith(('decision', 'selected')) else None
        thresholds[method] = q if q is not None else max(0., fixed[0]) if method == 'fixed_30' else 0.
        choices = []
        for r in rows:
            a, d, truth = selected(r, r['predictions'][model])
            if q is not None:
                bound = q * scale(r, a, method == 'decision_action')
                choices.append((d > bound, truth, d - truth > bound))
            else:
                choices.append((d > 0 and (method == 'positive' or (d, uniform(r['row_id'])) >= fixed), truth, None))
        methods[method] = choices
    return methods, thresholds


def gates(rows, calibration, model, old):
    methods, thresholds = candidate_choices(rows, calibration, model)
    methods['production'] = [(False, 0., None)] * len(rows)
    c, sys = old
    for r, f in prepare(rows, sys):
        choice = gated(r, f, 'full', c)
        p = r['production_action']
        truth = r['reference'][choice['action']] - r['reference'][p]
        violation = any(x['predicted_advantage'] - (r['reference'][x['action']] - r['reference'][p]) > x['bound']
                        for x in choice['certificate']['candidates'])
        methods.setdefault('original', []).append((choice['advised'], truth, violation))
    return {k: dict(gate_result(rows, v), threshold=thresholds.get(k))
            for k, v in methods.items()}


def choose_gate(calibration, model):
    rows, choices = [], defaultdict(list)
    for ep, holdout in by_episode(calibration).items():
        fitted = [r for r in calibration if r['episode_id'] != ep]
        decisions, _ = candidate_choices(holdout, fitted, model)
        rows.extend(holdout)
        for method in GATE_CANDIDATES:
            choices[method].extend(decisions[method])
    results = {method: gate_result(rows, choices[method]) for method in GATE_CANDIDATES}
    active = [m for m in GATE_CANDIDATES if results[m]['coverage'] > 0]
    return max(active, key=lambda m: results[m]['utility'], default='production'), results


def dynamics(raw, rows, conditions, hashes):
    values = defaultdict(list)
    for r in rows:
        window = f"{r['episode_id']}/window-{r['epoch']}"
        refs = {a: checked(raw, f'{window}/{a}-reference.json', hashes)['trace'] for a in ACTION_CHOICES}
        models = {c: {v['action']: v['trace'] for v in checked(raw, f'{window}/{c}-workers.json', hashes)['results']}
                  for c in conditions}
        for a, trace in refs.items():
            lane = lane_trace(r['state'], r['lane_snapshot'], a)
            previous = None
            for i, t in enumerate(trace):
                incoming = {vid for vid, v in t['vehicles'].items() if v['lane'].endswith('_in_0')}
                crossing = None if previous is None else len(previous - incoming)
                previous = incoming
                for c, model in models.items():
                    m = model[a][i]
                    values[(r['split'], c, a)].append((m['queue_ns'] + m['queue_ew'] - t['queue_ns'] - t['queue_ew'] - t['pending_insertions'],
                        m['predicted_departures'], t['pending_insertions'], crossing, t['colour']))
                ns, ew, served = lane[i]
                values[(r['split'], 'lane_startup', a)].append((ns + ew - t['queue_ns'] - t['queue_ew'] - t['pending_insertions'],
                    served, t['pending_insertions'], crossing, t['colour']))
    return {'/'.join(k): dict(queue_time_mae=mean(abs(v[0]) for v in rows), queue_bias=mean(v[0] for v in rows),
                               estimated_service_per_tick=mean(v[1] for v in rows if v[3] is not None),
                               reference_crossings_per_tick=mean(v[3] for v in rows if v[3] is not None),
                               estimated_transition_service=sum(v[1] for v in rows if v[4] != 'green'),
                               reference_transition_crossings=sum(v[3] or 0 for v in rows if v[4] != 'green'),
                               pending_per_tick=mean(v[2] for v in rows))
            for k, rows in values.items()}


def analyse(raw, output, development=None):
    rows, spec, hashes = evidence(raw)
    augment(raw, rows, hashes, spec.get('selected_model'))
    history = rows
    if development is not None:
        if spec['development_manifest_sha256'] != sha(development / 'manifest.json'):
            raise ValueError('wrong frozen development source')
        history, _, historic_hashes = evidence(development)
        augment(development, history, historic_hashes)
        if {r['seed'] for r in rows} & {r['seed'] for r in history}:
            raise ValueError('fresh evaluation shares development seeds')
    training = [r for r in history if r['split'] == 'train']
    calibration = [r for r in history if r['split'] == 'calibration']
    models = tuple(spec['conditions']) + tuple(OPTIONS)
    residuals = {k: ResidualPredictor(training, k) for k in models}
    selection = {k: metrics(calibration, [r['predictions'][k] for r in calibration]) for k in OPTIONS}
    # Rank by policy regret first, using advantage error only to break a tie.
    model = min(selection, key=lambda k: (selection[k]['regret'], selection[k]['differential_mae']))
    gate, gate_selection = choose_gate(calibration, model)
    if development is not None and (spec['selected_model'], spec['selected_gate']) != (model, gate):
        raise ValueError('frozen method differs from development selection')
    old = system(training, 'common_mild')
    old_gate = fit_calibration(prepare(calibration, old), old, 'full', sha((development or raw) / 'dataset.json'))
    report = dict(status='exploratory' if development is None else 'fresh-seed evaluation',
                  input_sha256=sha(raw / 'manifest.json'), development_sha256=sha((development or raw) / 'manifest.json'),
                  selected_model=model, selection=selection, selected_gate=gate, gate_selection=gate_selection, splits={},
                  dynamics=dynamics(raw, rows, spec['conditions'], hashes) if development is None else None)
    for split in sorted({r['split'] for r in rows}):
        if development is not None and split not in ('test', 'shift'):
            raise ValueError('unexpected fresh split')
        cohort = [r for r in rows if r['split'] == split]
        predictions = {k: [r['predictions'][k] for r in cohort] for k in models}
        predictions.update({k + '_residual': [fit.predict(r, exclude_episode=r['episode_id']) for r in cohort]
                            for k, fit in residuals.items()})
        scores = {k: metrics(cohort, v) for k, v in predictions.items()}
        paired = {}
        for k in ('common_mild', 'common_mild_residual'):
            groups = defaultdict(list)
            for r, estimate, base in zip(cohort, predictions[model], predictions[k], strict=True):
                ref = r['reference']
                groups[r['episode_id']].append(ref[best(estimate)] - ref[best(base)])
            diffs = [mean(v) for v in groups.values()]
            paired[k] = dict(regret_reduction=mean(diffs), ci95=bootstrap(diffs))
        report['splits'][split] = dict(predictors=scores, paired=paired,
            epochs={i: {k: metrics([r for r in cohort if r['epoch'] == i],
                                    [p for r, p in zip(cohort, v, strict=True) if r['epoch'] == i])
                        for k, v in predictions.items()} for i in range(3)},
            gates=gates(cohort, calibration, model, (old_gate, old)) if split in ('test', 'shift') else None)
    output.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(__file__, output / 'analysis.py')
    shutil.copyfile(Path(__file__).with_name('sumo_lane_predictor.py'), output / 'predictor.py')
    write(output / 'report.json', report)
    seal(output, 'passed')
    print(json.dumps(dict(output=str(output), model=model)))


def freeze(development, report_path, output):
    report = load(report_path)
    if report['status'] != 'exploratory' or report['input_sha256'] != sha(development / 'manifest.json'):
        raise ValueError('development report source mismatch')
    for name, hashed in load(report_path.parent / 'manifest.json')['sha256'].items():
        if sha(report_path.parent / name) != hashed:
            raise ValueError('development report changed')
    _, _, env = environment()
    output.mkdir(parents=True, exist_ok=False)
    source_names = load(development / 'frozen.json')['source_sha256']
    sources = [ROOT / name for name in source_names if name.startswith(('csc/', 'experiments/'))]
    sources += [Path(__file__).resolve(), Path(__file__).resolve().with_name('sumo_lane_predictor.py')]
    hashes = {}
    for source in sources:
        rel = source.relative_to(ROOT).as_posix()
        target = output / 'source' / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        hashes[rel] = sha(target)
    episodes = [dict(episode_id=f'method-{split}-{i:02}', split=split, seed=base + i)
                for split, base in (('test', 751000), ('shift', 752000)) for i in range(12)]
    config = replace(configuration('common_mild'), max_shadow_slots=1).validate()
    write(output / 'frozen.json', dict(version='csc-method-improvement-v1', environment=env,
        source_sha256=hashes, episodes=episodes, windows_per_episode=3, horizon_s=40,
        conditions=['common_mild'], configuration={'common_mild': asdict(config)},
        collector_module='experiments.csc_method_improvement',
        selected_model=report['selected_model'], selected_gate=report['selected_gate'], development_report_sha256=sha(report_path),
        development_manifest_sha256=sha(development / 'manifest.json'), timeout_s=600,
        minimum_memory_bytes=SAFETY_BYTES, startup_reserve_bytes=384 * 1024**2,
        protocol=dict(primary='paired mean episode top-action regret versus original common_mild residual on test',
                      secondary='shift, analytical baseline, other predictors and gates descriptive',
                      uncertainty='paired whole-episode percentile bootstrap, 5000 replicates',
                      candidates=OPTIONS, gate_alpha=.2, fixed_coverage=.30, reference='H40 exact SUMO replay',
                      gates='fixed before collection; independent ID-hash epoch per calibration episode for decision quantile')))


def episode(output, episode_id):
    spec = load(output / 'frozen.json')
    case = next(e for e in spec['episodes'] if e['episode_id'] == episode_id)
    model = spec['selected_model']

    def probe(window, anchor, state, physical, prod, ref):
        values = predict(asdict(state), live_snapshot(physical), **OPTIONS[model])
        write(window / 'decision-model.json', dict(model=model, anchor_hash=anchor.snapshot_id,
             predictions=values, at=time.time(), controller=process_metrics(),
             production_sumo=process_metrics(prod._process.pid), reference_sumo=process_metrics(ref._process.pid)))

    binary, _, _ = environment()
    collect_episode(output, case, binary, output / 'network.net.xml',
                    {k: Config(**v).validate() for k, v in spec['configuration'].items()}, probe)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('analyse', 'freeze', 'collect', 'run', 'episode'))
    parser.add_argument('--raw', type=Path)
    parser.add_argument('--development', type=Path)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--frozen', type=Path)
    parser.add_argument('--episode-id')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'analyse':
        analyse(args.raw, args.output, args.development)
    elif args.command == 'freeze':
        freeze(args.development, args.report, args.output)
    elif args.command == 'collect':
        collect(args.frozen, args.output)
    elif args.command == 'run':
        run(args.output)
    else:
        episode(args.output, args.episode_id)
