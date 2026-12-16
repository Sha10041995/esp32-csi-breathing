"""Tadqiqot tahlili: nafas tiklarga bog'langanmi? Har ost-tashuvchida haqiqiy chastotadagi faza barqarorligi (PLV),
nazorat - polosadagi boshqa chastotalar. v2 tayyorlagan amplituda (MCS tenglashtirilgan) ishlatiladi.

    python csi_faza.py data_toza/*_nafas_*.csv
"""
import glob
import sys

import numpy as np
from scipy.signal import butter, sosfiltfilt

from csi_analyze import analyze

sys.stdout.reconfigure(encoding='utf-8')

FS = 50.0


def plv(x, t, f, win):
    """20 s li oynalarda f chastotadagi kompleks koeffitsiyent fazasining barqarorligi, har ost-tashuvchi uchun."""
    L = int(win * FS)
    w = np.hanning(L)[:, None]
    Z = []
    for i in range(0, len(x) - L + 1, L // 2):
        s = x[i:i + L]
        Z.append((w * (s - s.mean(0)) * np.exp(-2j * np.pi * f * t[i:i + L])[:, None]).sum(0))
    Z = np.array(Z)
    return np.abs((Z / (np.abs(Z) + 1e-12)).mean(0)), np.median(np.abs(Z) ** 2, axis=0)


print(f"{'haqiqiy':>7s} {'PLV mediana':>12s} {'nazorat med.':>12s} {'nazorat 95%':>12s} {'quvvat orni':>12s}  xulosa")
for path in sorted(p for a in sys.argv[1:] for p in glob.glob(a)):
    cues = np.loadtxt(path[:-4] + '_cues.txt', ndmin=1)
    f0 = 0.5 / np.median(np.diff(cues))
    r = analyze(path, skip=4)
    A, t = r['A'], r['t']
    sos = butter(2, 0.05, btype='high', fs=FS, output='sos')
    x = sosfiltfilt(sos, A - A.mean(0), axis=0)
    p0, q0 = plv(x, t, f0, 20)
    ctrl = [f for f in np.arange(0.1, 0.5, 0.01) if abs(f - f0) > 0.04]
    c = [plv(x, t, f, 20) for f in ctrl]
    cm = np.array([np.median(a) for a, _ in c])
    qm = np.array([np.median(b) for _, b in c])
    s0 = np.median(p0)
    # f0 dan sekinroq chastotalardagi quvvatga nisbatan
    rank = 100 * np.mean(qm > np.median(q0))
    print(f"{60 * f0:7.1f} {s0:12.2f} {np.median(cm):12.2f} {np.percentile(cm, 95):12.2f} {'yuqori %.0f%%' % rank:>12s}  "
          + ("tiklarga bog'langan" if s0 > np.percentile(cm, 95) else "aniq bog'lanish yo'q"))
