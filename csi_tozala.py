"""Yozuvdagi buzilgan CSI satrlarini olib tashlash (2026-12-16).

Ketma-ket portdan o'qishda ba'zan satr o'rtasidan uzilib, keyingi satrga ulanib qoladi. csi_session.py faqat satr boshi va oxirini
tekshiradi, shuning uchun bunday satr faylga tushadi. 20261209_102402_nafas_6_pcap da bitta shunday satrning vaqti 1905 s ga, ost-tashuvchilari
soni 30 taga xato o'qilgan va shu yozuvning bahosini buzgan.

Satr buzilgan deb olinadi, agar: CSI qiymatlari soni fayldagi odatdagidan farq qilsa, maydonlar soni odatdagidan farq qilsa yoki qurilma
vaqti bilan kompyuter vaqti farqi mediandan 2 s dan ko'p og'sa. Boshqa hech narsa o'zgartirilmaydi.

    python csi_tozala.py <chiqish papkasi> fayl1.csv fayl2.csv ...   (data/*.csv ham mumkin)
"""
import glob
import os
import re
import shutil
import sys
from collections import Counter

import numpy as np

QIYMAT = re.compile(r'"\[([^\]]*)\]"\s*$')


def tozala(path):
    """(toza satrlar, [(satr raqami, buzilgan satr), ...])"""
    with open(path, encoding='utf-8', errors='replace') as f:
        L = f.read().split('\n')
    info = {}
    for i, l in enumerate(L):
        if 'CSI_DATA' not in l:
            continue
        m = QIYMAT.search(l)
        h = l[:m.start()].rstrip(',').split(',') if m else []
        try:
            info[i] = (len(m[1].split(',')), len(h), int(h[19]) / 1e6 - float(h[0]))
        except (TypeError, ValueError, IndexError):
            info[i] = None
    ok = [v for v in info.values() if v]
    n, k = Counter(v[0] for v in ok).most_common(1)[0][0], Counter(v[1] for v in ok).most_common(1)[0][0]
    med = np.median([v[2] for v in ok if v[:2] == (n, k)])
    bad = [i for i, v in info.items() if v is None or v[:2] != (n, k) or abs(v[2] - med) > 2]
    s = set(bad)
    return [l for i, l in enumerate(L) if i not in s], [(i + 1, L[i]) for i in bad]


def toza_nusxa(path, papka):
    """Toza nusxani papkaga yozadi (cues fayli bilan), uning yo'lini va buzilgan satrlarni qaytaradi."""
    os.makedirs(papka, exist_ok=True)
    L, bad = tozala(path)
    out = os.path.join(papka, os.path.basename(path))
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L))
    c = path[:-4] + '_cues.txt'
    if os.path.exists(c):
        shutil.copy2(c, papka)
    return out, bad


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for p in sorted(f for a in sys.argv[2:] for f in glob.glob(a)):
        _, b = toza_nusxa(p, sys.argv[1])
        print(f"{os.path.basename(p)}: buzilgan satr {len(b)}" + (f" (satr {', '.join(str(i) for i, _ in b)})" if b else ''))
