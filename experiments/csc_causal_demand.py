"""Causal intended-arrival demand estimate and bounded development comparison."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
from statistics import mean

from experiments.action_transfer_analyze import bootstrap
from experiments.action_transfer_models import ResidualPredictor
from experiments.action_transfer_study import ROOT
from experiments.csc_method_improvement import (
    OPTIONS, augment, best, checked, evidence, load, metrics,
)
from experiments.sumo_lane_predictor import predict
from experiments.sumo_o5 import seal, sha, write

WINDOW = 20
SIDES = ('N', 'S', 'E', 'W')
MODELS = ('insertion', 'demand', 'blend')
EPOCHS = (0, 1, 2)


def due_tick(vehicle_id):
    """Decode the tick a SUMO vehicle ID was originally due on."""
    side, dash, tick = vehicle_id.rpartition('-')
    if not dash or side not in SIDES or not tick.isdigit():
        raise ValueError(f'invalid encoded vehicle identity: {vehicle_id!r}')
    return int(tick)


def observed_ids(trace, anchor_time, window=WINDOW):
    """Deduplicated IDs from the completed simulator steps up to the anchor.

    Past-input contract: `trace` is the factual trace of the production window
    immediately preceding the decision, never the current window or a schedule.
    Rows must be contiguous, integral step-end times through anchor_time.
    The row at anchor_time is already observed and includes insertions due on
    the previous tick. This aligns with the insertion baseline's last 20 rows.
    Pending vehicles persist across ticks, so the union deduplicates by ID.
    """
    if type(anchor_time) is not int or type(window) is not int or window < 1:
        raise ValueError('invalid demand window')
    times = [row.get('time') for row in trace]
    if any(type(t) not in (int, float) or not math.isfinite(t) or t != int(t) for t in times):
        raise ValueError('non-integral trace time')
    if not times or [int(t) for t in times] != list(range(int(times[0]), anchor_time + 1)):
        raise ValueError('trace is not a contiguous past window ending at the anchor')
    if len(trace) < window:
        raise ValueError('trace lacks the exact preceding tick window')
    ids = set()
    for row in trace[-window:]:
        if not isinstance(row.get('inserted'), list) or not isinstance(row.get('pending_ids'), list):
            raise ValueError('trace row lacks observed vehicle IDs')
        ids.update(row['inserted'])
        ids.update(row['pending_ids'])
    return ids


def demand_rates(trace, anchor_time, window=WINDOW):
    """Intended arrivals per tick by axis within [anchor_time-window, anchor_time).

    Each observed ID counts once and only when its encoded due tick lies inside
    the interval, so overdue insertions and vehicles not yet due are excluded.
    """
    start = anchor_time - window
    counts = dict.fromkeys(SIDES, 0)
    for vehicle_id in observed_ids(trace, anchor_time, window):
        due = due_tick(vehicle_id)
        if start <= due < anchor_time:
            counts[vehicle_id[0]] += 1
    return [(counts['N'] + counts['S']) / window, (counts['E'] + counts['W']) / window]


def anchored_rates(state):
    """Captured insertion rate over the anchor's preceding 20 ticks."""
    anchored = [float(x) for x in state['recent_arrivals']]
    if len(anchored) != 2 or any(not math.isfinite(x) or x < 0 for x in anchored):
        raise ValueError('invalid anchored insertion rates')
    return anchored


def intended_rates(state, previous_trace, epoch, window=WINDOW):
    """Demand rates for a decision row; epoch 0 reuses anchored insertions.

    Historical warmup traces are absent from the archive, so epoch 0 has no
    preceding production window and falls back exactly to the captured rate.
    """
    if type(epoch) is not int or epoch not in EPOCHS:
        raise ValueError('invalid decision epoch')
    if epoch == 0:
        if previous_trace:
            raise ValueError('epoch 0 has no archived preceding production window')
        return anchored_rates(state)
    if not previous_trace:
        raise ValueError('missing preceding production trace')
    anchor_time = state['policy_context']['observed_at']
    if previous_trace[-1].get('time') != anchor_time:
        raise ValueError('preceding trace does not end at the decision boundary')
    return demand_rates(previous_trace, anchor_time, window)


def rate_variants(state, previous_trace, epoch):
    """Anchored insertion, causal demand and their fixed 50/50 blend."""
    insertion = anchored_rates(state)
    demand = intended_rates(state, previous_trace, epoch)
    return {'insertion': insertion, 'demand': demand,
            'blend': [(a + b) / 2 for a, b in zip(insertion, demand, strict=True)]}


def rates_for(raw, row, hashes, inputs):
    """Checked demand rates for one row; the parsed factual trace is not retained."""
    if row['epoch'] == 0:
        previous = []
    else:
        name = f"{row['episode_id']}/window-{row['epoch'] - 1}/factual.json"
        previous = checked(raw, name, hashes)['trace']
        inputs[name] = hashes[name]
    return rate_variants(row['state'], previous, row['epoch'])


