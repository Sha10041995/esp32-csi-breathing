"""AP vazifasidagi kompyuterdan ESP32 ga doimiy UDP oqimi (CSI tezligini barqaror ushlash uchun).

Kompyuterda mobil hotspot yoqilgan va ESP32 unga ulangan bo'lishi kerak.

    python udp_sender.py 192.168.137.50              # ~100 paket/s, Ctrl+C bilan to'xtaydi
    python udp_sender.py 192.168.137.50 --rate 100 --seconds 600
"""
import argparse
import socket
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ip')
    ap.add_argument('--port', type=int, default=5555)
    ap.add_argument('--rate', type=float, default=100, help='paket/s')
    ap.add_argument('--seconds', type=float, default=0, help='0 = cheksiz')
    args = ap.parse_args()

    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    t0 = time.perf_counter()
    n = errors = 0
    try:
        while not args.seconds or time.perf_counter() - t0 < args.seconds:
            try:
                s.sendto(b'\0', (args.ip, args.port))
                n += 1
            except OSError as e:  # masalan, ESP32 vaqtincha uzilgan
                errors += 1
                if errors <= 3:
                    print('xato:', e, flush=True)
                time.sleep(0.2)
            # Windows da sleep aniqligi ~15 ms; jadvaldan orqada qolsa, keyingi paketlar ketma-ket yuboriladi
            lag = t0 + (n + errors) / args.rate - time.perf_counter()
            if lag > 0:
                time.sleep(lag)
    except KeyboardInterrupt:
        pass
    dt = time.perf_counter() - t0
    print(f'{n} paket, {dt:.0f} s, {n / max(dt, 1e-9):.0f} paket/s, xatolar: {errors}')


if __name__ == '__main__':
    main()
