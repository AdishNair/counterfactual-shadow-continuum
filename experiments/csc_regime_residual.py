"""Fresh-seed evaluation of regime-balanced residual correction and advice."""
import argparse
from dataclasses import asdict, replace
import math
from pathlib import Path
import random
import shutil
from statistics import mean
import time

from csc.contracts import Config
from csc.os_metrics import process_metrics
from experiments.action_transfer_analyze import bootstrap, fit_calibration, prepare, system, uniform
from experiments.action_transfer_models import ResidualPredictor
from experiments.action_transfer_study import ROOT, SAFETY_BYTES, collect, collect_episode, configuration, run
from experiments.csc_method_improvement import (
    OPTIONS, augment, best, checked, choose_gate, evidence, gate_threshold, gates, load, metrics, scale, selected,
)
from experiments.sumo_lane_predictor import live_snapshot, predict
from experiments.sumo_o5 import environment, seal, sha, write


def features(row, name, values):
    return {k: row[k] for k in ('row_id', 'episode_id', 'epoch', 'state', 'production_action')} | {
        'predictions': {name: values}}


def training_row(row, name):
    return features(row, name, row['predictions'][name]) | {'reference': row['reference']}


def materialize(rows, fit):
    return [dict(r, predictions=r['predictions'] | {'corrected': fit.predict(r)}) for r in rows]


def freeze(raw, output):
    rows, old_spec, hashes = evidence(raw)
    augment(raw, rows, hashes)
    train = [r for r in rows if r['split'] == 'train']
    shifted = sorted((r for r in rows if r['split'] == 'shift'), key=lambda r: (r['seed'], r['epoch']))
    ordinary_cal = [r for r in rows if r['split'] == 'calibration']
    fit_shift, cal_shift = shifted[:36], shifted[36:]
    if {r['episode_id'] for r in fit_shift} & {r['episode_id'] for r in cal_shift}:
        raise ValueError('shift cohorts must split on episode boundaries')
    selection = {}
    for name in (*OPTIONS, 'common_mild', 'common_strong', 'action_strong'):
        for balance in (False, True):
            pool = train + (fit_shift if balance else [])
            fit = ResidualPredictor(pool, name)
            selection[name, balance] = {tag: metrics(cohort, [fit.predict(r) for r in cohort])
                                        for tag, cohort in [('ordinary', ordinary_cal), ('shift', cal_shift)]}
    # Analytical baselines are compared on the same splits. Select a lane model for the
    # predeclared lane-feature intervention and weight the two traffic regimes equally.
    def rank(key):
        scores = selection[key].values()
        return mean(m['regret'] for m in scores), mean(m['differential_mae'] for m in scores)

    name, balance = min((k for k in selection if k[0] in OPTIONS), key=rank)
    training = [training_row(r, name) for r in train + (fit_shift if balance else [])]
    fit = ResidualPredictor(training, name)
    calibration = materialize([training_row(r, name) for r in ordinary_cal + cal_shift], fit)
    gate, gate_selection = choose_gate(calibration, 'corrected')
    _, _, env = environment()
    output.mkdir(parents=True, exist_ok=False)
    sources = [ROOT / n for n in old_spec['source_sha256'] if n.startswith(('csc/', 'experiments/'))]
    sources += [Path(__file__).resolve().with_name(n) for n in
                ('csc_regime_residual.py', 'csc_method_improvement.py', 'sumo_lane_predictor.py')]
    source_hashes = {}
    for source in sources:
        rel = source.relative_to(ROOT).as_posix()
        target = output / 'source' / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        source_hashes[rel] = sha(target)
    config = replace(configuration('common_mild'), max_shadow_slots=1).validate()
    episodes = [dict(episode_id=f'residual-{split}-{i:02}', split=split, seed=base + i)
                for split, base in [('test', 753000), ('shift', 754000)] for i in range(12)]
    write(output / 'frozen.json', dict(version='csc-regime-residual-v1', environment=env, source_sha256=source_hashes,
        episodes=episodes, windows_per_episode=3, horizon_s=40, conditions=['common_mild'],
        configuration={'common_mild': asdict(config)}, collector_module='experiments.csc_regime_residual',
        development_manifest_sha256=sha(raw / 'manifest.json'), lane_model=name, balanced=balance,
        training=training, calibration=calibration, gate=gate, gate_selection=gate_selection,
        development={f'{n}/{b}': v for (n, b), v in selection.items()}, timeout_s=600,
        minimum_memory_bytes=SAFETY_BYTES, startup_reserve_bytes=384 * 1024**2,
        protocol=dict(primary='equal-weight mean of ordinary and shifted episode regret reduction versus original common_mild residual',
                      secondary='regime effects, ordinary-trained scalar and lane baselines, and nonactuating gate estimates',
                      uncertainty='5000 paired bootstrap draws, stratified by regime for primary outcome',
                      gate='empirical leave-one-episode-out net utility for selection, then refit thresholds on all calibration episodes',
                      reference='H40 exact SUMO intervention and production-action replay, baseline via one bounded worker')))
    print(f'Frozen model {name}, balanced={balance}, gate={gate}', flush=True)


def threshold(calibration, gate):
    if gate == 'fixed_30':
        scores = sorted((selected(r, r['predictions']['corrected'])[1], uniform(r['row_id'])) for r in calibration)
        return scores[-math.ceil(.30 * len(scores))]
    if gate == 'production':
        return None
    return gate_threshold(calibration, 'corrected', gate)


