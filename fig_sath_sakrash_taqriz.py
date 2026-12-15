"""OAK-2 (tuzatilgan nusxa) 1-rasm: qabul qilingan sathning sakrashi. -> figs/fig_sath_sakrash.png"""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

import csi_analyze as C
from csi_holat import D, holat, yukla
from csi_holat_ablatsiya import asl, parse_holat

OUT = os.path.join(os.path.dirname(D), 'figs', 'fig_sath_sakrash_taqriz.png')
plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 13, 'axes.titlesize': 14})
t, a, mcs, rssi = yukla('20261210_101640_nafas_7_tekshiruv'); h, _ = holat(t, a)
b = t.astype(int); u = np.unique(b); lo = u[[h[b == k].mean() > .5 for k in u]]
med = lambda f: [f(b == k) for k in u]
vir = lambda x, p: f'{x:g}'.replace('.', ',')
fig, ax = plt.subplots(3, 1, figsize=(8, 8.2), gridspec_kw=dict(height_ratios=[1, .8, 1.35]))
L = np.array(med(lambda s: 20 * np.log10(np.median(a[s])))); R = np.array(med(lambda s: rssi[s].mean()))
ax[0].plot(u, L - np.median(L), 'k-', lw=1.5, label='CSI amplitudasi')
ax[0].plot(u, R - np.median(R), '--', color='tab:red', lw=1.5, label='RSSI')
ax[0].set_ylabel('Nisbiy sath, dB'); ax[0].set_ylim(-9, 4); ax[0].legend(ncol=2, fontsize=11, loc='upper right')
ax[0].set_title('(a) Qabul qilingan signal sathi (B konfiguratsiya, 7 marta/daq)')
ax[1].plot(u, med(lambda s: mcs[s].mean()), 'k-', lw=1.2); ax[1].set_ylabel("O'rtacha MCS"); ax[1].set_ylim(3.7, 7.4)
ax[1].set_title('(b) Uzatish tezligi indeksi (MCS), shu yozuv')
for x in ax[:2]:
    x.axvspan(lo.min(), lo.max() + 1, color='0.87', lw=0); x.set_xlim(0, u[-1]); x.set_xlabel('Vaqt, s')
f = os.path.join(D, '20261209_101611_nafas_18_pcap.csv')
for pf, eq, lab, c, ls in ((asl, False, 'tenglashtirishsiz', 'tab:gray', '-'), (parse_holat, True, 'sath holati bo‘yicha tenglashtirish', 'tab:red', '-')):
    C.parse = pf; r = C.analyze(f, skip=4, win=30, mcs_eq=eq); P = r['P'][r['band']]
    ax[2].plot(r['f'][r['band']] * 60, P / P.max(), ls, color=c, label=f"{lab}: {r['br']:.1f} marta/daq".replace('.', ','))
ax[2].axvline(18, color='k', ls='--', lw=.8, label='metronom: 18 marta/daq')
ax[2].set_xlabel('Marta/daqiqa'); ax[2].set_ylabel('Normallangan quvvat'); ax[2].set_ylim(-.04, 1.75); ax[2].set_yticks([0, .5, 1])
ax[2].legend(fontsize=11, loc='upper right'); ax[2].set_title('(c) Tanlangan ost-tashuvchi spektri, 18 marta/daq (oyna 30 s)')
fig.tight_layout(); fig.savefig(OUT, dpi=150); print(OUT)
