"""Reproducible descriptive figure packet for the frozen regime-balanced predictor.

Figures only consume the frozen fresh collection, its verified analysis report and the
development archive pinned by the frozen manifest. Nothing is refitted on fresh data.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from statistics import mean
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from csc.sumo_interventions import ACTION_CHOICES
from experiments.action_transfer_models import ResidualPredictor
from experiments.action_transfer_analyze import system, uniform
from experiments.csc_method_improvement import augment, checked, evidence, load, metrics, selected
from experiments.csc_regime_residual import materialize
from experiments.sumo_o5 import sha, write

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / 'results/csc-regime-residual-freeze-20261118-v1/frozen.json'
SPLITS = ('test', 'shift')
REGIME = {'test': 'ordinary', 'shift': 'shift'}
COVERAGE_TARGETS = (.10, .20, .30, .40, .50, .70, 1.)
SOURCE_FILES = (
    'experiments/csc_decision_figures.py', 'experiments/csc_regime_residual.py',
    'experiments/csc_method_improvement.py', 'experiments/action_transfer_models.py',
    'experiments/action_transfer_analyze.py', 'experiments/sumo_lane_predictor.py',
    'experiments/sumo_o5.py',
)
COLORS = ('#4C72B0', '#DD8452', '#55A868', '#C44E52')


def fixed_limit(calibration, coverage):
    """Frozen-cohort fixed-coverage threshold over the corrected model's advantage."""
    scores = sorted((selected(r, r['predictions']['corrected'])[1], uniform(r['row_id'])) for r in calibration)
    kept = min(len(scores), max(1, math.ceil(coverage * len(scores))))
    return scores[-kept]


def fixed_choice(row, limit):
    """The existing fixed gate: positive predicted advantage and passing the frozen limit."""
    action, advantage, _ = selected(row, row['predictions']['corrected'])
    return action if advantage > 0 and (advantage, uniform(row['row_id'])) >= limit else None


def coverage_curve(rows, calibration, targets=COVERAGE_TARGETS):
    points = []
    for target in targets:
        limit = fixed_limit(calibration, target)
        advised, gains = [], []
        for row in rows:
            chosen = fixed_choice(row, limit)
            take = chosen is not None
            truth = selected(row, row['predictions']['corrected'])[2]
            gains.append(truth if take else 0.)
            if take:
                advised.append(truth)
        points.append(dict(target=target, advised=len(advised), actual_coverage=len(advised) / len(rows),
                           selective_harm=mean(v < -1e-9 for v in advised) if advised else None,
                           utility=mean(gains)))
    return points


def differential_mae(rows, predictions):
    """Mean |predicted advantage - reference advantage| per alternative action."""
    groups = defaultdict(list)
    for row, pred in zip(rows, predictions, strict=True):
        production = row['production_action']
        for action in ACTION_CHOICES:
            if action == production:
                continue
            error = (pred[action] - pred[production]) - (row['reference'][action] - row['reference'][production])
            groups[action].append(abs(error))
    return {action: mean(values) for action, values in groups.items()}


def selected_advantage(rows, predictions):
    points = []
    for row, pred in zip(rows, predictions, strict=True):
        _, advantage, truth = selected(row, pred)
        points.append([advantage, truth])
    return points


