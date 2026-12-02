"""Bounded development experiment: robust differential ranker and pair-specific uncertainty."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
from statistics import mean

from csc.sumo_interventions import ACTION_CHOICES
from experiments.action_transfer_analyze import (
    bootstrap, fit_calibration, gated, mirror_history, online_features, placebo, prepare, system, uniform,
)
from experiments.action_transfer_models import ResidualPredictor, context, nearest
from experiments.csc_method_improvement import (
    best, by_episode, candidate_choices, gate_result, metrics, selected,
)
from experiments.sumo_o5 import seal, sha, write

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ('experiments/csc_differential_advice.py', 'experiments/action_transfer_models.py',
           'experiments/csc_method_improvement.py', 'experiments/action_transfer_analyze.py',
           'csc/sumo_interventions.py', 'csc/advice.py', 'csc/contracts.py')
COMPARATORS = ('selected_episode', 'decision', 'decision_action', 'fixed_30', 'positive')
ALPHA = .2
PSEUDO_COUNT = 5.
SCALE_FLOOR = .25
COVERAGE_TARGETS = (.10, .20, .30, .40, .50, .70, 1.0)


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def regime(row):
    """Reporting label only; never a prediction feature."""
    return 'shift' if row['episode_id'].startswith('shift-') else 'ordinary'


def _select(prediction, production):
    action = max((a for a in ACTION_CHOICES if a != production), key=prediction.__getitem__)
    return action, prediction[action] - prediction[production]


def robust_prediction(row, training, *, predictor=None, exclude_episode=None, k=5):
    """Reference-blind per-alternative differential prediction with raw lane_fast parent."""
    predictor = predictor or ResidualPredictor(training, 'lane_fast')
    pool = [r for r in training if r['episode_id'] != exclude_episode]
    near = nearest(pool, context, context(row), k)
    base = predictor.predict(row, exclude_episode=exclude_episode)
    production = row['production_action']
    raw = row['predictions']['lane_fast']
    result = {production: base[production]}
    for action in ACTION_CHOICES:
        if action == production:
            continue
        residuals = sorted(
            (r['reference'][action] - r['reference'][production]) -
            (r['predictions']['lane_fast'][action] - r['predictions']['lane_fast'][production])
            for r in near)
        result[action] = base[production] + raw[action] - raw[production] + residuals[len(residuals) // 2]
    return result


def pair_scale_table(training, predictor=None, *, pseudo_count=PSEUDO_COUNT, floor=SCALE_FLOOR):
    """LOEO baseline differential errors grouped by exact ordered (production, alternative) pair."""
    predictor = predictor or ResidualPredictor(training, 'lane_fast')
    groups = defaultdict(list)
    for row in training:
        prediction = predictor.predict(row, exclude_episode=row['episode_id'])
        production = row['production_action']
        for action in ACTION_CHOICES:
            if action == production:
                continue
            error = abs((prediction[action] - prediction[production]) -
                        (row['reference'][action] - row['reference'][production]))
            groups[(production, action)].append(error)
    errors = [v for values in groups.values() for v in values]
    global_mean = mean(errors)
    scales = {key: max(floor, (sum(values) + pseudo_count * global_mean) / (len(values) + pseudo_count))
              for key, values in groups.items()}
    return dict(scales=scales, counts={key: len(values) for key, values in groups.items()},
                global_scale=max(floor, global_mean), pseudo_count=pseudo_count, floor=floor)


def pair_scale(table, production, alternative):
    return table['scales'].get((production, alternative), table['global_scale'])


def decision_quantile(rows, predictions, table, alpha=ALPHA):
    """Fit one deterministic epoch per episode; residual normalized by the ordered-pair scale."""
    scores = []
    for episode, group in by_episode(rows).items():
        row = group[int(uniform('epoch:' + episode) * len(group))]
        production = row['production_action']
        action, margin = _select(predictions[row['row_id']], production)
        truth = row['reference'][action] - row['reference'][production]
        scores.append((margin - truth) / pair_scale(table, production, action))
    rank = math.ceil((1 - alpha) * (len(scores) + 1))
    return max(0., sorted(scores)[rank - 1]) if rank <= len(scores) else math.inf


def robust_choice(row, prediction, table, quantile):
    production = row['production_action']
    action, margin = _select(prediction, production)
    truth = row['reference'][action] - row['reference'][production]
    bound = quantile * pair_scale(table, production, action)
    return margin > bound and margin > 0, truth, margin - truth > bound


def outer_gate_choices(rows, predictions, table, baseline=None):
    """Outer leave-one-episode-out thresholds for pair-scaled and existing comparator gates."""
    baseline = baseline or predictions
    chosen = defaultdict(dict)
    for episode, holdout in by_episode(rows).items():
        fitted = [r for r in rows if r['episode_id'] != episode]
        quantile = decision_quantile(fitted, predictions, table)
        baseline_quantile = decision_quantile(fitted, baseline, table)
        for row in holdout:
            chosen['robust'][row['row_id']] = robust_choice(row, predictions[row['row_id']], table, quantile)
            chosen['corrected_pair_scaled'][row['row_id']] = robust_choice(
                row, baseline[row['row_id']], table, baseline_quantile)
        existing, _ = candidate_choices(holdout, fitted, 'corrected')
        for method in COMPARATORS:
            for row, choice in zip(holdout, existing[method], strict=True):
                chosen[method][row['row_id']] = choice
    methods = ('robust', 'corrected_pair_scaled', *COMPARATORS)
    return {method: [chosen[method][row['row_id']] for row in rows] for method in methods}


def ordinary_calibration_folds(raw_rows):
    """Historical ordinary calibration with the queried ordinary episode removed."""
    calibration = [r for r in raw_rows if r['split'] == 'calibration']
    episodes = {r['episode_id'] for r in calibration}
    folds = {episode: [r for r in calibration if r['episode_id'] != episode]
             for episode in sorted(episodes)}
    return calibration, folds


def original_full_choices(rows, raw_rows, source_hash):
    """Existing full gate from the historical ordinary train/calibration cohorts."""
    training = [r for r in raw_rows if r['split'] == 'train']
    calibration, folds = ordinary_calibration_folds(raw_rows)
    old = system(training, 'common_mild')
    lookup = {r['row_id']: r for r in raw_rows}
    query = [lookup[r['row_id']] for r in rows]
    mirrors = mirror_history(query, old['predictor'])
    fake = placebo(query, mirrors, old['training'], old['training_mirrors'])
    certificates = {}
    choices = []
    for row, raw in zip(rows, query, strict=True):
        key = raw['episode_id'] if raw['episode_id'] in folds else None
        if key not in certificates:
            fit_rows = folds[key] if key is not None else calibration
            certificates[key] = fit_calibration(prepare(fit_rows, old), old, 'full', source_hash)
        certificate = certificates[key]
        features = online_features(raw, old, mirrors[raw['row_id']], fake[raw['row_id']], 0.)
        choice = gated(raw, features, 'full', certificate)
        production = row['production_action']
        truth = row['reference'][choice['action']] - row['reference'][production]
        violation = any(candidate['predicted_advantage'] -
                        (row['reference'][candidate['action']] - row['reference'][production]) > candidate['bound']
                        for candidate in choice['certificate']['candidates'])
        choices.append((choice['advised'], truth, violation))
    return choices, dict(fit_episodes=len({r['episode_id'] for r in training}),
                         calibration_episodes=len(folds),
                         fit_splits=['train', 'calibration'],
                         query_splits={split: sum(1 for r in query if r['split'] == split)
                                       for split in sorted({r['split'] for r in query})},
                         fold_treatment=dict(
                             ordinary_queries='certificate fitted without the queried ordinary episode',
                             shift_queries='all ordinary calibration episodes',
                             ordinary_calibration_episodes=len(folds),
                             certificates_fitted=len(certificates)),
                         alpha=next(iter(certificates.values())).alpha,
                         advised=sum(choice[0] for choice in choices))


def summary(rows, choices):
    result = gate_result(rows, choices)
    advised = [truth for take, truth, _ in choices if take]
    beneficial = sum(value > 1e-9 for value in advised)
    result['beneficial'] = beneficial
    result['benefit_rate_per_advised'] = beneficial / len(advised) if advised else None
    result['gain_per_advised'] = mean(advised) if advised else None
    result['gain_per_all'] = result['utility']
    return result


def summary_by_regime(rows, choices):
    groups = defaultdict(lambda: ([], []))
    for row, choice in zip(rows, choices, strict=True):
        selected_rows, selected_choices = groups[regime(row)]
        selected_rows.append(row)
        selected_choices.append(choice)
    return {name: summary(r, c) for name, (r, c) in groups.items()}


def differential_mae_by_action(rows, predictions):
    values = defaultdict(list)
    for row, prediction in zip(rows, predictions, strict=True):
        production = row['production_action']
        for action in ACTION_CHOICES:
            if action == production:
                continue
            values[action].append(
                abs((prediction[action] - prediction[production]) -
                    (row['reference'][action] - row['reference'][production])))
    return {action: mean(v) if v else None for action, v in values.items()}


def paired_regret(rows, candidate, baseline):
    groups = defaultdict(list)
    for row, candidate_prediction, baseline_prediction in zip(rows, candidate, baseline, strict=True):
        reference = row['reference']
        groups[row['episode_id']].append(
            reference[best(candidate_prediction)] - reference[best(baseline_prediction)])
    differences = [mean(groups[episode]) for episode in sorted(groups)]
    return dict(independent_episodes=len(differences), regret_reduction=mean(differences),
                ci95=bootstrap(differences))


def coverage_curve(rows, predictions):
    """Fixed calibration target fractions, outer LOEO, strictly positive margins, deterministic ties."""
    points = []
    for target in COVERAGE_TARGETS:
        chosen = {}
        for episode, holdout in by_episode(rows).items():
            fitted = [r for r in rows if r['episode_id'] != episode]
            scores = sorted(((_select(predictions[r['row_id']], r['production_action'])[1], uniform(r['row_id']))
                             for r in fitted), reverse=True)
            count = math.ceil(target * len(scores))
            limit = scores[count - 1] if count else (math.inf, math.inf)
            for row in holdout:
                production = row['production_action']
                action, margin = _select(predictions[row['row_id']], production)
                truth = row['reference'][action] - row['reference'][production]
                take = margin > 0 and (margin, uniform(row['row_id'])) >= limit
                chosen[row['row_id']] = (take, truth, None)
        points.append(dict(target=target, **summary(rows, [chosen[row['row_id']] for row in rows])))
    return points


def exclude_historical_test_rows(raw_rows):
    """Drop every row whose raw row ID also appears in the historical test split."""
    test_ids = {r['row_id'] for r in raw_rows if r['split'] == 'test'}
    return [r for r in raw_rows if r['row_id'] not in test_ids], test_ids


def verify_inputs(frozen_path, raw_path):
    frozen_sha = sha(frozen_path)
    frozen = load(frozen_path)
    manifest = load(raw_path / 'manifest.json')
    if manifest.get('status') != 'passed':
        raise ValueError('historical archive is incomplete')
    if frozen.get('development_manifest_sha256') != sha(raw_path / 'manifest.json'):
        raise ValueError('frozen development source does not match the historical archive')
    for name in ('dataset.json', 'frozen.json'):
        if manifest['sha256'].get(name) != sha(raw_path / name):
            raise ValueError(f'historical archive hash mismatch: {name}')
    raw_frozen = load(raw_path / 'frozen.json')
    raw_rows, test_ids = exclude_historical_test_rows(load(raw_path / 'dataset.json'))
    training, calibration = frozen['training'], frozen['calibration']
    if (len(training), len(calibration)) != (72, 96):
        raise ValueError('unexpected frozen cohort sizes')
    if {r['row_id'] for r in training} & {r['row_id'] for r in calibration}:
        raise ValueError('training and calibration rows overlap')
    if {r['row_id'] for r in training + calibration} & test_ids:
        raise ValueError('development cohort contains historical test row IDs')
    if any(r['row_id'] in test_ids for r in raw_rows):
        raise ValueError('historical test rows were not excluded')
    for row in training + calibration:
        for key in ('state', 'predictions', 'production_action', 'reference', 'episode_id', 'row_id'):
            if key not in row:
                raise ValueError(f'frozen row missing {key}')
        if 'lane_fast' not in row['predictions']:
            raise ValueError('frozen row missing raw lane_fast prediction')
    raw_ids = {r['row_id'] for r in raw_rows}
    missing = [r['row_id'] for r in calibration if r['row_id'] not in raw_ids]
    if missing:
        raise ValueError('development calibration row is absent from the historical ordinary/development rows')
    return frozen, raw_frozen, raw_rows, frozen_sha


def analyse(frozen_path, raw_path, output):
    if any(output.resolve().is_relative_to(path.resolve()) for path in (frozen_path.parent, raw_path)):
        raise ValueError('output must be outside both immutable input archives')
    frozen, raw_frozen, raw_rows, frozen_sha = verify_inputs(frozen_path, raw_path)
    training, rows = frozen['training'], frozen['calibration']
    predictor = ResidualPredictor(training, 'lane_fast')
    baseline = {row['row_id']: predictor.predict(row) for row in rows}
    for row in rows:
        corrected = row['predictions'].get('corrected')
        if corrected is None or max(abs(corrected[a] - baseline[row['row_id']][a]) for a in ACTION_CHOICES) > 1e-9:
            raise ValueError('frozen corrected prediction is not the training-only baseline correction')
    robust = {row['row_id']: robust_prediction(row, training, predictor=predictor) for row in rows}
    table = pair_scale_table(training, predictor)
    choices = outer_gate_choices(rows, robust, table, baseline)
    choices['production'] = [(False, 0., None)] * len(rows)
    choices['original'], original_meta = original_full_choices(
        rows, raw_rows, sha(raw_path / 'dataset.json'))
    gates = {method: summary(rows, value) for method, value in choices.items()}
    gates_by_regime = {method: summary_by_regime(rows, value) for method, value in choices.items()}
    baseline_values = [baseline[row['row_id']] for row in rows]
    robust_values = [robust[row['row_id']] for row in rows]
    regimes = {}
    for name in sorted({regime(row) for row in rows}):
        subset = [row for row in rows if regime(row) == name]
        regimes[name] = dict(
            baseline=metrics(subset, [baseline[row['row_id']] for row in subset]),
            robust=metrics(subset, [robust[row['row_id']] for row in subset]),
            baseline_differential_mae_by_action=differential_mae_by_action(
                subset, [baseline[row['row_id']] for row in subset]),
            robust_differential_mae_by_action=differential_mae_by_action(
                subset, [robust[row['row_id']] for row in subset]))
    paired = {'all': paired_regret(rows, robust_values, baseline_values)}
    for name in sorted(regimes):
        subset = [row for row in rows if regime(row) == name]
        paired[name] = paired_regret(subset, [robust[row['row_id']] for row in subset],
                                     [baseline[row['row_id']] for row in subset])
    plot_rows = []
    for row in rows:
        action, predicted, truth = selected(row, robust[row['row_id']])
        plot_rows.append(dict(episode_id=row['episode_id'], regime=regime(row), action=action,
                              predicted_advantage=predicted, reference_advantage=truth))
    report = dict(
        status='development-only', version='csc-differential-advice-v1',
        inputs=dict(frozen_sha256=frozen_sha, frozen_version=frozen.get('version'),
                    raw_manifest_sha256=sha(raw_path / 'manifest.json'),
                    raw_dataset_sha256=sha(raw_path / 'dataset.json'), raw_version=raw_frozen.get('version')),
        cohorts=dict(training_rows=len(training), calibration_rows=len(rows),
                     training_episodes=len({r['episode_id'] for r in training}),
                     calibration_episodes=len({r['episode_id'] for r in rows}),
                     rows_by_regime={name: sum(1 for row in rows if regime(row) == name)
                                     for name in sorted({regime(row) for row in rows})}),
        predictors=dict(baseline=metrics(rows, baseline_values), robust=metrics(rows, robust_values)),
        regimes=regimes, paired_episode_regret=paired,
        pair_scales=dict(scales={f'{p}->{a}': value for (p, a), value in sorted(table['scales'].items())},
                         counts={f'{p}->{a}': value for (p, a), value in sorted(table['counts'].items())},
                         global_scale=table['global_scale'], pseudo_count=table['pseudo_count'],
                         floor=table['floor'], alpha=ALPHA),
        gates=gates, gates_by_regime=gates_by_regime, coverage_curve=coverage_curve(rows, robust),
        original_full=original_meta, plot_rows=plot_rows,
        limitations=['No formal harm guarantee; coverage curve and gate are development diagnostics.',
                     'Comparator differences against the original full gate are descriptive; the predictor is different.',
                     'The original full gate is fitted on historical ordinary train/calibration rows and is not refit inside the 96-row outer folds.',
                     'Exact ordered-pair scales cover only pairs observed in training; unseen pairs use the global scale.',
                     'The robust ranker uses training labels only and is evaluated on the frozen development cohort.'])
    provenance = dict(
        status='development-only', version='csc-differential-advice-v1',
        protocol=dict(alpha=ALPHA, pseudo_count=PSEUDO_COUNT, scale_floor=SCALE_FLOOR,
                      coverage_targets=list(COVERAGE_TARGETS), outer_validation='leave-one-episode-out',
                      inference_features='reference-blind',
                      pair_scaled_comparator='corrected baseline with identical outer folds and pair scales',
                      historical_full_folds='ordinary query episode excluded; shift queries use all ordinary calibration'),
        inputs=dict(frozen_sha256=frozen_sha, raw_manifest_sha256=sha(raw_path / 'manifest.json'),
                    raw_dataset_sha256=sha(raw_path / 'dataset.json')),
        sources={name: sha(ROOT / name) for name in SOURCES},
        frozen_source_sha256=frozen.get('source_sha256'), environment=frozen.get('environment'))
    output.mkdir(parents=True, exist_ok=False)
    write(output / 'report.json', report)
    write(output / 'provenance.json', provenance)
    seal(output, 'passed')
    print(json.dumps(dict(output=str(output), status='development-only')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frozen', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    analyse(args.frozen, args.raw, args.output)


if __name__ == '__main__':
    main()
