"""Prospective finite-family episode-harm study; collection and offline analysis only.

The frozen predictor is the prior regime-residual baseline.  No predictor is
refitted: the prior training rows and lane model are carried into the freeze,
exactly recomputed from the logged corrected predictions, and the new gate and
comparison thresholds are fitted only on the fresh calibration episode roles.
Evaluation episodes are never used for selection.  The collector is
``experiments.csc_regime_residual`` with ``gate='production'`` so corrected
predictions and a production-only decision are logged before references.
"""
import argparse
from collections import Counter
from dataclasses import asdict, replace
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import shutil
from statistics import mean

from csc.contracts import Config
from experiments.action_transfer_analyze import fit_calibration, gated, prepare, system
from experiments.action_transfer_models import ResidualPredictor
from experiments.action_transfer_study import ROOT, SAFETY_BYTES, collect as bounded_collect, configuration
from experiments.csc_episode_harm import (
    CONFIDENCE, MARGINS, TARGET, corrected_recomputation, episode_choices, gate_decision,
    summary_metrics, verify_sources,
)
from experiments.csc_method_improvement import augment, checked, evidence, gate_threshold
from experiments.csc_regime_residual import advice, materialize, threshold
from experiments.sumo_o5 import environment, seal, sha, write

VERSION = 'csc-risk-prospective-v1'
COLLECTOR_MODULE = 'experiments.csc_regime_residual'
WINDOWS_PER_EPISODE = 3
PROTOCOL = dict(target=TARGET, confidence=CONFIDENCE, margins=list(MARGINS))
GROUPS = (
    ('calibration', 'ordinary', 30, 761000, 'test'),
    ('calibration', 'shift', 18, 762000, 'shift'),
    ('evaluation', 'ordinary', 15, 763000, 'test'),
    ('evaluation', 'shift', 9, 764000, 'shift'),
)
REQUIRED_SOURCES = (
    'tests/__init__.py',
    'experiments/__init__.py',
    'experiments/action_transfer_analyze.py',
    'experiments/action_transfer_g0.py',
    'experiments/action_transfer_models.py',
    'experiments/action_transfer_study.py',
    'experiments/csc_episode_harm.py',
    'experiments/csc_method_improvement.py',
    'experiments/csc_regime_residual.py',
    'experiments/csc_risk_prospective.py',
    'experiments/cycle6_campaign.py',
    'experiments/cycle6_faults.py',
    'experiments/sumo_lane_predictor.py',
    'experiments/sumo_o5.py',
)


def closure_paths():
    names = [path.relative_to(ROOT).as_posix() for path in sorted((ROOT / 'csc').glob('*.py'))]
    return tuple(names + [name for name in REQUIRED_SOURCES if name not in names])


def episode_name(role, regime, index):
    tag = 'cal' if role == 'calibration' else 'eval'
    # csc_regime_residual.demand treats split == 'shift' as shifted demand, so
    # ordinary and shifted episodes share the collector's test/shift splits and
    # carry their role separately in the frozen specification.
    return f'{tag}-{regime}-{index:02d}' if regime == 'ordinary' else f'shift-{tag}-{index:02d}'


def allocate(seed_offset=0):
    episodes = []
    for role, regime, count, base, split in GROUPS:
        for index in range(count):
            episodes.append(dict(episode_id=episode_name(role, regime, index), role=role,
                                 regime=regime, split=split, seed=seed_offset + base + index))
    return episodes


def verify_allocation(episodes, seed_offset=0):
    expected = allocate(seed_offset)
    if episodes != expected:
        raise ValueError('frozen episode allocation differs from the fixed protocol')
    return dict(calibration=sum(e['role'] == 'calibration' for e in episodes),
                evaluation=sum(e['role'] == 'evaluation' for e in episodes),
                windows=len(episodes) * WINDOWS_PER_EPISODE)


