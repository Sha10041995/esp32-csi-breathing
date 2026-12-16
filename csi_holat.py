"""Qabul qilingan sath holatlarini topish (2026-12-10): CSI amplitudasi ikki holat orasida sakraydi.

Har 1 s da amplituda profilining medianasi olinadi (log), k=2 klaster. Holatlar farqi > 15 % bo'lsa, ikki holat bor deb
hisoblanadi. Tuzatish: har paket o'z holatining mediana profiliga bo'linadi; spektr oynasi 30 s, qolgani v1 bilan bir xil.
Diqqat: usul shu yozuvlar ko'rilgandan KEYIN tuzilgan, demak bu yerdagi MAE mustaqil natija EMAS.
"""
import os
import sys

import numpy as np
from scipy.interpolate import interp1d
from scipy.signal import butter, sosfiltfilt, welch

from csi_analyze import hampel, parse

sys.stdout.reconfigure(encoding='utf-8')
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data_toza')
FS = 50.0
FILES = {'20261207_142649_nafas_15_yolgiz': 7.5, '20261207_143739_nafas_15_metronom2s': 15, '20261207_145523_nafas_10_metronom3s': 10,
         '20261209_101027_nafas_12_pcap': 12, '20261209_101339_nafas_8_pcap': 8, '20261209_101611_nafas_18_pcap': 18,
         '20261209_101842_nafas_10_pcap': 10, '20261209_102110_nafas_15_pcap': 15, '20261209_102402_nafas_6_pcap': 6,
         '20261210_101241_nafas_16_tekshiruv': 16, '20261210_101640_nafas_7_tekshiruv': 7, '20261210_101928_nafas_9_tekshiruv': 9,
         '20261210_102206_nafas_13_tekshiruv': 13, '20261210_102455_nafas_11_tekshiruv': 11, '20261210_102737_nafas_14_tekshiruv': 14,
         '20261210_103020_nafas_20_tekshiruv': 20, '20261209_092047_bosh_xona_pcap': np.nan, '20261210_100611_bosh_xona_1': np.nan}
SOS = butter(4, [0.1, 0.5], btype='band', fs=FS, output='sos')


def holat(t, a, w=1.0, chegara=0.15):
    """Har paket uchun 0/1 holat va holatlar orasidagi mediana farq."""
    b = (t // w).astype(int); u = np.unique(b)
    L = np.log(np.array([np.median(a[b == k], 0) for k in u]) + 1e-3)
    m = np.median(L, 1); lab = (m > (m.min() + m.max()) / 2).astype(int)
    for _ in range(50):
        if len(np.unique(lab)) < 2:
            return np.zeros(len(t), int), 0.0
        C = np.array([np.median(L[lab == j], 0) for j in (0, 1)])
        new = np.abs(L[:, None] - C[None]).mean(2).argmin(1)
        if (new == lab).all():
            break
        lab = new
    f = float(np.median(np.abs(np.exp(C[0] - C[1]) - 1)))
    if f < chegara or min((lab == 0).sum(), (lab == 1).sum()) < 2:
        return np.zeros(len(t), int), f
    if (lab == 0).sum() > (lab == 1).sum():        # 0 = kamroq uchraydigan holat
        lab = 1 - lab
    return (1 - lab)[np.searchsorted(u, b)], f      # 1 = kam uchraydigan


def tezlik(t, a, win=30.0):
    tu = np.arange(0, t[-1], 1 / FS)
    A, _ = hampel(interp1d(t, a, axis=0, bounds_error=False, fill_value=(a[0], a[-1]))(tu), 25)
    b = sosfiltfilt(SOS, A - A.mean(0), axis=0); n = min(len(b), int(FS * win))
    f, P = welch(b, fs=FS, nperseg=n, nfft=int(FS * 240), axis=0)
    m = (f >= 0.1) & (f <= 0.5)
    return 60 * f[m][np.argmax(P[m][:, np.argmax(P[m].max(0) / (P[m].mean(0) + 1e-12))])]


def yukla(nm):
    t, rssi, H, mcs, sig = parse(os.path.join(D, nm + '.csv'), meta_out=True)
    s = sig == 1; t, H, mcs, rssi = t[s], H[s], mcs[s], rssi[s]
    s = t >= t[0] + 4; t, H, mcs, rssi = t[s] - t[s][0], H[s], mcs[s], rssi[s]
    a = np.abs(H); a = a[:, np.median(a, 0) > 0.05 * np.median(a)]
    return t, a / np.median(a, 0), mcs, rssi


def med_norm(a, g):
    e = a.copy()
    for q in np.unique(g):
        e[g == q] /= np.median(a[g == q], 0) + 1e-9
    return e


if __name__ == '__main__':
    print(f"{'yozuv':38s}{'haq.':>5s}{'holat2,%':>9s}{'otish':>6s}{'ampl':>7s}{'dRSSI':>7s}{'MCS asos/h2':>12s}{'tuzatishsiz':>12s}{'MCS':>6s}{'holat':>6s}")
    R = []
    for nm, y in FILES.items():
        t, a, mcs, rssi = yukla(nm); h, f = holat(t, a); two = h.any()
        e1, e2, e3 = tezlik(t, a), tezlik(t, med_norm(a, mcs)), tezlik(t, med_norm(a, h))
        am = np.median(np.median(a[h == 1], 0) / np.median(a[h == 0], 0)) if two else np.nan
        dr = rssi[h == 1].mean() - rssi[h == 0].mean() if two else np.nan
        mm = f"{mcs[h == 0].mean():.1f}/{mcs[h == 1].mean():.1f}" if two else f"{mcs.mean():.1f}/-"
        n = int((np.diff(h) != 0).sum())
        R.append((nm, y, 100 * h.mean(), n, am, dr, e1, e2, e3))
        print(f"{nm:38s}{y:5.1f}{100 * h.mean():9.0f}{n:6d}{am:7.2f}{dr:7.1f}{mm:>12s}{e1:12.1f}{e2:6.1f}{e3:6.1f}")
    for lab, p in (('A 12-07', ('20261207',)), ('B 12-09', ('20261209',)), ('B 12-10', ('20261210',)), ('hammasi', ('2026',))):
        r = np.array([x[1:] for x in R if x[0].startswith(p) and np.isfinite(x[1])])
        g = lambda k: f"{np.abs(r[:, k] - r[:, 0]).mean():.2f} ({(np.abs(r[:, k] - r[:, 0]) <= 1).sum()}/{len(r)})"
        print(f"{lab}: MAE tuzatishsiz {g(5)}, MCS {g(6)}, holat {g(7)}")
    q = np.array([x[4:6] for x in R if np.isfinite(x[4])])
    print("holatli yozuvlar:", len(q), " 20lg(ampl) va dRSSI:", [(round(20 * np.log10(a), 1), round(b, 1)) for a, b in q])
