"""Ablatsiya: v1 -> v2 dagi ikki o'zgarishning (MCS tenglashtirish, Welch oynasi) alohida hissasi.

    python csi_ablation.py
"""
import glob
import os

import numpy as np

from csi_analyze import analyze, parse

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data_toza')
SETS = {
    "ishlab chiqish (12-07, 12-09; 9 yozuv)":
        sorted(glob.glob(os.path.join(D, '20261207_14*_nafas_*.csv')))
        + sorted(glob.glob(os.path.join(D, '20261209_*_nafas_*_pcap.csv'))),
    "mustaqil (12-10; 7 yozuv)":
        sorted(glob.glob(os.path.join(D, '20261210_*_nafas_*_tekshiruv.csv'))),
}
VARIANTS = [('v1: 30 s, MCSsiz', 30, False), ('30 s + MCS', 30, True),
            ('60 s, MCSsiz', 60, False), ('v2: 60 s + MCS', 60, True)]


def ref(path):
    return 30.0 / np.median(np.diff(np.loadtxt(path[:-4] + '_cues.txt')))


for name, files in SETS.items():
    files = [f for f in files if os.path.exists(f[:-4] + '_cues.txt')]
    files = [f for f in files if '_metronom.csv' not in f]
    r = np.array([ref(f) for f in files])
    print(f'\n== {name} ==')
    print(f"{'variant':18s} " + ' '.join(f'{x:5.1f}' for x in r) + '   MAE   RMSE  +-1')
    for label, win, eq in VARIANTS:
        e = np.array([analyze(f, skip=4, win=win, mcs_eq=eq)['br'] for f in files])
        d = e - r
        print(f'{label:18s} ' + ' '.join(f'{x:5.1f}' for x in e)
              + f'  {np.abs(d).mean():5.2f} {np.sqrt((d ** 2).mean()):5.2f}  {np.sum(np.abs(d) <= 1)}/{len(d)}')
    for m in ('const 10', 'const 13'):
        c = float(m.split()[1])
        print(f"{'(doimiy ' + m.split()[1] + '/daq)':18s} " + ' ' * (6 * len(r)) + f' {np.abs(c - r).mean():5.2f}')

print('\n== MCS taqsimoti, 12-10 (HT paketlar) ==')
for f in SETS["mustaqil (12-10; 7 yozuv)"] + sorted(glob.glob(os.path.join(D, '20261210_*_bosh_xona_1.csv'))):
    _, _, _, m, s = parse(f, meta_out=True)
    v, n = np.unique(m[s == 1], return_counts=True)
    print(f"{os.path.basename(f)[9:40]:32s} " + ' '.join(f'MCS{a}:{100 * b / n.sum():.0f}%' for a, b in zip(v, n) if b / n.sum() > 0.01))
