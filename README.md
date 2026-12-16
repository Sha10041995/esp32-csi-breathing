# Contactless respiration rate estimation with ESP32-S3 and a commodity Wi-Fi access point

Code and recordings for the article (in Uzbek, submitted to *Al-Farg'oniy avlodlari*, 2026)

> Sh. N. Abdukarimov, Z. Alimova, M. Makhmudov, Sh. Kurbonov, O. Kimizbayeva, "ESP32-S3 va oddiy Wi-Fi kirish nuqtasi asosida nafas tezligini kontaktsiz o'lchash: signal
> sathining sakrashi artefakti va uni kamaytirish" (Contactless respiration rate estimation with ESP32-S3 and a commodity
> Wi-Fi access point: the signal-level switching artefact and its mitigation).

**O'zbekcha qisqacha:** maqoladagi 16 ta nafas va 5 ta nazorat yozuvi, yozuv olish va tahlil dasturlari. Yozuvlar
`data/recordings_*.zip` ichida, ularni `data/` papkasiga oching. Skriptlardagi "haqiqiy" so'zi metronom bilan
belgilangan tezlikni bildiradi: nafas mustaqil datchik bilan o'lchanmagan.

## Quick start

Python 3 with NumPy, SciPy and Matplotlib (the article used Python 3.14, NumPy 2.5.4, SciPy 1.18.1, Matplotlib 3.11.2).

1. Extract the three `data/recordings_*.zip` archives into `data/`.
2. Remove the corrupted lines (4 lines in the 21 recordings): `python csi_tozala.py data_toza data/*.csv`. The other scripts read
   `data_toza/`; the raw files stay unchanged.
3. Run the scripts from this folder:

| Command | What it reproduces |
| --- | --- |
| `python csi_validate.py <files>` | Frozen method v2 (`--v1` for v1) on the given recordings. For Table 2 pass the seven `data_toza/20261210_*_nafas_*_tekshiruv.csv` files |
| `python csi_holat_ablatsiya.py` | Table 3 |
| `python csi_ablation.py` | Window / MCS ablation and the constant-rate comparison |
| `python csi_holat.py` | Signal-level states, their size in CSI and RSSI |
| `python csi_mcs_ulush.py` | Amplitude change between consecutive packets with and without an MCS change |
| `python csi_faza.py data_toza/*_nafas_*.csv` | Phase stability at the paced rate against control frequencies |
| `python fig_sath_sakrash_taqriz.py`, `python fig_tekshiruv_yakuniy.py` | Figures 1 and 2 |

The numbers in the final article are in `results/20261216_toza_*.txt`. The earlier files in `results/` come from the runs made
before the corrupted lines were removed; one such line had distorted the recording at 6 breaths/min (its time axis reached 2025 s),
so the development-set numbers there differ slightly. The frozen method and the test-set results did not change. Comments and messages in the code are in Uzbek.

## Recordings

One participant (the first author), one room, metronome-paced breathing: inhale on one sound, exhale on the next, so the paced rate
is 30/T breaths/min for a sound every T seconds. **Breathing was not measured with an independent sensor.**

| Set | Date | Access point | Paced rates, breaths/min |
| --- | --- | --- | --- |
| Development | 2026-12-07 | A: smartphone hotspot (Samsung Galaxy A53 5G, Android 16), channel 6 | 7.5, 15, 10 |
| Development | 2026-12-09 | B: Windows 10 mobile hotspot (Intel Dual Band Wireless-AC 7265), channel 11 | 12, 8, 18, 10, 15, 6 |
| Test (method frozen before recording) | 2026-12-10 | B, channel 1 | 16, 7, 9, 13, 11, 14, 20 |
| Control | 2026-12-09 and 12-10 | B | 3 × empty room, 2 × sitting still |

Notes:

- `20261207_142649_nafas_15_yolgiz`: the file name says 15, but the paced rate was 7.5 (a sound every 4 s).
- `20261210_100723_bosh_xona_2`: the participant entered the room during the last seconds, so it is not used in the article's
  numbers.
- 2.4 GHz, 20 MHz, 802.11n; ESP32 to access point distance 1.5–2 m (A) and 2 m (B).

File format: `<name>.csv` has one line per packet: host time in seconds, then the `CSI_DATA` line of esp-csi (id, address, RSSI,
rate, sig_mode, MCS, bandwidth, ..., channel, secondary channel, device timestamp in µs, ..., CSI as imaginary/real pairs).
The access point address was replaced by `AP`; nothing else was changed. `<name>_cues.txt` holds the metronome times in seconds.

## Firmware

`firmware/app_main.c` is the modified `csi_recv_router` example of [esp-csi](https://github.com/espressif/esp-csi)
(commit 8633d67), built with ESP-IDF 5.5.6 for ESP32-S3. Changes: manual CSI scaling off, receiver gain locked after the first
packets, Wi-Fi power saving off (added on 2026-12-09, so it was not active in configuration A). Set your own network name and
password with `idf.py menuconfig`.

In configuration B, `udp_sender.py` shows how the access point computer can send a steady stream of 1-byte UDP packets to the
ESP32. `csi_session.py` records the data and plays the metronome sounds (needs `pyserial`).

## Integrity

SHA-256 of the analysis code, noted before the test recordings were made:

```
csi_analyze.py   9338D9C841165DB5D2D2691A8C2468928F6A794725F899E14C7119AF0136D168
csi_validate.py  37F4C74D1E0849DF7E7B9C76AD7BF39928E137452A470CBFCC89CA47D0E36EB0
```

## Licence

Code: MIT (see `LICENSE`). `firmware/app_main.c`: Apache-2.0, © Espressif Systems, modified. Recordings and results: CC BY 4.0.