def materialize(rows, rates):
    """Recompute lane_fast predictions and demand gaps under each rate variant."""
    materialized = {name: [] for name in MODELS}
    gaps = {}
    for row in rows:
        variants = rates[row['row_id']]
        for name, values in variants.items():
            state = dict(row['state'], recent_arrivals=values)
            materialized[name].append(dict(row, state=state, predictions=row['predictions'] | {
                'lane_fast': predict(state, row['lane_snapshot'], **OPTIONS['lane_fast'])}))
        gaps[row['row_id']] = (variants['demand'][0] - variants['insertion'][0],
                               variants['demand'][1] - variants['insertion'][1])
    return materialized, gaps


def gap_summary(values):
    return dict(rows=len(values), signed_ns=mean(v[0] for v in values),
                signed_ew=mean(v[1] for v in values), absolute_ns=mean(abs(v[0]) for v in values),
                absolute_ew=mean(abs(v[1]) for v in values),
                absolute_total=mean(abs(v[0]) + abs(v[1]) for v in values))


def regret_difference(rows, candidate, baseline):
    """Episode-paired top-action regret difference: candidate minus baseline."""
    groups = defaultdict(list)
    for row, estimate, base in zip(rows, candidate, baseline, strict=True):
        groups[row['episode_id']].append(row['reference'][best(base)] - row['reference'][best(estimate)])
    values = [mean(v) for _, v in sorted(groups.items())]
    return dict(episodes=len(values), windows=sum(len(v) for v in groups.values()),
                regret_difference=mean(values), ci95=bootstrap(values),
                candidate_better_windows=sum(x < -1e-9 for v in groups.values() for x in v),
                candidate_worse_windows=sum(x > 1e-9 for v in groups.values() for x in v))


