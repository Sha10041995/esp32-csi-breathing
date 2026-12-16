"""LaPlaz-2027 tezisi uchun: MCS almashganda CSI amplitudasining sakrashi (ketma-ket paketlar bo'yicha).

Ketma-ket ikki HT paket (oralig'i <= 50 ms) ning nisbiy amplituda farqi d = (a[i+1] - a[i]) / mediana(a), har
ost-tashuvchida. Nafas shu qisqa oraliqda deyarli o'zgarmaydi, sekin siljish ham yo'qoladi, shuning uchun:
  J0 - |d| medianasi, MCS o'zgarmagan juftliklar (shovqin darajasi);
  J1 - |d| medianasi, MCS o'zgargan juftliklar;
  S  - tizimli sakrash: har bir o'tish (q -> q') uchun d ning ost-tashuvchi bo'yicha medianasi moduli,
       o'tishlar soni bo'yicha vaznlangan, ost-tashuvchilar medianasi. Tasodifiy shovqin bunda nolga intiladi;
  S0 - xuddi shu hisob MCS belgilari aralashtirilganda (nazorat);
  Anafas - 0,1-0,5 Gs banddagi amplitudaning SKO (MCS tuzatilgan signalda), solishtirish uchun.

(Birinchi variantdagi 'faqat MCS' quvvat ulushi bekor qilindi: har MCS profili vaqt bilan siljigani uchun u 1 dan oshib
ketdi va xato talqin berardi.)
"""
import os
import sys

import numpy as np
from scipy.interpolate import interp1d
from scipy.signal import butter, sosfiltfilt

from csi_analyze import hampel, parse

sys.stdout.reconfigure(encoding='utf-8')
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data_toza')
FS = 50.0
FILES = ['20261207_142649_nafas_15_yolgiz', '20261207_143739_nafas_15_metronom2s', '20261207_145523_nafas_10_metronom3s',
         '20261209_101027_nafas_12_pcap', '20261209_101339_nafas_8_pcap', '20261209_101611_nafas_18_pcap',
         '20261209_101842_nafas_10_pcap', '20261209_102110_nafas_15_pcap', '20261209_102402_nafas_6_pcap',
         '20261210_101241_nafas_16_tekshiruv', '20261210_101640_nafas_7_tekshiruv', '20261210_101928_nafas_9_tekshiruv',
         '20261210_102206_nafas_13_tekshiruv', '20261210_102455_nafas_11_tekshiruv', '20261210_102737_nafas_14_tekshiruv',
         '20261210_103020_nafas_20_tekshiruv',
         '20261209_092047_bosh_xona_pcap', '20261210_100611_bosh_xona_1']
SOS = butter(4, [0.1, 0.5], btype='band', fs=FS, output='sos')
rng = np.random.default_rng(1)


def tizimli(d, q0, q1, nmin=30):
    num, w = [], []
    for k in {(a, b) for a, b in zip(q0, q1) if a != b}:
        u = (q0 == k[0]) & (q1 == k[1])
        if u.sum() >= nmin:
            num.append(np.abs(np.median(d[u], 0))); w.append(u.sum())
    return np.median(np.average(num, axis=0, weights=w)) if num else np.nan


print(f"{'yozuv':38s}{'MCS ulushlari, %':>30s}{'alm/s':>7s}{'n1':>6s}{'J0,%':>7s}{'J1,%':>7s}{'S,%':>7s}{'S0,%':>7s}{'Anafas,%':>9s}")
R = []
for nm in FILES:
    t, rssi, H, mcs, sig = parse(os.path.join(D, nm + '.csv'), meta_out=True)
    s = sig == 1; t, H, mcs = t[s], H[s], mcs[s]
    s = t >= t[0] + 4; t, H, mcs = t[s] - t[s][0], H[s], mcs[s]
    a = np.abs(H); a = a[:, np.median(a, 0) > 0.05 * np.median(a)]; a = a / np.median(a, 0)
    near = np.diff(t) <= 0.05
    d, q0, q1 = np.diff(a, axis=0)[near], mcs[:-1][near], mcs[1:][near]
    ch = q0 != q1
    J0, J1 = 100 * np.median(np.abs(d[~ch])), (100 * np.median(np.abs(d[ch])) if ch.sum() >= 30 else np.nan)
    S = 100 * tizimli(d, q0, q1)
    i = rng.permutation(len(d)); S0 = 100 * tizimli(d[i], q0, q1)
    eq = a.copy()
    for q in np.unique(mcs):
        eq[mcs == q] /= np.median(a[mcs == q], 0) + 1e-9
    tu = np.arange(0, t[-1], 1 / FS)
    A, _ = hampel(interp1d(t, eq, axis=0, bounds_error=False, fill_value=(eq[0], eq[-1]))(tu), 25)
    An = 100 * np.median(sosfiltfilt(SOS, A - A.mean(0), axis=0).std(0))
    v, c = np.unique(mcs, return_counts=True)
    us = ' '.join(f'{k}:{100 * x / len(mcs):.0f}' for k, x in zip(v, c) if x / len(mcs) > 0.005)
    R.append((nm, ch.sum(), J0, J1, S, S0, An))
    print(f"{nm:38s}{us:>30s}{(np.diff(mcs) != 0).sum() / t[-1]:7.1f}{ch.sum():6d}{J0:7.1f}{J1:7.1f}{S:7.1f}{S0:7.1f}{An:9.1f}")
for lab, pat in (('A, 12-07', '20261207'), ('B, 12-09', '20261209'), ('B, 12-10', '20261210'), ('B, hammasi', '202612')):
    r = np.array([x[1:] for x in R if x[0].startswith(pat) and not (lab == 'B, hammasi' and x[0].startswith('20261207'))])
    k = np.isfinite(r[:, 2])
    if k.any():
        q = r[k]; print(f"{lab}: n={k.sum()}  J0 {np.median(q[:, 1]):.1f}  J1 {np.median(q[:, 2]):.1f}  J1/J0 {np.median(q[:, 2] / q[:, 1]):.2f}"
                        f"  S {np.nanmedian(q[:, 3]):.1f} ({np.nanmin(q[:, 3]):.1f}-{np.nanmax(q[:, 3]):.1f})  S0 {np.nanmedian(q[:, 4]):.1f}  Anafas {np.median(q[:, 5]):.1f}")