def verify_seed_separation(spec, calibration_seeds=(), evaluation_seeds=(), development_seeds=()):
    """Fresh roles must be seed-disjoint from each other and all historical roles."""
    historical = {
        'training': {row['state']['rng_seed'] for row in spec.get('training', ())},
        'prior_calibration': {row['state']['rng_seed'] for row in spec.get('prior_calibration', ())},
        'development': set(development_seeds),
    }
    fresh = {'calibration': list(calibration_seeds), 'evaluation': list(evaluation_seeds)}
    for name, seeds in fresh.items():
        if len(set(seeds)) != len(seeds):
            raise ValueError(f'duplicate {name} seeds')
    for name, seeds in fresh.items():
        for other, other_seeds in historical.items():
            if set(seeds) & other_seeds:
                raise ValueError(f'{name} and {other} share seeds')
    if set(fresh['calibration']) & set(fresh['evaluation']):
        raise ValueError('calibration and evaluation share seeds')
    groups = historical | {name: set(seeds) for name, seeds in fresh.items()}
    return {name: len(seeds) for name, seeds in groups.items()}


def margin_report(decision, target=TARGET):
    """Attach the equivalent zero-event p value and Bonferroni adjustment."""
    episodes = decision.get('episodes', 0)
    zero_event = (1 - target) ** episodes
    rows = []
    for row in decision.get('margins', ()):
        p = zero_event if row['harmful_episodes'] == 0 else None
        rows.append(dict(row, zero_event_p_value=p,
                         adjusted_zero_event_p_value=None if p is None else
                         min(1., decision['family_size'] * p),
                         screen='pass' if row['pass_target'] else 'abstain'))
    return rows


def gate_screen(rows, protocol=PROTOCOL):
    return gate_decision(rows, target=protocol['target'], confidence=protocol['confidence'],
                         margins=tuple(protocol['margins']))


def paired_utility(rows, candidate, baseline, allocation):
    """Compare window gains, resampling episodes within their fixed demand strata."""
    by_episode = {}
    for row, new, old in zip(rows, candidate, baseline, strict=True):
        gain = (new[1] if new[0] else 0.) - (old[1] if old[0] else 0.)
        by_episode.setdefault(row['episode_id'], []).append(gain)
    groups = [
        [mean(values) for episode, values in by_episode.items() if allocation[episode]['regime'] == regime]
        for regime in ('ordinary', 'shift')
    ]
    count = len(by_episode)
    rng = random.Random(1981)
    draws = sorted(sum(sum(rng.choices(group, k=len(group))) for group in groups) / count
                   for _ in range(5000))
    return dict(gain=mean(map(mean, by_episode.values())), ci95=[draws[124], draws[4874]])


def as_stored(value):
    return None if value is None else list(value) if isinstance(value, tuple) else value


def verify_frozen(directory):
    directory = Path(directory)
    spec = json.loads((directory / 'frozen.json').read_text(encoding='utf-8'))
    for name, expected in spec.get('source_sha256', {}).items():
        path = directory / 'source' / name
        if not path.is_file() or sha(path) != expected:
            raise ValueError('frozen source mismatch: ' + name)
    prior = directory / 'source' / 'prior' / 'frozen.json'
    if not prior.is_file() or sha(prior) != spec.get('prior_sha256'):
        raise ValueError('prior specification mismatch')
    if spec.get('collector_module') != COLLECTOR_MODULE or spec.get('gate') != 'production':
        raise ValueError('collector must be the regime-residual collector with production gate')
    verify_allocation(spec.get('episodes'), spec.get('seed_offset', 0))
    return spec