def analyse(raw, freeze, output):
    raw, freeze, output = Path(raw), Path(freeze), Path(output)
    for archive in (raw, freeze):
        if output.resolve() == archive.resolve() or archive.resolve() in output.resolve().parents:
            raise ValueError('output must be a new directory outside immutable archives')
    rows, spec, hashes = evidence(raw)
    frozen = load(freeze / 'frozen.json')
    if (frozen.get('lane_model') != 'lane_fast' or
            frozen.get('development_manifest_sha256') != sha(raw / 'manifest.json')):
        raise ValueError('frozen baseline does not match this development archive')
    by_id = {row['row_id']: row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError('duplicate development rows')
    fit_ids = [row['row_id'] for row in frozen['training']]
    evaluation_ids = [row['row_id'] for row in frozen['calibration']]
    if set(fit_ids) & set(evaluation_ids) or len(set(fit_ids + evaluation_ids)) != len(fit_ids) + len(evaluation_ids):
        raise ValueError('overlapping fitting and evaluation rows')
    shifted = sorted(e['episode_id'] for e in spec['episodes'] if e['split'] == 'shift')
    expected_fit = {e['episode_id'] for e in spec['episodes'] if e['split'] == 'train'} | set(shifted[:12])
    expected_evaluation = {e['episode_id'] for e in spec['episodes'] if e['split'] == 'calibration'} | set(shifted[12:])
    if {by_id[i]['episode_id'] for i in fit_ids} != expected_fit:
        raise ValueError('fitting cohort must be historical train plus the first 12 shifted episodes')
    if {by_id[i]['episode_id'] for i in evaluation_ids} != expected_evaluation:
        raise ValueError('evaluation cohort must be historical calibration plus the remaining shifted episodes')
    test_ids = {e['episode_id'] for e in spec['episodes'] if e['split'] == 'test'}
    selected = [by_id[i] for i in fit_ids + evaluation_ids]
    if {row['split'] for row in selected} - {'train', 'calibration', 'shift'} or any(
            row['episode_id'] in test_ids for row in selected):
        raise ValueError('historical test rows must be excluded before snapshot loading and features')
    inputs = {'manifest.json': sha(raw / 'manifest.json'), 'dataset.json': hashes['dataset.json'],
              'frozen.json': hashes['frozen.json'], 'freeze/frozen.json': sha(freeze / 'frozen.json')}
    augment(raw, selected, hashes)
    for row in selected:
        name = f"{row['episode_id']}/window-{row['epoch']}/state.xml"
        inputs[name] = hashes[name]
    for cohort in ('training', 'calibration'):
        for expected in frozen[cohort]:
            row = by_id[expected['row_id']]
            if (row['state'] != expected['state'] or row['production_action'] != expected['production_action'] or
                    row['reference'] != expected['reference'] or
                    row['predictions']['lane_fast'] != expected['predictions']['lane_fast']):
                raise ValueError('recomputed lane_fast baseline differs from the frozen baseline')
    rates = {row['row_id']: rates_for(raw, row, hashes, inputs) for row in selected}
    if any(name.startswith(tuple(f'{episode}/' for episode in test_ids)) for name in inputs):
        raise ValueError('consumed inputs include historical test-split artifacts')
    materialized, gaps = materialize(selected, rates)
    index = {name: {row['row_id']: row for row in materialized[name]} for name in MODELS}
    training = {name: [index[name][i] for i in fit_ids] for name in MODELS}
    evaluation = {name: [index[name][i] for i in evaluation_ids] for name in MODELS}
    fits = {name: ResidualPredictor(training[name], 'lane_fast') for name in MODELS}
    estimates = {name: {i: p for i, p in zip(evaluation_ids,
                                             (fits[name].predict(r) for r in evaluation[name]), strict=True)}
                 for name in MODELS}
    baseline_fit = ResidualPredictor(frozen['training'], 'lane_fast')
    baseline = {i: baseline_fit.predict(r) for i, r in zip(evaluation_ids, evaluation['insertion'], strict=True)}
    if estimates['insertion'] != baseline:
        raise ValueError('matched insertion-rate baseline refit differs from the frozen baseline')
    regimes = {'ordinary': [i for i in evaluation_ids if by_id[i]['split'] == 'calibration'],
               'shift': [i for i in evaluation_ids if by_id[i]['split'] == 'shift']}
    report_rows = {i: by_id[i] for i in evaluation_ids}

    def scores(ids):
        return {name: metrics([report_rows[i] for i in ids], [estimates[name][i] for i in ids]) for name in MODELS}

    paired = {}
    for label, ids in [('overall', evaluation_ids), *regimes.items()]:
        for candidate in ('demand', 'blend'):
            paired[f'{candidate}/{label}'] = regret_difference(
                [report_rows[i] for i in ids], [estimates[candidate][i] for i in ids],
                [estimates['insertion'][i] for i in ids])
        for epoch in EPOCHS:
            subset = [i for i in ids if report_rows[i]['epoch'] == epoch]
            for candidate in ('demand', 'blend'):
                paired[f'{candidate}/{label}/epoch-{epoch}'] = regret_difference(
                    [report_rows[i] for i in subset], [estimates[candidate][i] for i in subset],
                    [estimates['insertion'][i] for i in subset])
    strata = {f'{label}/epoch-{epoch}': scores([i for i in ids if by_id[i]['epoch'] == epoch])
              for label, ids in regimes.items() for epoch in EPOCHS}
    gap = {f'{label}/epoch-{epoch}': gap_summary(
        [gaps[i] for i in ids if by_id[i]['epoch'] == epoch])
        for label, ids in regimes.items() for epoch in EPOCHS}
    gap['overall'] = gap_summary([gaps[i] for i in evaluation_ids])
    report = dict(
        status='exploratory', version='csc-causal-demand-v1', archive=str(raw), freeze=str(freeze),
        input_sha256=inputs,
        source_sha256={name: sha(ROOT / name) for name in (
            'experiments/csc_causal_demand.py', 'experiments/csc_method_improvement.py',
            'experiments/sumo_lane_predictor.py', 'experiments/action_transfer_models.py',
            'experiments/action_transfer_analyze.py')},
        design=dict(lane_model='lane_fast', window_ticks=WINDOW, models=list(MODELS),
                    fitting_episodes=sorted(expected_fit), evaluation_episodes=sorted(expected_evaluation),
                    fitting_windows=len(fit_ids), evaluation_windows=len(evaluation_ids),
                    excluded_test_windows=sum(row['split'] == 'test' for row in rows),
                    regimes={label: sorted({by_id[i]['episode_id'] for i in ids})
                             for label, ids in regimes.items()},
                    demand_rule='epochs 1-2: deduplicated inserted and pending IDs from the 20 ticks before '
                                'the decision boundary inclusive, with encoded due tick in '
                                '[anchor-20, anchor); epoch 0: anchored insertion rates because archived '
                                'warmup traces are absent',
                    blend='fixed 0.5 insertion + 0.5 demand',
                    uncertainty='paired whole-episode percentile bootstrap, 5000 replicates'),
        overall=scores(evaluation_ids), strata=strata, demand_gap=gap, paired=paired,
        limitations=[
            'development-only archive analysis; no independence claim',
            'epochs within an episode are dependent observations, not replicates',
            'historical test rows ship inside dataset.json but are excluded before snapshot loading, '
            'feature extraction, fitting and evaluation; fresh attempt archives are not read',
            'epoch 0 cannot be evaluated as causal demand because warmup traces were not archived',
            'demand uses archived pending inventories; overdue insertions are excluded by due tick',
            'both variants observe the same last 20 completed steps; demand filters on encoded due tick',
            'candidates and strata are fixed in advance; evaluation labels are not used to fit or select',
            'paired intervals resample whole episodes and the regimes have different episode counts',
        ])
    output.mkdir(parents=True, exist_ok=False)
    write(output / 'report.json', report)
    seal(output, 'passed')
    print(json.dumps(dict(output=str(output), status='passed'), sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('compare',))
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--freeze', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    analyse(args.raw, args.freeze, args.output)
