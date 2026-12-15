"""Metronomli nafas yozuvlarini muzlatilgan usul bilan baholash (tekshiruv to'plami).

v1 usul (2026-12-07, --v1): csi_analyze.analyze(method='sc', fs=50, f_lo=0.1, f_hi=0.5 Gs, Welch 30 s).
v2 usul (2026-12-09, standart): + faqat HT paketlar, MCS bo'yicha tenglashtirish, Welch 60 s.
Ikkalasida ham boshidan 4 s tashlanadi. Haqiqiy tezlik = 30 / (tik oralig'i),
chunki sinaluvchi bir tikda nafas oladi, keyingisida chiqaradi.

Ishlatish:
    python csi_validate.py data\\20261209_*_nafas_*_pcap.csv
"""
import argparse
import os

import numpy as np

from csi_analyze import analyze


def true_rate(path):
    cues = np.loadtxt(path[:-4] + '_cues.txt', ndmin=1)
    return 30.0 / np.median(np.diff(cues))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--skip', type=float, default=4.0)
    ap.add_argument('--v1', action='store_true', help="v1 usul (30 s oyna, MCS tenglashtirishsiz)")
    args = ap.parse_args()
    kw = dict(win=30.0, mcs_eq=False) if args.v1 else dict(win=60.0, mcs_eq=True)
    print('Usul:', 'v1 (2026-12-07)' if args.v1 else 'v2 (2026-12-09: MCS tenglashtirish + 60 s oyna)')

    rows = []
    for f in sorted(args.files):
        ref = true_rate(f)
        sc = analyze(f, skip=args.skip, method='sc', **kw)
        pca = analyze(f, skip=args.skip, method='pca', **kw)
        rows.append((os.path.basename(f), ref, sc['br'], sc['top5_br'], sc['peak_ratio'], pca['br']))

    print(f"{'fayl':38s} {'haqiqiy':>7s} {'sc':>6s} {'sc-xato':>7s} {'top5':>6s} {'aniqlik':>7s} {'pca':>6s} {'pca-xato':>8s}")
    for name, ref, br, t5, pr, pc in rows:
        print(f"{name:38s} {ref:7.1f} {br:6.1f} {br - ref:+7.1f} {t5:6.1f} {pr:7.1f} {pc:6.1f} {pc - ref:+8.1f}")
    ref = np.array([r[1] for r in rows])
    for k, label in ((2, 'sc (asosiy)'), (3, 'sc top-5 mediana'), (5, 'pca')):
        est = np.array([r[k] for r in rows])
        err = est - ref
        ok = np.mean(np.abs(err) <= 1.0) * 100
        print(f"{label:18s}: MAE {np.mean(np.abs(err)):.2f}/daq, RMSE {np.sqrt(np.mean(err ** 2)):.2f}, "
              f"maks |xato| {np.max(np.abs(err)):.1f}, |xato|<=1/daq: {ok:.0f}%")


if __name__ == '__main__':
    main()