def freeze(prior, output, seed_offset=0, timeout_s=1500):
    if type(seed_offset) is not int or seed_offset < 0:
        raise ValueError('seed_offset must be a non-negative integer')
    if type(timeout_s) is not int or timeout_s < 1:
        raise ValueError('timeout_s must be a positive integer')
    prior, output = Path(prior).resolve(), Path(output).resolve()
    source = json.loads(prior.read_text(encoding='utf-8'))
    if (not isinstance(source.get('training'), list) or not isinstance(source.get('calibration'), list)
            or not isinstance(source.get('lane_model'), str) or not isinstance(source.get('gate'), str)
            or not isinstance(source.get('development_manifest_sha256'), str)):
        raise ValueError('prior frozen input lacks training, calibration, lane_model, gate or development hash')
    episodes = allocate(seed_offset)
    prior_threshold = threshold(source['calibration'], source['gate'])
    output.mkdir(parents=True, exist_ok=False)
    try:
        _, _, env = environment()
        config = replace(configuration('common_mild'), max_shadow_slots=1).validate()
        hashes = {}
        for name in closure_paths():
            path = ROOT / name
            if not path.is_file():
                raise ValueError('source closure file missing: ' + name)
            target = output / 'source' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            hashes[name] = sha(target)
        prior_target = output / 'source' / 'prior' / 'frozen.json'
        prior_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(prior, prior_target)
        spec = dict(
            version=VERSION, status='prospective-frozen',
            frozen_at=datetime.now(timezone.utc).isoformat(),
            source_sha256=hashes, prior_sha256=sha(prior_target), environment=env,
            prior=dict(version=source.get('version'), gate=source['gate'],
                       lane_model=source['lane_model'], threshold=as_stored(prior_threshold),
                       sha256=sha(prior)),
            training=source['training'], prior_calibration=source['calibration'],
            prior_gate=source['gate'], prior_threshold=as_stored(prior_threshold),
            lane_model=source['lane_model'], calibration=[],
            development_manifest_sha256=source['development_manifest_sha256'],
            episodes=episodes, windows_per_episode=WINDOWS_PER_EPISODE, horizon_s=40,
            conditions=['common_mild'], configuration={'common_mild': asdict(config)},
            collector_module=COLLECTOR_MODULE, gate='production', seed_offset=seed_offset,
            timeout_s=timeout_s,
            minimum_memory_bytes=SAFETY_BYTES, startup_reserve_bytes=384 * 1024**2,
            protocol=dict(PROTOCOL,
                          primary='fresh calibration episode-harm gate at 15% target with 95% family confidence',
                          secondary='prior fixed target, fresh calibration quantiles, historical certificate, '
                                    'production only and per-regime metrics',
                          uncertainty='5000 whole-episode percentile bootstrap, 95%; fixed regime strata for paired utility',
                          reference='H40 exact SUMO intervention and production-action replay',
                          gate='fixed four-margin family; zero harmful episodes required for a bound; '
                               'any harmful episode abstains at that margin'),
        )
        verify_seed_separation(spec, [e['seed'] for e in episodes if e['role'] == 'calibration'],
                               [e['seed'] for e in episodes if e['role'] == 'evaluation'])
        write(output / 'frozen.json', spec)
        seal(output, 'passed')
    except Exception as error:
        seal(output, 'failed', f'{type(error).__name__}: {error}')
        raise
    print(json.dumps(dict(frozen=str(output), sha256=sha(output / 'frozen.json'), episodes=len(episodes))))


def collect(frozen, output):
    frozen, output = Path(frozen).resolve(), Path(output).resolve()
    verify_frozen(frozen)
    bounded_collect(frozen, output)


def verify_online(raw, rows, hashes):
    """The decision log must precede and exactly match each stored prediction."""
    for row in rows:
        path = raw / row['episode_id'] / f"window-{row['epoch']}" / 'decision-model.json'
        decision = checked(raw, path.relative_to(raw).as_posix(), hashes)
        if (decision.get('anchor_hash') != row['anchor']['snapshot_id']
                or decision.get('at', float('inf')) >= row['reference_completed_at']
                or decision.get('production_action') != row['production_action']
                or decision.get('advised_action') is not None
                or decision.get('predictions') != row['predictions']['corrected']
                or not row.get('authoritative_trajectory_preserved')):
            raise ValueError(f"online decision log verification failed: {row['row_id']}")
    return dict(verified=True, windows=len(rows), gate='production')


def advice_choices(rows, gate, operating_point):
    choices = []
    for row in rows:
        action = advice(row['predictions']['corrected'], row['production_action'], row['row_id'],
                        gate, operating_point)
        truth = (0. if action is None else
                 row['reference'][action] - row['reference'][row['production_action']])
        choices.append((action is not None, truth, None))
    return choices


def certificate_choices(rows, original, certificate):
    choices = []
    for row, features in prepare(rows, original):
        choice = gated(row, features, 'full', certificate)
        production = row['production_action']
        truth = row['reference'][choice['action']] - row['reference'][production]
        violation = any(candidate['predicted_advantage'] -
                        (row['reference'][candidate['action']] - row['reference'][production]) > candidate['bound']
                        for candidate in choice['certificate']['candidates'])
        choices.append((choice['advised'], truth, violation))
    return choices


