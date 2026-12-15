"""Sath holati bo'yicha tenglashtirishni csi_analyze.analyze() ning aynan o'zida hisoblash (kod o'zgarmaydi):
MCS belgisi o'rniga holat belgisi beriladi. Natija OAK-2 (3-jadval) va LaPlaz tezisidagi raqamlar uchun.
Usul yozuvlar ko'rilgandan keyin tuzilgan: mustaqil natija EMAS."""
import os
import sys

import numpy as np

import csi_analyze as C
from csi_holat import D, FILES, holat

sys.stdout.reconfigure(encoding='utf-8')
asl = C.parse


def parse_holat(path, all_sc=False, meta_out=False):
    t, rssi, H, mcs, sig = asl(path, all_sc, meta_out=True)
    s = (sig == 1) & (t >= t[sig == 1][0] + 4)
    a = np.abs(H[s]); a = a[:, np.median(a, 0) > 0.05 * np.median(a)]; a = a / np.median(a, 0)
    lab = np.zeros(len(t), int); lab[s] = holat(t[s] - t[s][0], a)[0]
    return t, rssi, H, lab, sig


V = {'30 s, tenglashtirishsiz (v1)': (30, False, asl), '30 s, MCS': (30, True, asl), '30 s, holat': (30, True, parse_holat),
     '60 s, tenglashtirishsiz': (60, False, asl), '60 s, MCS (v2)': (60, True, asl), '60 s, holat': (60, True, parse_holat)}
nm = list(FILES); y = np.array([FILES[k] for k in nm])
dev, ind = np.arange(9), np.arange(9, 16)
print('haqiqiy', y[:16])
for k, (w, eq, pf) in V.items():
    C.parse = pf
    e = np.array([C.analyze(os.path.join(D, n + '.csv'), skip=4, win=w, mcs_eq=eq)['br'] for n in nm])
    x = np.abs(e - y)
    g = lambda i: f"{x[i].mean():.2f} ({(x[i] <= 1).sum()}/{len(i)})"
    print(f"{k:30s} ishlab {g(dev)}  mustaqil {g(ind)}  hammasi {g(np.arange(16))}  bo'sh xona {np.round(e[16:], 1)}")
    print('      ', np.round(e[:16], 1))
