"""csi_logger.py yozgan CSI faylini tahlil qilish: amplituda, harakat va nafas tezligi.

Ishlatish:
    python csi_analyze.py data/20261207_153000_nafas_1m.csv
    python csi_analyze.py data/fayl.csv --all-subcarriers --fs 50

Natija: fayl yonida <nom>.png (4 ta grafik) va konsolda qisqa hisobot.
Bosqichlar maqoladagi 2-rasmga mos: amplituda -> tekis vaqt to'riga keltirish ->
Hampel filtri -> 0,1-0,5 Gs polosali filtr -> PCA -> spektr cho'qqisi (BR = 60 * f_peak).
"""
import argparse
import os
import re

import numpy as np
from scipy.interpolate import interp1d
from scipy.ndimage import median_filter
from scipy.signal import butter, sosfiltfilt, welch

DATA_RE = re.compile(r'"\[([^\]]*)\]"\s*$')


def parse(path, all_sc=False, meta_out=False):
    """Faylni o'qib (vaqt_s, rssi, kompleks CSI matritsasi) qaytaradi.
    meta_out=True bo'lsa, qo'shimcha (mcs, sig_mode) massivlari ham qaytariladi."""
    times, rssi, rows, mcs, sig = [], [], [], [], []
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            if 'CSI_DATA' not in line:
                continue
            m = DATA_RE.search(line)
            if not m:
                continue
            head = line[:m.start()].rstrip(',').split(',')
            # head[0] = host vaqti; head[1:] = CSI_DATA, id, mac, rssi, ...
            meta = head[1:]
            try:
                vals = np.array([int(v) for v in m.group(1).split(',')], dtype=float)
                r = int(meta[3])
                # ESP32/S3 formatida 24 ta maydon, local_timestamp 18-o'rinda (mikrosoniya);
                # C5/C6 formatida 14 ta maydon, local_timestamp 9-o'rinda.
                ts_idx = 18 if len(meta) >= 24 else 9
                t = int(meta[ts_idx]) / 1e6
                # ESP32/S3: sig_mode 5-, mcs 6-o'rinda (C5/C6 formatida yo'q -> -1)
                sm, mc = (int(meta[5]), int(meta[6])) if len(meta) >= 24 else (-1, -1)
            except (ValueError, IndexError):
                continue
            if len(vals) % 2:
                vals = vals[:-1]
            csi = vals[1::2] + 1j * vals[0::2]  # [imag, real] juftliklari
            if not all_sc:
                csi = csi[:64]  # LLTF qismi (har doim mavjud)
            times.append(t)
            rssi.append(r)
            rows.append(csi)
            mcs.append(mc)
            sig.append(sm)
    if not rows:
        raise SystemExit("Faylda CSI_DATA satrlari topilmadi.")
    n = min(len(r) for r in rows)
    H = np.array([r[:n] for r in rows])
    t = np.array(times)
    # qurilma soati qayta boshlangan bo'lsa yoki tartib buzilgan bo'lsa, saralaymiz
    order = np.argsort(t, kind='stable')
    t, H, rssi = t[order], H[order], np.array(rssi)[order]
    mcs, sig = np.array(mcs)[order], np.array(sig)[order]
    keep = np.concatenate([[True], np.diff(t) > 0])
    out = (t[keep] - t[keep][0], np.asarray(rssi)[keep], H[keep])
    return out + (mcs[keep], sig[keep]) if meta_out else out


def hampel(x, win, t=3.0):
    """Ustunlar bo'yicha Hampel filtri: |x - med| > t * 1.4826 * MAD bo'lsa, mediana bilan almashtiradi."""
    med = median_filter(x, size=(win, 1), mode='nearest')
    mad = median_filter(np.abs(x - med), size=(win, 1), mode='nearest')
    out = x.copy()
    bad = np.abs(x - med) > t * 1.4826 * mad + 1e-9
    out[bad] = med[bad]
    return out, int(bad.sum())