def analyse(raw, development, output):
    raw, development, output = (Path(raw).resolve(), Path(development).resolve(), Path(output).resolve())
    if any(output.is_relative_to(source) for source in (raw, development)):
        raise ValueError('output must be outside input archives')
    output.mkdir(parents=True, exist_ok=False)
    status, failure = 'failed', None
    try:
        rows, spec, hashes = evidence(raw)
        frozen_sources = verify_sources(spec, raw / 'frozen.json')
        prior_file = raw / 'source' / 'prior' / 'frozen.json'
        if sha(prior_file) != spec.get('prior_sha256'):
            raise ValueError('prior specification changed')
        if spec.get('collector_module') != COLLECTOR_MODULE or spec.get('gate') != 'production':
            raise ValueError('collector/gate identity differs from the prospective protocol')
        history, _, _ = evidence(development)
        if spec.get('development_manifest_sha256') != sha(development / 'manifest.json'):
            raise ValueError('wrong immutable development source')
        verify_allocation(spec['episodes'], spec.get('seed_offset', 0))
        role = {episode['episode_id']: episode for episode in spec['episodes']}
        calibration = [row for row in rows if role[row['episode_id']]['role'] == 'calibration']
        evaluation = [row for row in rows if role[row['episode_id']]['role'] == 'evaluation']
        if any(row['state']['rng_seed'] != role[row['episode_id']]['seed'] for row in rows):
            raise ValueError('captured state seed differs from episode allocation')
        independence = verify_seed_separation(
            spec, [e['seed'] for e in role.values() if e['role'] == 'calibration'],
            [e['seed'] for e in role.values() if e['role'] == 'evaluation'],
            [row['state']['rng_seed'] for row in history])
        augment(raw, rows, hashes)
        rows = materialize(rows, ResidualPredictor(spec['training'], spec['lane_model']))
        calibration = [row for row in rows if role[row['episode_id']]['role'] == 'calibration']
        evaluation = [row for row in rows if role[row['episode_id']]['role'] == 'evaluation']
        recomputation = corrected_recomputation(spec, rows)
        if not recomputation.get('verified'):
            raise ValueError('corrected prediction recomputation failed')
        online = verify_online(raw, rows, hashes)

        protocol = spec['protocol']
        gate = gate_screen(calibration, protocol)
        prior_threshold = threshold(spec['prior_calibration'], spec['prior_gate'])
        stored_threshold = spec['prior_threshold']
        prior_verified = as_stored(prior_threshold) == stored_threshold
        if not prior_verified:
            raise ValueError('prior threshold does not match the frozen specification')
        fresh_thresholds = {method: gate_threshold(calibration, 'corrected', method)
                            for method in ('selected_episode', 'decision')}

        original = system([row for row in history if row['split'] == 'train'], 'common_mild')
        certificate = fit_calibration(prepare([row for row in history if row['split'] == 'calibration'],
                                              original), original, 'full', sha(development / 'dataset.json'))
        methods = {
            'prior_fixed_target': advice_choices(evaluation, spec['prior_gate'], prior_threshold),
            'selected_episode': advice_choices(evaluation, 'selected_episode',
                                               fresh_thresholds['selected_episode']),
            'decision': advice_choices(evaluation, 'decision', fresh_thresholds['decision']),
            'original_certificate': certificate_choices(evaluation, original, certificate),
            'production_only': [(False, 0., None)] * len(evaluation),
            'episode_harm_gate': episode_choices(evaluation, gate['selected_margin']),
        }
        comparisons = {name: summary_metrics(evaluation, choices) for name, choices in methods.items()}
        by_regime = {}
        for regime in ('ordinary', 'shift'):
            indices = [index for index, row in enumerate(evaluation)
                       if role[row['episode_id']]['regime'] == regime]
            if not indices:
                continue
            subset = [evaluation[index] for index in indices]
            by_regime[regime] = {name: summary_metrics(subset, [choices[index] for index in indices])
                                 for name, choices in methods.items()}
        intervals = {name: dict(overall=metrics['utility_ci'],
                                **{regime: by_regime[regime][name]['utility_ci'] for regime in by_regime})
                     for name, metrics in comparisons.items()}
        primary = comparisons['episode_harm_gate']
        effect = dict(primary='episode_harm_gate', reference='production_only',
                      net_gain=primary['net_gain'], utility_ci=primary['utility_ci'],
                      coverage=primary['coverage'], harm_count=primary['harm_count'],
                      harm_per_eligible=primary['harm_per_eligible'],
                      by_regime={regime: dict(net_gain=by_regime[regime]['episode_harm_gate']['net_gain'],
                                              utility_ci=by_regime[regime]['episode_harm_gate']['utility_ci'],
                                              coverage=by_regime[regime]['episode_harm_gate']['coverage'],
                                              harm_count=by_regime[regime]['episode_harm_gate']['harm_count'])
                                 for regime in by_regime})
        report = dict(
            status='prospective offline analysis', frozen_version=spec.get('version'),
            frozen_sha256=sha(raw / 'frozen.json'), module_sha256=sha(Path(__file__).resolve()),
            frozen_sources=frozen_sources, prior_sha256=spec['prior_sha256'],
            prior_threshold_verified=prior_verified, independence=independence,
            calibration=dict(windows=len(calibration), episodes=len({row['episode_id'] for row in calibration}),
                             regime_mixture=dict(Counter(role[row['episode_id']]['regime']
                                                         for row in calibration))),
            evaluation=dict(windows=len(evaluation), episodes=len({row['episode_id'] for row in evaluation}),
                            regime_mixture=dict(Counter(role[row['episode_id']]['regime']
                                                        for row in evaluation))),
            recomputation=recomputation, online_log_verification=online,
            screening=gate, margins=margin_report(gate, protocol['target']),
            threshold=dict(prior=dict(gate=spec['prior_gate'], operating_point=stored_threshold,
                                      verified=prior_verified),
                           fresh=fresh_thresholds, selected_margin=gate['selected_margin']),
            comparisons=comparisons, intervals=intervals, effect=effect, by_regime=by_regime,
            paired_utility_vs_comparators={
                name: paired_utility(evaluation, methods['episode_harm_gate'], values, role)
                for name, values in methods.items() if name != 'episode_harm_gate'},
            fixed_margin_evaluation={str(margin): summary_metrics(
                evaluation, episode_choices(evaluation, margin)) for margin in protocol['margins']},
            protocol=protocol,
            limitations=[
                'The target is the mixture-average probability of any harmful advice per episode, '
                'not conditional risk per issued advice or risk within either regime.',
                'The zero-event bound relies on independent fresh episodes and the frozen ordinary/shifted mixture.',
                'The historical certificate is a different-cohort comparator and is not a prospective guarantee.',
                'This implementation contains no scientific evidence until the frozen collection is completed.',
            ])
        write(output / 'report.json', report)
        write(output / 'command.json', dict(
            argv=['python', '-m', 'experiments.csc_risk_prospective', 'analyse', '--raw', str(raw),
                  '--development', str(development), '--output', str(output)],
            raw_manifest_sha256=sha(raw / 'manifest.json'),
            development_manifest_sha256=sha(development / 'manifest.json'),
            frozen_sha256=sha(raw / 'frozen.json'), module_sha256=sha(Path(__file__).resolve())))
        status = 'passed'
    except Exception as error:
        failure = dict(type=type(error).__name__, message=str(error))
        raise
    finally:
        seal(output, status, failure)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('freeze', 'collect', 'analyse'))
    parser.add_argument('--prior', type=Path)
    parser.add_argument('--frozen', type=Path)
    parser.add_argument('--raw', type=Path)
    parser.add_argument('--development', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--seed-offset', type=int, default=0,
                        help='non-negative offset added to every fresh episode seed')
    parser.add_argument('--timeout-s', type=int, default=1500,
                        help='positive collection wall-time cap in seconds')
    args = parser.parse_args(argv)
    if args.command == 'freeze':
        if args.prior is None:
            parser.error('freeze requires --prior')
        freeze(args.prior, args.output, seed_offset=args.seed_offset, timeout_s=args.timeout_s)
    elif args.command == 'collect':
        if args.frozen is None:
            parser.error('collect requires --frozen')
        collect(args.frozen, args.output)
    else:
        if args.raw is None or args.development is None:
            parser.error('analyse requires --raw and --development')
        analyse(args.raw, args.development, args.output)


if __name__ == '__main__':
    main()