def _close(left, right):
    if isinstance(left, dict) and isinstance(right, dict):
        return set(left) == set(right) and all(_close(left[k], right[k]) for k in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(_close(a, b) for a, b in zip(left, right))
    if left is None or right is None:
        return left is right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return math.isclose(left, right, rel_tol=1e-9, abs_tol=1e-9)
    return left == right


def recompute(raw, rows, spec, hashes, development):
    """Rebuild every plotted prediction from frozen inputs; no fresh-data fitting."""
    augment(raw, rows, hashes)
    fit = ResidualPredictor(spec['training'], spec['lane_model'])
    rows = materialize(rows, fit)
    history, _, _ = evidence(development)
    if {r['seed'] for r in rows} & {r['seed'] for r in history}:
        raise ValueError('fresh evaluation overlaps development seeds')
    original = system([r for r in history if r['split'] == 'train'], 'common_mild')
    names = ('common_mild', spec['lane_model'], 'original_residual', 'corrected')
    data = {'metrics': {}, 'differential': {}, 'selected': {}}
    for split in SPLITS:
        cohort = [r for r in rows if r['split'] == split]
        predictions = {name: [r['predictions'][name] for r in cohort]
                       for name in ('common_mild', spec['lane_model'], 'corrected')}
        predictions['original_residual'] = [original['predictor'].predict(r) for r in cohort]
        data['metrics'][split] = {name: metrics(cohort, predictions[name]) for name in names}
        data['differential'][split] = {name: differential_mae(cohort, predictions[name]) for name in names}
        data['selected'][split] = {name: selected_advantage(cohort, predictions[name]) for name in names}
    data['rows'] = rows
    return data


def inputs(raw, analysis, development):
    rows, spec, hashes = evidence(raw)
    if spec != load(FREEZE):
        raise ValueError('fresh frozen specification differs from the freeze archive')
    monitor = checked(raw, 'monitor.json', hashes)
    summary = checked(raw, 'summary.json', hashes)
    if sha(raw / 'stdout.txt') != hashes['stdout.txt']:
        raise ValueError('stdout hash mismatch')
    if summary.get('status') != 'collected' or summary.get('authority_mismatches') != 0:
        raise ValueError('incomplete collection summary')
    manifest = load(analysis / 'manifest.json')
    if manifest['status'] != 'passed' or sha(analysis / 'report.json') != manifest['sha256']['report.json']:
        raise ValueError('incomplete analysis report')
    report = load(analysis / 'report.json')
    if report['raw_manifest_sha256'] != sha(raw / 'manifest.json'):
        raise ValueError('analysis report belongs to another collection')
    if sha(development / 'manifest.json') != spec['development_manifest_sha256']:
        raise ValueError('development archive is not the frozen development source')
    for rel in SOURCE_FILES:
        expected = spec['source_sha256'].get(rel)
        if expected and sha(ROOT / rel) != expected:
            raise ValueError(f'consumed source differs from frozen source: {rel}')
    completed = [json.loads(line) for line in (raw / 'stdout.txt').read_text(encoding='utf-8').splitlines() if line]
    return dict(rows=rows, spec=spec, hashes=hashes, monitor=monitor, summary=summary,
                report=report, completed=completed)


def figure_data(raw, analysis, development):
    checked_inputs = inputs(raw, analysis, development)
    spec = checked_inputs['spec']
    data = recompute(raw, checked_inputs['rows'], spec, checked_inputs['hashes'], development)
    rows = data.pop('rows')
    for split in SPLITS:
        reported = checked_inputs['report']['regime_results'][split]['predictors']
        for name, values in data['metrics'][split].items():
            if not _close(values, reported[name]):
                raise ValueError(f'reconstruction disagrees with report: {split}/{name}')
    calibration = spec['calibration']
    curves = {split: coverage_curve([r for r in rows if r['split'] == split], calibration)
              for split in SPLITS}
    samples = [(m['elapsed_s'], m['available_memory_bytes']) for m in checked_inputs['monitor']
               if m.get('elapsed_s') is not None and m.get('available_memory_bytes') is not None]
    step = max(1, len(samples) // 150)
    sampled = [[round(t, 3), int(b)] for t, b in samples[::step]]
    if samples and sampled[-1] != [round(samples[-1][0], 3), int(samples[-1][1])]:
        sampled.append([round(samples[-1][0], 3), int(samples[-1][1])])
    contrasts = {split: {'regret_reduction': checked_inputs['report']['regime_results'][split]['regret_reduction'],
                         'ci95': checked_inputs['report']['regime_results'][split]['regret_reduction_ci95']}
                 for split in SPLITS}
    counts = {k: checked_inputs['summary'].get(k) for k in
              ('episodes', 'windows', 'reference_rollouts', 'requested_model_branches', 'same_action_replays')}
    counts['stdout_completed_episodes'] = len(checked_inputs['completed'])
    payload = dict(status='descriptive figure packet', fresh_inputs=dict(
        raw_manifest_sha256=sha(raw / 'manifest.json'), analysis_manifest_sha256=sha(analysis / 'manifest.json'),
        analysis_report_sha256=sha(analysis / 'report.json'), freeze_frozen_sha256=sha(FREEZE),
        development_manifest_sha256=sha(development / 'manifest.json')),
        source_sha256={rel: sha(ROOT / rel) for rel in SOURCE_FILES},
        design=dict(lane_model=spec['lane_model'], gate=spec['gate'], episodes=len(spec['episodes']),
                    windows_per_episode=spec['windows_per_episode'], horizon_s=spec['horizon_s'],
                    calibration_windows=len(calibration), coverage_targets=list(COVERAGE_TARGETS),
                    refit_on_fresh=False),
        reported_contrasts=contrasts, predictors=data['metrics'],
        differential_mae_by_alternative=data['differential'],
        selected_advantage=data['selected'], coverage_curves=curves,
        memory=dict(floor_bytes=2 * 1024**3, sampled=samples and sampled,
                    minimum_bytes=min(b for _, b in samples) if samples else None,
                    elapsed_s=samples[-1][0] if samples else None, completion_counts=counts),
        limitations=[
            'All points are descriptive. Windows are clustered within episodes; no window-iid intervals are computed.',
            'Only the corrected-minus-original regret reduction carries the paired episode-cluster bootstrap CI already reported.',
            'Fixed-coverage thresholds are fitted on the frozen calibration cohort and applied unchanged to fresh rows.',
            'Selective harm is undefined (left missing) when a gate issues zero advice; utility is per eligible decision.',
            'Completion counts are observed totals, not timing-resolved collection events.',
            'No new method reliability, novelty or deployment claim is made.'])
    return payload


def _short(names):
    return {'common_mild': 'common_mild', names[1]: names[1],
            'original_residual': 'original (ordinary)', 'corrected': 'corrected'}


def _labels(names):
    return {'common_mild': 'common_mild analytic', names[1]: f'{names[1]} analytic',
            'original_residual': 'original residual (ordinary-trained)', 'corrected': 'regime-corrected'}


def page_advantage(fig, data, names):
    axes = fig.subplots(2, 4)
    labels = _labels(names)
    for i, split in enumerate(SPLITS):
        for j, name in enumerate(names):
            ax = axes[i, j]
            points = data['selected_advantage'][split][name]
            ax.scatter([p[0] for p in points], [p[1] for p in points], s=11, color=COLORS[j], alpha=.8)
            values = [v for p in points for v in p] + [0.]
            span = max(values) - min(values) or 1.
            low, high = min(values) - .08 * span, max(values) + .08 * span
            ax.plot([low, high], [low, high], color='#888888', lw=.7, ls='--')
            ax.axhline(0, color='#666666', lw=.5)
            ax.axvline(0, color='#666666', lw=.5)
            ax.set_xlim(low, high)
            ax.set_ylim(low, high)
            ax.set_aspect('equal', adjustable='box')
            ax.tick_params(labelsize=6)
            if i == 0:
                ax.set_title(labels[name], fontsize=8)
            if j == 0:
                ax.set_ylabel(f"{REGIME[split]}\nreference advantage", fontsize=7)
            if i == 1:
                ax.set_xlabel('selected predicted advantage', fontsize=7)
    return ('Selected predicted vs reference advantage (one point per window; the reference '
            'advantage belongs to the alternative selected by that predictor).')


def page_comparison(fig, data, names):
    axes = fig.subplots(2, 2)
    labels = _short(names)
    width = .8 / len(SPLITS)
    panels = (('pairwise_accuracy', 'Pairwise ranking accuracy', (0, 1)),
              ('beneficial_recall', 'Beneficial-sign recall', (0, 1)),
              ('harmful_recall', 'Harmful-sign recall', (0, 1)),
              ('regret', 'Top-action regret (lower is better)', None))
    for ax, (key, title, limits) in zip(axes.flat, panels, strict=True):
        for j, split in enumerate(SPLITS):
            values = [data['predictors'][split][name].get(key) for name in names]
            heights = [float('nan') if v is None else v for v in values]
            ax.bar([k + (j - .5) * width for k in range(len(names))], heights, width,
                   color=COLORS[j], label=REGIME[split])
        ax.set_xticks(range(len(names)))
        ax.set_xticklabels([labels[name] for name in names], rotation=20, ha='right', fontsize=7)
        ax.set_title(title, fontsize=8)
        ax.tick_params(labelsize=6)
        if limits:
            ax.set_ylim(*limits)
    axes.flat[0].legend(fontsize=7, frameon=False)
    lines = [f"{REGIME[split]}: {c['regret_reduction']:+.2f} [{c['ci95'][0]:+.2f}, {c['ci95'][1]:+.2f}]"
             for split, c in data['reported_contrasts'].items()]
    axes.flat[3].text(1.0, 1.0, 'reported paired episode bootstrap 95% CI\n(corrected - original regret reduction)\n'
                     + '\n'.join(lines), transform=axes.flat[3].transAxes, ha='right', va='top', fontsize=6)
    return ('Descriptive bars. Intervals are the paired episode-cluster bootstrap CIs already reported '
            'for the corrected-minus-original regret-reduction contrast; no window-iid intervals are shown.')


def page_differential(fig, data, names):
    axes = fig.subplots(1, 2, sharey=True)
    labels = _short(names)
    positions = range(len(ACTION_CHOICES))
    offsets = [-.24 + .16 * j for j in range(len(names))]
    for ax, split in zip(axes, SPLITS, strict=True):
        for j, name in enumerate(names):
            values = [data['differential_mae_by_alternative'][split][name].get(a, float('nan'))
                      for a in ACTION_CHOICES]
            ax.scatter([p + offsets[j] for p in positions], values, marker='o', s=22,
                       color=COLORS[j], label=labels[name])
        ax.set_xticks(list(positions))
        ax.set_xticklabels(ACTION_CHOICES, rotation=20, ha='right', fontsize=7)
        ax.set_title(f"{REGIME[split]} regime", fontsize=8)
        ax.set_xlabel('alternative action', fontsize=7)
        ax.tick_params(labelsize=7)
        ax.grid(axis='y', lw=.3, alpha=.4)
    axes[0].set_ylabel('differential MAE (veh-s)', fontsize=7)
    axes[1].legend(fontsize=6.5, frameon=False)
    return ('Mean absolute error of predicted minus reference action advantage, grouped by the '
            'alternative action. Actions are categorical; points are descriptive.')


def page_coverage(fig, data, names):
    axes = fig.subplots(2, 2, sharex=True)
    for i, split in enumerate(SPLITS):
        points = data['coverage_curves'][split]
        for j, (key, title) in enumerate((('selective_harm', 'selective harm rate'),
                                          ('utility', 'utility per eligible decision'))):
            ax = axes[i, j]
            grouped = defaultdict(list)
            for p in points:
                if p[key] is not None:
                    grouped[(p['actual_coverage'], p[key])].append(p['target'])
            keys = sorted(grouped)
            ax.plot([k[0] for k in keys], [k[1] for k in keys], marker='o', ms=4, lw=1, color=COLORS[0])
            if key == 'selective_harm':
                for n, ((coverage, value), targets) in enumerate(sorted(grouped.items())):
                    label = f"{min(targets):.0%}" if len(targets) == 1 else f"{min(targets):.0%}-{max(targets):.0%}"
                    ax.annotate(label, (coverage, value), fontsize=5.5,
                                xytext=(3, 2 + 7 * (n % 2)), textcoords='offset points')
                if not grouped:
                    ax.text(.5, .5, 'no advice issued', transform=ax.transAxes, ha='center', fontsize=8)
                else:
                    missing = [p['target'] for p in points if p['selective_harm'] is None]
                    if missing:
                        ax.text(.02, .98, 'no advice: ' + ', '.join(f'{t:.0%}' for t in missing),
                                transform=ax.transAxes, ha='left', va='top', fontsize=6)
                ax.set_ylim(bottom=0)
            else:
                ax.set_ylim(bottom=min(0., min((k[1] for k in keys), default=0.)))
            ax.set_title(f"{REGIME[split]} regime: {title}", fontsize=8)
            ax.tick_params(labelsize=6)
            ax.grid(lw=.3, alpha=.4)
            if i == 1:
                ax.set_xlabel('actual coverage', fontsize=7)
            if j == 0:
                ax.set_ylabel('rate', fontsize=7)
    return ('Thresholds are fixed-coverage quantiles fitted once on the frozen calibration cohort with the '
            'corrected model, then applied unchanged to fresh rows; positive predicted advantage is required. '
            'Selective harm is missing when no advice is issued; labels are target coverages. '
            'Utility is per eligible decision.')


def page_memory(fig, data, names):
    ax = fig.subplots()
    memory = data['memory']
    samples = memory['sampled'] or []
    ax.plot([s[0] for s in samples], [s[1] / 1024**3 for s in samples], lw=1, color=COLORS[0],
            label='available host memory')
    ax.axhline(2., color=COLORS[3], lw=1, ls='--', label='2-GiB minimum')
    ax.set_xlabel('collection elapsed time (s)', fontsize=8)
    ax.set_ylabel('available host memory (GiB)', fontsize=8)
    ax.set_title('Available host memory during fresh collection', fontsize=9)
    ax.tick_params(labelsize=7)
    ax.grid(lw=.3, alpha=.4)
    counts = memory['completion_counts']
    text = 'observed completion counts\n' + '\n'.join(f'{k.replace("_", " ")}: {v}' for k, v in counts.items() if v is not None)
    ax.text(.99, .97, text, transform=ax.transAxes, ha='right', va='top', fontsize=7,
            bbox=dict(facecolor='white', edgecolor='#cccccc', alpha=.9))
    ax.legend(fontsize=7, frameon=False, loc='lower right')
    return 'Host memory is sampled during collection. The 2-GiB line is the frozen minimum; counts are observed totals.'


def build(payload, output):
    output.mkdir(parents=True, exist_ok=False)
    names = ('common_mild', payload['design']['lane_model'], 'original_residual', 'corrected')
    pages = ((page_advantage, 'Selected predicted vs reference advantage'),
             (page_comparison, 'Pairwise ranking, sign recalls and top-action regret'),
             (page_differential, 'Per-alternative differential MAE by regime'),
             (page_coverage, 'Selective harm and utility vs actual coverage'),
             (page_memory, 'Host memory during fresh collection'))
    pdf_path = output / 'csc-decision-figures.pdf'
    with PdfPages(pdf_path) as pdf:
        for number, (builder, title) in enumerate(pages, 1):
            fig = plt.figure(figsize=(10, 7.2))
            note = builder(fig, payload, names)
            fig.suptitle(f'CSC frozen regime-balanced lane predictor: {title}', fontsize=10, fontweight='bold')
            fig.text(.01, .01, note + f'  [page {number}/{len(pages)}]', fontsize=6.2, va='bottom', wrap=True)
            fig.subplots_adjust(top=.85, bottom=.115, left=.07, right=.98, hspace=.38, wspace=.30)
            pdf.savefig(fig)
            plt.close(fig)
    plt.close('all')
    write(output / 'figure-data.json', payload)
    manifest = dict(status='passed', finished_at=datetime.now(timezone.utc).isoformat(),
                    command=sys.argv, figures={pdf_path.name: sha(pdf_path)},
                    figure_data_sha256=sha(output / 'figure-data.json'),
                    input_sha256=payload['fresh_inputs'], source_sha256=payload['source_sha256'],
                    matplotlib=matplotlib.__version__, refit_on_fresh=False,
                    limitations=payload['limitations'])
    write(output / 'manifest.json', manifest)
    print(json.dumps(dict(output=str(output), pdf=str(pdf_path), pages=len(pages))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('raw', 'analysis', 'development', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    target = args.output.resolve()
    for name in ('raw', 'analysis', 'development'):
        if target.is_relative_to(getattr(args, name).resolve()):
            raise ValueError(f'output must not be written inside the {name} input')
    build(figure_data(args.raw, args.analysis, args.development), args.output)


if __name__ == '__main__':
    main()