def analyze(path, fs=50.0, all_sc=False, f_lo=0.1, f_hi=0.5, skip=0.0, method='sc', win=60.0, mcs_eq=True):
    t, rssi, H, mcs, sig = parse(path, all_sc, meta_out=True)
    if mcs_eq and (sig == 1).any():
        # faqat HT (802.11n) paketlar: bir xil turdagi o'lchovlar
        ht = sig == 1
        t, rssi, H, mcs = t[ht] - t[ht][0], rssi[ht], H[ht], mcs[ht]
    if skip > 0:  # boshidagi o'tish jarayonini (kuchaytirgich qotishi, joylashish) tashlab yuborish
        keep = t >= t[0] + skip
        t, rssi, H, mcs = t[keep] - t[keep][0], rssi[keep], H[keep], mcs[keep]
    amp = np.abs(H)
    active = np.median(amp, axis=0) > 0.05 * np.median(amp)  # nol (bo'sh) ost-tashuvchilarni olib tashlash
    amp = amp[:, active]
    n_mcs = len(np.unique(mcs))
    if mcs_eq and n_mcs > 1:
        # MCS bo'yicha tenglashtirish (usul v2, 2026-12-09): AP uzatish tezligini (MCS) almashtirib tursa,
        # har tezlikda uzatish quvvati boshqacha bo'ladi va amplituda sakraydi -> soxta past chastotali
        # "nafas" (monoblok hotspoti: MCS 3-7 aralash). Har MCS o'z mediana amplitudasiga bo'linadi.
        for q in np.unique(mcs):
            s = mcs == q
            amp[s] = amp[s] / (np.median(amp[s], axis=0) + 1e-9)
    dur = t[-1]
    raw_rate = len(t) / max(dur, 1e-9)

    # tekis vaqt to'ri (paketlar notekis keladi)
    tu = np.arange(0, dur, 1 / fs)
    A = interp1d(t, amp, axis=0, kind='linear', bounds_error=False,
                 fill_value=(amp[0], amp[-1]))(tu)
    A, n_out = hampel(A, max(3, int(0.5 * fs) | 1))

    # harakat ko'rsatkichi: 1 soniyalik oynadagi standart og'ishlarning o'rtachasi
    w = int(fs)
    motion = np.array([A[max(0, i - w):i + 1].std(axis=0).mean() for i in range(len(A))])

    # nafas: polosali filtr
    sos = butter(4, [f_lo, f_hi], btype='band', fs=fs, output='sos')
    B = sosfiltfilt(sos, A - A.mean(axis=0), axis=0)
    # Welch oynasi (usul v2: 60 s). Tarix: v1 (2026-12-07) 30 s edi; 12-09 mustaqil tekshiruvda v1 MAE 3,12/daq.
    # Ishlab chiqish to'plamida (9 yozuv) 60 s + MCS tenglashtirish MAE 0,86, 8/9 +-1 ichida — lekin bu
    # sozlangan natija; v2 ni yangi mustaqil yozuvlarda tekshirish kerak.
    nper = min(len(B), int(fs * win))
    nfft = max(nper, int(fs * 240))  # nolga to'ldirish: spektr to'ri ~0,25 marta/daqiqa

    def spectrum(x):
        f, P = welch(x, fs=fs, nperseg=nper, nfft=nfft, axis=0)
        band = (f >= f_lo) & (f <= f_hi)
        return f, P, band

    if method == 'pca':
        U, S, Vt = np.linalg.svd(B - B.mean(axis=0), full_matrices=False)
        comps = U[:, :3] * S[:3]
        best, best_pow, spec = 0, -1, None
        for k in range(comps.shape[1]):
            f, P, band = spectrum(comps[:, k])
            if P[band].max() > best_pow:
                best, best_pow, spec = k, P[band].max(), (f, P)
        f, P = spec
        band = (f >= f_lo) & (f <= f_hi)
        breath, label = comps[:, best], f'PCA {best + 1}-komponenta'
    else:
        # 'sc': oldindan belgilangan qoida — polosada spektri eng "cho'qqili" (cho'qqi/o'rtacha eng katta)
        # bitta ost-tashuvchi tanlanadi. 2026-12-07 metronom tajribasida (haqiqiy 7,5/daq) PCA 9,2 berdi,
        # bu usul 7,5 berdi. Har ost-tashuvchi o'z joyiga qarab nafasni turli kuchda sezadi (Fresnel).
        f, Ps, band = spectrum(B)
        ratios = Ps[band].max(axis=0) / (Ps[band].mean(axis=0) + 1e-12)
        best = int(np.argmax(ratios))
        P = Ps[:, best]
        breath, label = B[:, best], f'ost-tashuvchi #{best}'
        # mustahkamlik: eng cho'qqili 5 ta ost-tashuvchi cho'qqilarining medianasi
        top = np.argsort(ratios)[-5:]
        top5_br = 60 * np.median(f[band][np.argmax(Ps[band][:, top], axis=0)])
    f_peak = f[band][np.argmax(P[band])]
    # spektr cho'qqisining "aniqligi": cho'qqi quvvati / polosadagi o'rtacha quvvat
    peak_ratio = P[band].max() / (P[band].mean() + 1e-12)

    return dict(t=tu, A=A, motion=motion, breath=breath, f=f, P=P, band=band,
                f_peak=f_peak, br=60 * f_peak, peak_ratio=peak_ratio, n_pkts=len(t),
                dur=dur, raw_rate=raw_rate, rssi=rssi.mean(), n_sc=amp.shape[1],
                n_out=n_out, label=label, method=method, n_mcs=n_mcs,
                top5_br=top5_br if method != 'pca' else None)


