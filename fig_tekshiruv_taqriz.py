"""OAK-2 uchun 2-rasm: v2 usuli topgan nafas tezligi haqiqiy tezlikka nisbatan (16 yozuv).

Shakl (doira/kvadrat) va to'ldirish to'plamni ajratadi — oq-qora chop etishda ham o'qiladi.
    python fig_tekshiruv.py -> figs/fig_tekshiruv.png
"""
import glob
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MultipleLocator

from csi_analyze import analyze

R = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(R, 'data')
dev = sorted(glob.glob(os.path.join(D, '20261207_14*_nafas_*[!c].csv'))
             + glob.glob(os.path.join(D, '20261209_*_nafas_*_pcap.csv')))
dev = [f for f in dev if os.path.exists(f[:-4] + '_cues.txt')]
held = sorted(glob.glob(os.path.join(D, '20261210_*_nafas_*_tekshiruv.csv')))
assert len(dev) == 9 and len(held) == 7, (len(dev), len(held))


def point(f):
    ref = 30.0 / np.median(np.diff(np.loadtxt(f[:-4] + '_cues.txt')))
    return ref, analyze(f, skip=4)['br']


a, b = np.array([point(f) for f in dev]), np.array([point(f) for f in held])
empty = analyze(os.path.join(D, '20261210_100611_bosh_xona_1.csv'), skip=4)['br']
print('bo\'sh xona', empty, '\nishlab chiqish\n', a.round(1), '\nmustaqil\n', b.round(1))

plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 13})
INK, MUTE, BLUE = '#1f1f1e', '#77756f', '#2a78d6'
fig, ax = plt.subplots(figsize=(6.6, 5.4))
x = np.array([4, 22])
ax.fill_between(x, x - 1, x + 1, color='#e9e8e4', lw=0, zorder=1)
ax.plot(x, x, color=MUTE, lw=1, zorder=2)
ax.axhline(empty, color=MUTE, lw=1, ls=(0, (5, 4)), zorder=2)
ax.text(21.8, 6.5, f"bo‘sh xonadagi soxta cho‘qqi: {empty:.1f}".replace('.', ','), ha='right', color=INK, fontsize=12)
ax.text(15.2, 17.0, 'aniq moslik ±1', rotation=45, color=INK, fontsize=12, ha='center', va='center')
ax.plot(a[:, 0], a[:, 1], 's', ms=9, mfc='white', mec=INK, mew=1.5, zorder=4, label='ishlab chiqish to‘plami (9 yozuv)')
ax.plot(b[:, 0], b[:, 1], 'o', ms=10, mfc=BLUE, mec='white', mew=1.2, zorder=5, label='mustaqil to‘plam (7 yozuv)')
ax.set(xlim=(5, 22), ylim=(5, 22), aspect='equal',
       xlabel='Metronom bilan belgilangan tezlik, marta/daq', ylabel='Usul bahosi, marta/daq')
for s in (ax.xaxis, ax.yaxis):
    s.set_major_locator(MultipleLocator(2))
ax.grid(color='#efeeea', lw=0.8, zorder=0)
ax.set_axisbelow(True)
for s in ('top', 'right'):
    ax.spines[s].set_visible(False)
ax.legend(loc='upper left', frameon=False, fontsize=12, handletextpad=0.4)
fig.tight_layout()
out = os.path.join(R, 'figs', 'fig_tekshiruv_taqriz.png')
fig.savefig(out, dpi=200)
print(out)
