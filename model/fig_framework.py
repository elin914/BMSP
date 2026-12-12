"""원고 그림 2 (프레임워크 개요). 출력: drafts/figures/fig_framework.png"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

fig, ax = plt.subplots(figsize=(9.0, 4.2))
ax.set_xlim(0, 100); ax.set_ylim(0, 50); ax.axis('off')
INK, MUTED, S1, S2, EDGE = '#1f2328', '#57606a', '#eef4fb', '#f3f0fa', '#8c959f'

def box(x, y, w, h, text, fc='white', ec=EDGE, fs=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.4,rounding_size=1.2', fc=fc, ec=ec, lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, color=INK,
            fontweight='bold' if bold else 'normal', wrap=True)

def arrow(x1, y1, x2, y2, text=None, rad=0.0, tx=0, ty=0):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='-|>', color=MUTED, lw=1.1, connectionstyle=f'arc3,rad={rad}'))
    if text:
        ax.text((x1 + x2) / 2 + tx, (y1 + y2) / 2 + ty, text, fontsize=7.5, color=MUTED, ha='center', va='center')

# stage containers
ax.add_patch(FancyBboxPatch((1, 2), 60, 45, boxstyle='round,pad=0.4,rounding_size=2', fc=S1, ec='none'))
ax.add_patch(FancyBboxPatch((65, 2), 34, 45, boxstyle='round,pad=0.4,rounding_size=2', fc=S2, ec='none'))
ax.text(3, 44.5, 'Stage 1 — screening groupings (BRKGA)', fontsize=9.5, color=INK, fontweight='bold', va='center')
ax.text(67, 44.5, 'Stage 2 — temporal decisions (CP)', fontsize=9.5, color=INK, fontweight='bold', va='center')

# stage 1 decoder chain
box(3, 30, 15, 8, 'Population of\nrandom-key\nchromosomes')
box(23, 30, 15, 8, 'Sort keys\n→ job sequence')
box(43, 30, 15, 8, 'HBFF packing\n(due-date-aware\nbest fit, EMS)')
box(43, 15, 15, 8, 'RCBS schedule (UB)\n+ relaxed\nbound (LB)', fs=7.6)
box(23, 15, 15, 8, 'Fitness = (#batches,\n(UB + LB) / 2),\nlexicographic', fs=7.6)
box(3, 15, 15, 8, 'Elite copy, biased\ncrossover,\nrandom mutants')
arrow(18.6, 34, 22.4, 34); arrow(38.6, 34, 42.4, 34); arrow(50.5, 29.4, 50.5, 23.6)
arrow(42.4, 19, 38.6, 19); arrow(22.4, 19, 18.6, 19); arrow(10.5, 23.6, 10.5, 29.4)
ax.text(30.5, 26.6, 'decoder', fontsize=7.5, color=MUTED, ha='center', style='italic')
box(23, 4, 35, 6.5, 'Archive of evaluated groupings', fs=8)
arrow(30.5, 14.4, 30.5, 11.1)

# stage 2 (flows upward)
box(68, 4, 28, 6.5, 'Top-k distinct groupings with\nthe minimum number of batches', fs=7.8)
box(68, 16, 28, 10.5, 'CP model per grouping (time limit T/k)\ntime windows · machine capacity\nloading resource (distinct starts)\n[+ calendars, spacing, maintenance]', fs=7.8)
box(68, 31.5, 28, 6.5, 'Best schedule (reported)', bold=True, fs=8.5)
arrow(58.6, 7.2, 67.4, 7.2)
arrow(82, 11.1, 82, 15.4); arrow(82, 27.1, 82, 30.9)
import os
plt.savefig(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'drafts', 'figures', 'fig_framework.png'), dpi=220, bbox_inches='tight')
print('saved')
