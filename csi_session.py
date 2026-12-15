"""CSI yozib olish + kompyuter dinamigidan vaqti belgilangan ovozli signallar (tajriba protokoli uchun).

Ishlatish:
    python csi_session.py --port COM5 --label los_kesish --seconds 120 --cue-every 15

Yozuv boshlanishidan oldin 3 ta qisqa signal (tayyorlaning), keyin har --cue-every soniyada bitta uzun
signal chalinadi: shu signalda harakat qilinadi (masalan, chiziqni kesib o'tish).
Natija: data/<sana>_<label>.csv (csi_logger.py bilan bir xil format) va data/<sana>_<label>_cues.txt
(signal vaqtlari, yozuv boshidan soniyada).
"""
import argparse
import os
import threading
import time

try:
    import serial
except ImportError:
    raise SystemExit("pyserial o'rnatilmagan:  pip install pyserial")
try:
    import winsound
except ImportError:
    winsound = None


def beep(freq, ms):
    if winsound:
        winsound.Beep(freq, ms)
    else:
        print('\a', end='', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', required=True)
    ap.add_argument('--baud', type=int, default=921600)
    ap.add_argument('--label', default='session')
    ap.add_argument('--seconds', type=float, default=120)
    ap.add_argument('--cue-every', type=float, default=15)
    ap.add_argument('--tick', action='store_true',
                    help="metronom rejimi: har signalda bitta qisqa 'tik' (nafas tajribasi uchun)")
    ap.add_argument('--outdir', default='data')
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    stamp = time.strftime('%Y%m%d_%H%M%S')
    path = os.path.join(args.outdir, f'{stamp}_{args.label}.csv')
    cue_path = path[:-4] + '_cues.txt'

    # Portni plata QAYTA YUKLANMAYDIGAN qilib ochamiz (DTR/RTS faol emas). 2026-12-09: har ochishda qayta
    # yuklanish ESP32 ni hotspotdan uzar edi; foydalanuvchi xonadan chiqqanda telefon hotspoti uxlab qolib,
    # qayta ulanish bo'lmadi (ikki marta 40 s ichida CSI kelmadi). Endi ESP32 doimiy ulangan bo'lib turadi.
    ser = serial.Serial()
    ser.port, ser.baudrate, ser.timeout = args.port, args.baud, 1
    ser.dtr = False
    ser.rts = False
    ser.open()

    def reset_board():
        ser.rts = True
        ser.dtr = ser.dtr  # Windows USB-serial drayverlari RTS ni faqat DTR ham yozilganda qo'llaydi
        time.sleep(0.15)
        ser.rts = False
        ser.dtr = ser.dtr

    t_probe, csi_now = time.time(), False
    while time.time() - t_probe < 10:
        if ser.readline().startswith(b'CSI_DATA'):
            csi_now = True
            break
    if not csi_now:
        print('CSI kelmayapti, ESP32 qayta yuklanmoqda...')
        reset_board()
    for _ in range(3):  # tayyorlaning
        beep(600, 150)
        time.sleep(0.6)
    # port ochilganda plata qayta yuklanadi va Wi-Fi ga ulanguncha CSI kelmaydi (2026-12-07: 60 s da 18 paket).
    # Shuning uchun CSI oqimi barqaror kelguncha kutamiz (kamida 50 paket), keyingina boshlaymiz.
    # Bundan tashqari kuchaytirgich qotirilishini (log: "fft_force ...") kutamiz: u CSI boshlangandan ~1 s
    # keyin bo'ladi va amplitudada sakrash beradi (2026-12-07 fon yozuvining birinchi 7 s i).
    # plata qayta yuklanmagan bo'lsa (CSI allaqachon kelyapti), kuchaytirgich avvaldan qotirilgan
    t_wait, n_seen, gain_locked, log = time.time(), 0, csi_now, []
    while not (n_seen >= 300 and (gain_locked or n_seen >= 1000)):
        if time.time() - t_wait > 40:
            ser.close()
            print('ESP32 logining oxiri:')
            for l in log[-20:]:
                print('   ', l)
            raise SystemExit("40 s ichida CSI kelmadi: telefon hotspoti yoqilganini va ESP32 ulanganini tekshiring")
        raw = ser.readline()
        if raw.startswith(b'CSI_DATA'):
            if gain_locked or n_seen < 300:
                n_seen += 1
        elif raw.strip():
            log.append(raw.decode('utf-8', errors='replace').strip()[:160])
            if b'fft_force' in raw:
                gain_locked, n_seen = True, 0  # qotirilgandan keyin yana 300 paket (~3 s) kutamiz
    beep(600, 1200)  # uzun signal: yozuv boshlandi
    ser.reset_input_buffer()
    t0 = time.time()
    cues = []

    def cue_thread():
        k = 1
        while True:
            target = k * args.cue_every
            if target >= args.seconds - 0.5:
                break
            time.sleep(max(0.0, t0 + target - time.time()))
            cues.append(time.time() - t0)
            if args.tick:
                beep(600, 120)
                k += 1
                continue
            # 1200 Gs bitta signal shovqinli xonada eshitilmadi (2026-12-07); endi tayyorlov signali bilan
            # bir xil 600 Gs da uch marta + Windows ogohlantirish ovozi
            if winsound:
                winsound.PlaySound('SystemExclamation', winsound.SND_ALIAS | winsound.SND_ASYNC)
            for _ in range(3):
                beep(600, 250)
                time.sleep(0.1)
            k += 1

    th = threading.Thread(target=cue_thread, daemon=True)
    th.start()
    n_ok = n_bad = 0
    max_gap, t_prev = 0.0, 0.0  # paketlar orasidagi eng katta uzilish (AP javob bermay qolganini ko'rsatadi)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(f'# label={args.label} port={args.port} start={stamp} cue_every={args.cue_every}\n')
        while time.time() - t0 < args.seconds:
            raw = ser.readline()
            if not raw:
                continue
            line = raw.decode('utf-8', errors='replace').strip()
            if not line.startswith('CSI_DATA'):
                continue
            if not line.endswith(']"'):
                n_bad += 1
                continue
            now = time.time() - t0
            if n_ok:
                max_gap = max(max_gap, now - t_prev)
            t_prev = now
            f.write(f'{now:.4f},{line}\n')
            n_ok += 1
    ser.close()
    beep(600, 1200)  # uzun signal: yozuv tugadi
    with open(cue_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(f'{c:.3f}' for c in cues) + '\n')
    dur = time.time() - t0
    print(f'Tayyor: {path}')
    print(f'{n_ok} paket, {dur:.0f} s, {n_ok / dur:.0f} Hz, buzilgan: {n_bad}, signallar: {len(cues)}, '
          f'eng katta uzilish: {max_gap:.2f} s')
    if max_gap > 1.0 or n_ok / dur < 60:
        print("OGOHLANTIRISH: CSI oqimida uzilish bor — bu yozuvni qayta olish kerak bo'lishi mumkin")


if __name__ == '__main__':
    main()