def plot(res, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(4, 1, figsize=(10, 11))
    ax[0].imshow(res['A'].T, aspect='auto', origin='lower', cmap='viridis',
                 extent=[0, res['t'][-1], 0, res['n_sc']])
    ax[0].set_title('CSI amplitudasi (ost-tashuvchilar x vaqt)')
    ax[0].set_ylabel('Ost-tashuvchi')
    ax[1].plot(res['t'], res['motion'], lw=0.8)
    ax[1].set_title('Harakat ko\'rsatkichi (1 s oynadagi o\'rtacha std)')
    ax[2].plot(res['t'], res['breath'], lw=0.8, color='tab:green')
    ax[2].set_title(f"Nafas signali (0,1-0,5 Gs, {res['label']})")
    ax[3].plot(res['f'][res['band']] * 60, res['P'][res['band']], color='tab:red')
    ax[3].axvline(res['br'], ls='--', color='k')
    ax[3].set_title(f"Spektr: nafas tezligi ~ {res['br']:.1f} marta/daqiqa")
    ax[3].set_xlabel('Marta/daqiqa')
    for a in ax[:3]:
        a.set_xlabel('Vaqt, s')
    fig.tight_layout()
    out = os.path.splitext(path)[0] + '.png'
    fig.savefig(out, dpi=120)
    return out


def main():
    ap = argparse.ArgumentParser(description='CSI faylini tahlil qilish')
    ap.add_argument('file')
    ap.add_argument('--fs', type=float, default=50.0, help='Tekis vaqt to\'ri chastotasi, Gs')
    ap.add_argument('--all-subcarriers', action='store_true', help='LLTF dan tashqari HT-LTF ham olinsin')
    ap.add_argument('--skip', type=float, default=0.0, help='Boshidan tashlab yuboriladigan soniyalar')
    ap.add_argument('--method', choices=['sc', 'pca'], default='sc',
                    help="sc: eng cho'qqili ost-tashuvchi (standart); pca: eski PCA usuli")
    ap.add_argument('--win', type=float, default=60.0, help='Welch oynasi, s (v1 usulda 30)')
    ap.add_argument('--no-mcs-eq', action='store_true', help="MCS tenglashtirishsiz (v1 usul)")
    args = ap.parse_args()
    r = analyze(args.file, args.fs, args.all_subcarriers, skip=args.skip, method=args.method,
                win=args.win, mcs_eq=not args.no_mcs_eq)
    png = plot(r, args.file)
    print(f"Paketlar: {r['n_pkts']}, davomiyligi: {r['dur']:.1f} s, o'rtacha tezlik: {r['raw_rate']:.0f} Gs")
    print(f"O'rtacha RSSI: {r['rssi']:.0f} dBm, faol ost-tashuvchilar: {r['n_sc']}, Hampel almashtirgan: {r['n_out']}")
    print(f"Harakat ko'rsatkichi (o'rtacha): {r['motion'].mean():.3f}")
    print(f"Nafas tezligi: {r['br']:.1f} marta/daqiqa (cho'qqi aniqligi {r['peak_ratio']:.1f}; 3 dan kichik bo'lsa ishonchsiz)")
    if r['top5_br'] is not None:
        print(f"  ({r['label']}; eng cho'qqili 5 ost-tashuvchi medianasi: {r['top5_br']:.1f} marta/daqiqa)")
    print(f"Grafik: {png}")


if __name__ == '__main__':
    main()
