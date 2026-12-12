"""원고 그림 7~8 (사례 예시 해: 간트, 갑판 배치). 2013-04-01 60일 창, BRKGA + 상위 5개 확장 CP.

    python model/fig_case.py [--fitness mix]      # 출력: drafts/figures/fig_case_gantt.png, fig_case_layouts.png
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'model'))
os.chdir(ROOT)
from datetime import date

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch

import pilots
from data import Data
from pilots import make_cfg, run_phase1, top_k_groupings, SEED
from real_v2 import FAMILY, load_instance, solve_real_cp, validate_real, assign_with_maintenance
from validate import placed_size

parser = argparse.ArgumentParser()
parser.add_argument('--fitness', default=None)
args = parser.parse_args()
if args.fitness:
    pilots.set_default_fitness(args.fitness)
inst = load_instance(date(2013, 4, 1), 60)
cfg = make_cfg(); data = Data(); data.job_list, data.machines = inst.job_list, inst.machines
model_s, model_c, bl, info = run_phase1(cfg, data, 'OBRKGA', SEED)
best = None
for cand, _, _ in top_k_groupings(cfg, model_s, data, 5):
    v, st = solve_real_cp(cand, inst, 12)
    if v is not None and (best is None or v < best[0]):
        best = (v, cand)
v, sol = best
errs = validate_real(sol, inst, v)
sched = assign_with_maintenance(sol, inst)
print('jobs', len(inst.job_list), 'E/T', v, 'batches', len(sol), 'valid', not errs)
S = {'inst': inst, 'batches': sol, 'schedule': sched, 'et': v}
OUT = os.path.join(ROOT, 'drafts', 'figures')
os.makedirs(OUT, exist_ok=True)
inst, batches, sched = S['inst'], S['batches'], S['schedule']
NAMES = {v: k for k, v in FAMILY.items()}
COL = {0: '#257de0', 1: '#f47230', 2: '#00b894', 3: '#f2a600'}
TEXT, MUTED, GRID = '#191919', '#666666', '#e5e5e5'
plt.rcParams.update({'font.size': 8.5, 'axes.edgecolor': MUTED, 'xtick.color': MUTED, 'ytick.color': MUTED})
W, H = inst.machines.width, inst.machines.height

# Fig: deck layouts (two voyages per family present, sorted by start time)
fams = sorted({b.family for b in batches})
chosen = []
for f in fams:
    chosen += sorted([b for b in batches if b.family == f], key=lambda b: b.start_time)[:2]
fig, axes = plt.subplots(len(chosen), 1, figsize=(6.4, 1.25 * len(chosen)))
for ax, b in zip(axes, chosen):
    ax.add_patch(Rectangle((0, 0), W, H, fc='white', ec=MUTED, lw=0.8))
    for pj in b.placed_job_list:
        w, h = placed_size(pj)
        ax.add_patch(Rectangle((pj.x, pj.y), w, h, fc=COL[b.family], alpha=0.35, ec=COL[b.family], lw=0.9))
    area = sum(placed_size(pj)[0] * placed_size(pj)[1] for pj in b.placed_job_list) / (W * H) * 100
    ax.set_xlim(-2, W + 2); ax.set_ylim(-2, H + 2); ax.set_aspect('equal'); ax.axis('off')
    ax.text(W + 6, H / 2, f'{NAMES[b.family]} · day {b.start_time}–{b.end_time}\n{len(b.placed_job_list)} jobs · {area:.0f}% deck',
            va='center', ha='left', fontsize=7.5, color=TEXT)
fig.savefig(os.path.join(OUT, 'fig_case_layouts.png'), dpi=220, bbox_inches='tight')
plt.close(fig)

# Fig: Gantt of voyages per barge
fig, ax = plt.subplots(figsize=(6.6, 3.2))
common_off = set.intersection(*[inst.holidays[f] for f in fams])
for d in sorted(common_off):
    ax.axvspan(d, d + 1, color='#f2f2f2', lw=0, zorder=0)
m_days = sorted(inst.maintenance_days)
for k, row in enumerate(sched):
    for i in row:
        b = batches[i]
        ax.barh(k, b.end_time - b.start_time, left=b.start_time, height=0.62, color=COL[b.family],
                edgecolor='white', lw=1.2, zorder=2)
        med = sorted(b.due_date_list)[len(b.due_date_list) // 2]
        ax.plot([med, med], [k - 0.36, k + 0.36], color=TEXT, lw=1.2, zorder=3)
# maintenance: assigned to the barge that is free at its start (see assign_with_maintenance)
if m_days:
    ends = {}
    for k, row in enumerate(sched):
        ends[k] = max([batches[i].end_time for i in row if batches[i].start_time < m_days[0]] or [-1])
    free = [k for k in ends if ends[k] <= m_days[0]]
    mk = max(free, key=lambda k: ends[k]) if free else None
    if mk is not None:
        ax.barh(mk, m_days[-1] + 1 - m_days[0], left=m_days[0], height=0.62, fc='white', ec=MUTED, hatch='////',
                lw=0.8, zorder=2)
ax.set_yticks(range(len(sched)), [f'Barge {k + 1}' for k in range(len(sched))])
ax.invert_yaxis()
ax.set_xlabel('Day (relative to window start − 30)')
ax.xaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
for s in ('top', 'right'):
    ax.spines[s].set_visible(False)
handles = [Patch(color=COL[f], label=f'Facility {NAMES[f]}') for f in fams]
handles += [Patch(fc='white', ec=MUTED, hatch='////', label='Maintenance'), Patch(color='#f2f2f2', label='Non-working day (all)'),
            plt.Line2D([0], [0], color=TEXT, lw=1.2, label='Median due date')]
ax.legend(handles=handles, frameon=False, fontsize=7, ncol=3, loc='upper left', bbox_to_anchor=(0, 1.22))
fig.savefig(os.path.join(OUT, 'fig_case_gantt.png'), dpi=220, bbox_inches='tight')
print('ok', len(chosen), 'layouts')