def advice(pred, production, row_id, gate, operating_point):
    a = max((a for a in pred if a != production), key=pred.__getitem__)
    advantage = pred[a] - pred[production]
    if gate == 'production' or advantage <= 0:
        return None
    if gate == 'fixed_30':
        return a if (advantage, uniform(row_id)) >= operating_point else None
    bound = operating_point * scale({'production_action': production}, a, gate == 'decision_action')
    return a if advantage > bound else None


def episode(output, episode_id):
    spec = load(output / 'frozen.json')
    case = next(e for e in spec['episodes'] if e['episode_id'] == episode_id)
    name = spec['lane_model']
    fit = ResidualPredictor(spec['training'], name)
    gate = spec['gate']
    operating_point = threshold(spec['calibration'], gate)

    def probe(window, anchor, state, physical, prod, ref):
        raw = predict(asdict(state), live_snapshot(physical), **OPTIONS[name])
        # Neighbor context uses only captured fields. Identifiers and the factual action
        # are irrelevant to this predictor, which estimates all legal actions.
        corrected = fit.predict(dict(state=asdict(state), predictions={name: raw}))
        queues = {'NS_GREEN': state.queue_ns, 'EW_GREEN': state.queue_ew}
        p = 'KEEP' if queues[state.signal_phase] >= max(queues.values()) else 'SWITCH_NOW'
        row_id = f"{episode_id}:{window.name.rsplit('-', 1)[1]}"
        chosen = advice(corrected, p, row_id, gate, operating_point)
        write(window / 'decision-model.json', dict(anchor_hash=anchor.snapshot_id, predictions=corrected,
              advised_action=chosen, production_action=p,
              at=time.time(), controller=process_metrics(), production_sumo=process_metrics(prod._process.pid),
              reference_sumo=process_metrics(ref._process.pid)))

    binary, _, _ = environment()
    collect_episode(output, case, binary, output / 'network.net.xml',
                    {k: Config(**v).validate() for k, v in spec['configuration'].items()}, probe)


def analyse(raw, development, output):
    rows, spec, hashes = evidence(raw)
    history, _, _ = evidence(development)
    if spec['development_manifest_sha256'] != sha(development / 'manifest.json') or (
            {r['seed'] for r in rows} & {r['seed'] for r in history}):
        raise ValueError('invalid development source or overlapping seeds')
    name = spec['lane_model']
    augment(raw, rows, hashes)
    fit = ResidualPredictor(spec['training'], name)
    rows = materialize(rows, fit)
    gate = spec['gate']
    operating_point = threshold(spec['calibration'], gate)
    memory = []
    for r in rows:
        window = raw / r['episode_id'] / f"window-{r['epoch']}"
        d = checked(raw, (window / 'decision-model.json').relative_to(raw).as_posix(), hashes)
        expected = advice(r['predictions']['corrected'], r['production_action'], r['row_id'], gate, operating_point)
        if (d['anchor_hash'] != r['anchor']['snapshot_id'] or d['at'] >= r['reference_completed_at'] or
                d['production_action'] != r['production_action'] or d['advised_action'] != expected or
                d['predictions'] != r['predictions']['corrected'] or not r['authoritative_trajectory_preserved']):
            raise ValueError('live prediction or authority verification failed')
        parts = [d[k]['rss_bytes'] for k in ('controller', 'production_sumo', 'reference_sumo')]
        if all(v is not None for v in parts):
            memory.append(sum(parts))
    original = system([r for r in history if r['split'] == 'train'], 'common_mild')
    old_calibration = [r for r in history if r['split'] == 'calibration']
    certificate = fit_calibration(prepare(old_calibration, original), original, 'full', sha(development / 'dataset.json'))
    split_results, primary = {}, []
    for split in ('test', 'shift'):
        cohort = [r for r in rows if r['split'] == split]
        methods = {k: [r['predictions'][k] for r in cohort] for k in ('common_mild', name, 'corrected')}
        methods['original_residual'] = [original['predictor'].predict(r) for r in cohort]
        differences = {}
        for r, estimate, baseline in zip(cohort, methods['corrected'], methods['original_residual'], strict=True):
            ref = r['reference']
            differences.setdefault(r['episode_id'], []).append(ref[best(estimate)] - ref[best(baseline)])
        primary.append([mean(v) for v in differences.values()])
        split_results[split] = dict(predictors={m: metrics(cohort, p) for m, p in methods.items()},
            gates=gates(cohort, spec['calibration'], 'corrected', (certificate, original)),
            regret_reduction=mean(primary[-1]), regret_reduction_ci95=bootstrap(primary[-1]))
    rng = random.Random(1981)
    draws = sorted(mean(mean(rng.choices(v, k=len(v))) for v in primary) for _ in range(5000))
    output.mkdir(parents=True, exist_ok=False)
    write(output / 'report.json', dict(source_sha256=sha(Path(__file__)), raw_manifest_sha256=sha(raw / 'manifest.json'),
        selected_lane_model=name, gate=spec['gate'], regime_results=split_results,
        primary_regret_reduction=mean(map(mean, primary)), primary_ci95=[draws[124], draws[4874]],
        peak_controller_and_sumo_sampled_rss_bytes=max(memory, default=None)))
    seal(output, 'passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('freeze', 'collect', 'run', 'episode', 'analyse'))
    for name in ('output', 'raw', 'development', 'frozen'):
        parser.add_argument('--' + name, type=Path, required=name == 'output')
    parser.add_argument('--episode-id')
    args = parser.parse_args()
    if args.command == 'freeze':
        freeze(args.development, args.output)
    elif args.command == 'collect':
        collect(args.frozen, args.output)
    elif args.command == 'run':
        run(args.output)
    elif args.command == 'episode':
        episode(args.output, args.episode_id)
    else:
        analyse(args.raw, args.development, args.output)
