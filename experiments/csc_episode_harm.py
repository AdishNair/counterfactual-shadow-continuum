"""Finite-family episode-harm gate and development assessment.

The family is fixed independently of calibration: advise only when the
predicted best non-production advantage is strictly above 0, .5, 1 or 2.
Each episode is labelled harmful when any complete-episode window would issue
at least one harmful recommendation.  One-sided Clopper-Pearson upper bounds
are Bonferroni-adjusted over the four fixed thresholds for IID diagnostics.
The selection rule uses a zero-harm bound for independent fixed strata.
Reference outcomes
are used for calibration labels and descriptive diagnostics only; live advice
reads predictions and the production action, never reference labels.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
from statistics import mean

from csc.sumo_interventions import ACTION_CHOICES
from experiments.action_transfer_analyze import bootstrap
from experiments.action_transfer_models import ResidualPredictor
from experiments.csc_method_improvement import (
    by_episode, candidate_choices, gate_result, selected,
)
from experiments.sumo_o5 import ROOT, seal, sha, write

MARGINS = (0., .5, 1., 2.)
TARGETS = (.05, .10, .15, .20)
TARGET = .15
CONFIDENCE = .95
EPOCHS = (0, 1, 2)
BASELINES = ('fixed_30', 'decision', 'decision_action', 'selected_episode', 'positive')
LABELS = {'fixed_30': 'fixed_30', 'decision': 'decision_quantile', 'decision_action': 'action_scaled',
          'selected_episode': 'selected_episode', 'positive': 'positive', 'production': 'production_only',
          'episode_harm_gate': 'episode_harm_gate', 'all_action_max': 'all_action_max_unscaled'}
INVALID_FLAGS = ('evidence_valid', 'inference_valid', 'valid', 'complete')
INVALID_TRUE = ('invalid_evidence', 'evidence_invalid')


def load_frozen(path):
    path = Path(path)
    try:
        spec = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise ValueError(f'malformed frozen input: {error}') from error
    if not isinstance(spec, dict) or not isinstance(spec.get('training'), list) or not isinstance(
            spec.get('calibration'), list) or not isinstance(spec.get('lane_model'), str):
        raise ValueError('frozen input lacks training, calibration or lane_model')
    return spec


def finite(value):
    return type(value) in (int, float) and abs(value) <= 1e100


def row_key(row):
    return row.get('row_id') or f"{row['episode_id']}:{row['epoch']}"


def validate_windows(rows):
    """Reject malformed or duplicated calibration windows and incomplete episodes."""
    if not isinstance(rows, list) or not rows:
        raise ValueError('empty calibration windows')
    groups, windows, row_ids = defaultdict(list), set(), set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f'malformed calibration window {index}')
        for key in ('episode_id', 'epoch', 'production_action', 'predictions'):
            if key not in row:
                raise ValueError(f'malformed calibration window {index}: missing {key}')
        if not isinstance(row['episode_id'], str) or not row['episode_id']:
            raise ValueError(f'malformed calibration episode at window {index}')
        if type(row['epoch']) is not int:
            raise ValueError(f'malformed calibration epoch at window {index}')
        key = (row['episode_id'], row['epoch'])
        if key in windows:
            raise ValueError(f'duplicated calibration window: {key[0]}:{key[1]}')
        windows.add(key)
        if 'row_id' in row:
            if row['row_id'] in row_ids:
                raise ValueError(f"duplicated calibration row_id: {row['row_id']}")
            row_ids.add(row['row_id'])
        groups[row['episode_id']].append(row)
    for episode, values in groups.items():
        if sorted(row['epoch'] for row in values) != list(EPOCHS):
            raise ValueError(f'episode {episode} does not contain exactly epochs {EPOCHS}')
    return groups


def inference_issues(rows):
    """Invalid inference evidence makes the gate abstain rather than partially advise."""
    issues = []
    for row in rows:
        label = row_key(row)
        action = row.get('production_action')
        if action not in ACTION_CHOICES:
            issues.append(f'{label}: invalid production action')
        predictions = row.get('predictions')
        corrected = predictions.get('corrected') if isinstance(predictions, dict) else None
        if not isinstance(corrected, dict):
            issues.append(f'{label}: missing corrected predictions')
        elif set(corrected) != set(ACTION_CHOICES):
            issues.append(f'{label}: missing or extra action predictions')
        elif any(not finite(corrected[a]) for a in ACTION_CHOICES):
            issues.append(f'{label}: nonfinite action prediction')
        reference = row.get('reference')
        if not isinstance(reference, dict) or set(reference) != set(ACTION_CHOICES):
            issues.append(f'{label}: missing or extra reference labels')
        elif any(not finite(reference[a]) for a in ACTION_CHOICES):
            issues.append(f'{label}: nonfinite reference label')
        if any(key in row and row[key] is not True for key in INVALID_FLAGS):
            issues.append(f'{label}: invalid evidence flag')
        if any(row.get(key) for key in INVALID_TRUE):
            issues.append(f'{label}: invalid evidence flag')
        if row.get('authoritative_trajectory_preserved') is False:
            issues.append(f'{label}: authority not preserved')
    return issues


def recommendation(row):
    return selected(row, row['predictions']['corrected'])


def harmful(row, margin):
    _, advantage, truth = recommendation(row)
    return advantage > margin and truth < -1e-9


def live_choice(row, margin):
    """Live selection intentionally reads no reference labels."""
    if not isinstance(row, dict) or not finite(margin) or margin < 0:
        return None
    production, bundle = row.get('production_action'), row.get('predictions')
    predictions = bundle.get('corrected') if isinstance(bundle, dict) else None
    if (production not in ACTION_CHOICES or not isinstance(predictions, dict)
            or set(predictions) != set(ACTION_CHOICES)
            or any(not finite(v) for v in predictions.values())
            or any(key in row and row[key] is not True for key in INVALID_FLAGS)
            or any(row.get(key) for key in INVALID_TRUE)
            or row.get('authoritative_trajectory_preserved') is False):
        return None
    action = max((a for a in ACTION_CHOICES if a != production), key=predictions.__getitem__)
    return action if predictions[action] - predictions[production] > margin else None


def binomial_cdf(k, n, probability):
    return sum(math.comb(n, i) * probability**i * (1 - probability)**(n - i) for i in range(k + 1))


def clopper_pearson_upper(harmful_episodes, episodes, alpha):
    """One-sided exact upper bound by monotone binomial-CDF bisection."""
    if not 0 <= harmful_episodes <= episodes or not 0 < alpha < 1:
        raise ValueError('invalid binomial bound arguments')
    if harmful_episodes == episodes:
        return 1.
    low, high = 0., 1.
    for _ in range(200):
        middle = (low + high) / 2
        if binomial_cdf(harmful_episodes, episodes, middle) > alpha:
            low = middle
        else:
            high = middle
    return high


cp_upper = clopper_pearson_upper


def zero_harm_sample(target, alpha):
    """Episodes needed for a zero-event upper bound to reach target."""
    if not 0 < target < 1 or not 0 < alpha < 1:
        raise ValueError('invalid sensitivity arguments')
    return math.ceil(math.log(alpha) / math.log1p(-target))


def margin_labels(rows, margin):
    return {episode: int(any(harmful(row, margin) for row in values))
            for episode, values in by_episode(rows).items()}


def gate_decision(rows, target=TARGET, confidence=CONFIDENCE, margins=MARGINS, extra_issues=()):
    groups = validate_windows(rows)
    if (not 0 < target < 1 or not 0 < confidence < 1 or not margins
            or any(not finite(m) or m < 0 for m in margins) or len(set(margins)) != len(margins)):
        raise ValueError('invalid episode gate settings')
    alpha = (1 - confidence) / len(margins)
    inconsistencies = list(extra_issues) + inference_issues(rows)
    result = dict(target=target, confidence=confidence, family_size=len(margins),
                  bonferroni_alpha=alpha, episodes=len(groups), windows=len(rows),
                  regime_mixture=dict(Counter('shift' if episode.startswith('shift-') else 'ordinary'
                                              for episode in groups)),
                  issues=inconsistencies, margins=[])
    if inconsistencies:
        result.update(status='abstained', reason='invalid inference evidence', selected_margin=None)
        return result
    table = []
    for margin in margins:
        labels = margin_labels(rows, margin)
        harmful_episodes = sum(labels.values())
        # AM–GM bounds the zero-event probability by (1 - mean risk)**n,
        # including when the independent episodes have different risks.
        upper = -math.expm1(math.log(alpha) / len(labels)) if not harmful_episodes else 1.
        table.append(dict(margin=margin, harmful_episodes=harmful_episodes, episodes=len(labels),
                          upper=upper, iid_upper_diagnostic=clopper_pearson_upper(harmful_episodes, len(labels), alpha),
                          pass_target=upper <= target))
    passing = [row['margin'] for row in table if row['pass_target']]
    selected_margin = min(passing) if passing else None
    result.update(status='selected' if selected_margin is not None else 'abstained',
                  reason=None if selected_margin is not None else 'no fixed margin met target',
                  selected_margin=selected_margin, margins=table)
    return result


def sensitivity(confidence=CONFIDENCE, targets=TARGETS):
    alpha = (1 - confidence) / len(MARGINS)
    return [dict(target=target, bonferroni_alpha=alpha,
                 zero_harm_episodes=zero_harm_sample(target, alpha)) for target in targets]


def episode_choices(rows, margin):
    if margin is None:
        return [(False, 0., None)] * len(rows)
    choices = []
    for row in rows:
        action = live_choice(row, margin)
        truth = 0.
        if action is not None:
            truth = row['reference'][action] - row['reference'][row['production_action']]
        choices.append((action is not None, truth, None))
    return choices


def summary_metrics(rows, choices):
    groups = defaultdict(list)
    advised = []
    for row, (take, truth, _) in zip(rows, choices, strict=True):
        groups[row['episode_id']].append(truth if take else 0.)
        if take:
            advised.append(truth)
    result = gate_result(rows, choices)
    harm_count = sum(value < -1e-9 for value in advised)
    episodes = len(groups)
    return dict(eligible=len(rows), episodes=episodes, advised=result['advised'],
                coverage=result['coverage'], benefit_count=sum(value > 1e-9 for value in advised),
                harm_count=harm_count, net_gain=sum(truth for take, truth, _ in choices),
                harm_per_advised=harm_count / len(advised) if advised else None,
                harm_per_eligible=harm_count / len(rows),
                utility_per_eligible=result['utility'], gain_per_advised=mean(advised) if advised else None,
                harm_magnitude=mean(-value for value in advised if value < -1e-9) if harm_count else 0.,
                any_harm_per_episode=sum(any(value < -1e-9 for value in values)
                                         for values in groups.values()) / episodes,
                utility_ci=result['utility_ci'], violations=result['violations'],
                violation_denominator=result['violation_denominator'])


def _margin_stratum(advantage):
    if advantage <= 0:
        return '<=0'
    if advantage <= .5:
        return '(0,.5]'
    if advantage <= 1:
        return '(.5,1]'
    if advantage <= 2:
        return '(1,2]'
    return '>2'


def _congestion_stratum(rows):
    values = sorted(row['state']['queue_ns'] + row['state']['queue_ew'] for row in rows)
    low, high = values[len(values) // 3], values[2 * len(values) // 3]
    return {row_key(row): ('low' if value < low else 'medium' if value <= high else 'high')
            for row, value in zip(rows, (row['state']['queue_ns'] + row['state']['queue_ew'] for row in rows))}


def _strata(rows, choices):
    congestion = _congestion_stratum(rows)
    records = []
    for row, (take, truth, _) in zip(rows, choices, strict=True):
        action, advantage, actual = recommendation(row)
        records.append(dict(regime='shift' if row['episode_id'].startswith('shift-') else 'ordinary',
                            useful_action='beneficial' if actual > 0 else 'harmful' if actual < 0 else 'neutral',
                            action=action, margin=_margin_stratum(advantage),
                            congestion=congestion[row_key(row)], advised=take, truth=actual,
                            predicted=advantage, residual=advantage - actual,
                            episode_id=row['episode_id']))
    output = []
    for dimension in ('regime', 'useful_action', 'action', 'margin', 'congestion'):
        groups = defaultdict(list)
        for record in records:
            groups[record[dimension]].append(record)
        for value, values in sorted(groups.items()):
            advised = [record for record in values if record['advised']]
            harmed = [record for record in advised if record['truth'] < -1e-9]
            output.append(dict(dimension=dimension, value=value, windows=len(values),
                               episodes=len({record['episode_id'] for record in values}),
                               advised=len(advised), coverage=len(advised) / len(values),
                               benefit_count=sum(record['truth'] > 1e-9 for record in advised),
                               harm_count=len(harmed),
                               harmful_episodes=len({record['episode_id'] for record in harmed}),
                               mean_predicted_advantage=mean(record['predicted'] for record in values),
                               mean_actual_advantage=mean(record['truth'] for record in values),
                               mean_residual=mean(record['residual'] for record in values),
                               mean_abs_residual=mean(abs(record['residual']) for record in values)))
    return output


def optimism(row):
    p = row['production_action']
    pred, ref = row['predictions']['corrected'], row['reference']
    return max((pred[a] - pred[p]) - (ref[a] - ref[p]) for a in ACTION_CHOICES if a != p)


def all_action_max_choices(holdout, fitted):
    maxima = sorted(max(map(optimism, episode)) for episode in by_episode(fitted).values())
    rank = math.ceil(.9 * (len(maxima) + 1))
    bound = max(0., maxima[rank - 1]) if rank <= len(maxima) else math.inf
    values = []
    for row in holdout:
        _, d, truth = recommendation(row)
        values.append((d > bound, truth, optimism(row) > bound if math.isfinite(bound) else None))
    return values


def assessment(rows, target=TARGET, margins=MARGINS, extra_issues=()):
    groups = validate_windows(rows)
    full = gate_decision(rows, target=target, margins=margins, extra_issues=extra_issues)
    coverage = dict(selected_margin=full['selected_margin'],
                    full=summary_metrics(rows, episode_choices(rows, full['selected_margin'])))
    if full['issues']:
        return dict(gate=full, coverage=coverage, comparison={}, selection_pattern={}, strata=[])
    selected_by_episode, choice_by_method = {}, defaultdict(dict)
    for episode, holdout in groups.items():
        fitted = [row for row in rows if row['episode_id'] != episode]
        decision = gate_decision(fitted, target=target, margins=margins)
        selected_by_episode[episode] = decision['selected_margin']
        choices = episode_choices(holdout, decision['selected_margin'])
        decisions, _ = candidate_choices(holdout, fitted, 'corrected')
        decisions['all_action_max'] = all_action_max_choices(holdout, fitted)
        for row, choice in zip(holdout, choices, strict=True):
            choice_by_method['episode_harm_gate'][row_key(row)] = choice
        for method in (*BASELINES, 'all_action_max'):
            for row, choice in zip(holdout, decisions[method], strict=True):
                choice_by_method[method][row_key(row)] = choice
    methods = {LABELS[method]: [choice_by_method[method][row_key(row)] for row in rows]
               for method in ('episode_harm_gate', *BASELINES, 'all_action_max')}
    methods[LABELS['production']] = [(False, 0., None)] * len(rows)
    comparison = {name: summary_metrics(rows, choices) for name, choices in methods.items()}
    by_regime = {}
    for regime in ('ordinary', 'shift'):
        subset = [i for i, row in enumerate(rows) if ('shift' if row['episode_id'].startswith('shift-') else 'ordinary') == regime]
        if subset:
            by_regime[regime] = {name: summary_metrics([rows[i] for i in subset], [choices[i] for i in subset])
                                 for name, choices in methods.items()}
    pattern = Counter('abstain' if margin is None else str(margin) for margin in selected_by_episode.values())
    coverage['loeo'] = comparison[LABELS['episode_harm_gate']]
    return dict(gate=full, coverage=coverage, comparison=comparison, by_regime=by_regime,
                fixed_margin_curve=[dict(margin=m, **summary_metrics(rows, episode_choices(rows, m))) for m in margins],
                selection_pattern=dict(by_episode=selected_by_episode, counts=dict(pattern)),
                strata=_strata(rows, [choice_by_method['episode_harm_gate'][row_key(row)] for row in rows]))


def verify_sources(spec, frozen):
    archive = Path(frozen).parent / 'source'
    verified = {}
    for relative, expected in sorted(spec.get('source_sha256', {}).items()):
        path = next((candidate for candidate in (archive / relative, ROOT / relative)
                     if candidate.is_file()), None)
        if path is None:
            raise ValueError(f'frozen source missing: {relative}')
        actual = sha(path)
        if actual != expected:
            raise ValueError(f'frozen source hash mismatch: {relative}')
        verified[relative] = actual
    return verified


def independence(spec):
    training, calibration = spec['training'], spec['calibration']
    training_episodes = {row['episode_id'] for row in training}
    calibration_episodes = {row['episode_id'] for row in calibration}
    if training_episodes & calibration_episodes:
        raise ValueError('training and calibration share episodes')
    training_seeds = {row['state']['rng_seed'] for row in training}
    calibration_seeds = {row['state']['rng_seed'] for row in calibration}
    if training_seeds & calibration_seeds:
        raise ValueError('training and calibration share seeds')
    return dict(training_episodes=len(training_episodes), calibration_episodes=len(calibration_episodes),
                training_seeds=len(training_seeds), calibration_seeds=len(calibration_seeds),
                independence_verified=True)


def corrected_recomputation(spec, rows):
    fit = ResidualPredictor(spec['training'], spec['lane_model'])
    mismatches, maximum = 0, 0.
    for row in rows:
        expected, actual = fit.predict(row), row['predictions']['corrected']
        for action in ACTION_CHOICES:
            difference = abs(expected[action] - actual[action])
            maximum = max(maximum, difference)
            mismatches += difference != 0
    return dict(verified=mismatches == 0, mismatched_values=mismatches,
                max_abs_difference=maximum, rows=len(rows))


def assess(spec, frozen):
    rows = spec['calibration']
    validate_windows(rows)
    report = dict(status='development assessment', eligible_for_risk_claim=False, frozen_sha256=sha(frozen),
                  module_sha256=sha(Path(__file__).resolve()), frozen_version=spec.get('version'),
                  frozen_sources=verify_sources(spec, frozen), independence=independence(spec),
                  calibration=dict(windows=len(rows), episodes=len({row['episode_id'] for row in rows}),
                                   epochs=list(EPOCHS),
                                   regime_mixture=dict(Counter(
                                       'shift' if episode.startswith('shift-') else 'ordinary'
                                       for episode in {row['episode_id'] for row in rows}))))
    try:
        recomputation = corrected_recomputation(spec, rows)
    except (KeyError, ValueError) as error:
        recomputation = dict(verified=False, error=f'{type(error).__name__}: {error}')
    report['corrected_recomputation'] = recomputation
    extra_issues = [] if recomputation.get('verified') else ['corrected prediction recomputation failed']
    result = assessment(rows, extra_issues=extra_issues)
    report.update(result)
    report['sensitivity'] = sensitivity()
    report['limitations'] = [
        'The represented population is only the frozen ordinary and shifted calibration mixture; it is not a random traffic population.',
        'Leave-one-episode-out threshold patterns and subgroup strata are descriptive; no subgroup or arbitrary-shift guarantee is claimed.',
        'These episodes informed predictor selection. The development outputs do not establish a risk bound.',
        'Prospective zero-event risk control requires a fixed predictor and gate family, fresh independent labeled episodes, and the matching mixture of episode distributions.',
        'The target is mixture-average probability of any harmful advice per episode. Conditional risk per issued advice is a different quantity.',
        'With any observed harmful episode this rule abstains at that margin; IID binomial bounds are shown for comparison only.']
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frozen', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    frozen, output = args.frozen.resolve(), args.output.resolve()
    if output == frozen.parent or frozen.parent in output.parents:
        raise ValueError('output must be outside the frozen input archive')
    output.mkdir(parents=True, exist_ok=False)
    try:
        spec = load_frozen(frozen)
        report = assess(spec, frozen)
        write(output / 'report.json', report)
        write(output / 'command.json', dict(
            argv=['python', '-m', 'experiments.csc_episode_harm', '--frozen', str(frozen),
                  '--output', str(output)], frozen_sha256=sha(frozen),
            module_sha256=sha(Path(__file__).resolve())))
        seal(output, 'passed')
    except Exception as error:
        seal(output, 'failed', f'{type(error).__name__}: {error}')
        raise
    print(json.dumps(dict(output=str(output), selected_margin=report['gate']['selected_margin'],
                          coverage=report['coverage']['full']['coverage'])))


if __name__ == '__main__':
    main()
