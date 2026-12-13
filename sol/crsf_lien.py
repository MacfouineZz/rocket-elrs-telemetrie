"""Affiche en une ligne la qualité du lien (trame CRSF 0x14 « link statistics »).
À lancer sur le Pi : python3 crsf_lien.py (Ctrl-C pour arrêter)."""
import serial, time

def crc8(d):
    c = 0
    for b in d:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ 0xD5) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c

def rc_frame(ch):
    bits = sum(v << (11 * i) for i, v in enumerate(ch))
    p = bytes([0x16]) + bits.to_bytes(22, 'little')
    return bytes([0xEE, len(p) + 1]) + p + bytes([crc8(p)])

s8 = lambda b: b - 256 if b > 127 else b
s = serial.Serial('/dev/serial0', 400000, timeout=0)
buf, nxt = b'', 0
while True:
    if time.time() >= nxt:
        s.write(rc_frame([992] * 16))
        nxt = time.time() + 0.02
    buf += s.read(256)
    while len(buf) >= 4:
        n = buf[1]
        if buf[0] not in (0xC8, 0xEA, 0xEE) or not 2 <= n <= 62:
            buf = buf[1:]
            continue
        if len(buf) < n + 2:
            break
        f, buf = buf[:n + 2], buf[n + 2:]
        if f[0] != 0xEE and crc8(f[2:-1]) == f[-1] and f[2] == 0x14:
            d = f[3:-1]
            rssi = s8(d[0])  # dBm (ELRS l'envoie en non signé : 234 = -22 dBm)
            dist = 10 ** ((20 - rssi - 40.05) / 20)  # 100 mW, 2,4 GHz, vue directe : approximatif
            print(f"\rRSSI {rssi} dBm  LQ montant {d[2]}%  SNR {s8(d[3])} dB  LQ descendant {d[8]}%  dist≈{dist:.1f} m  ", end="", flush=True)
    time.sleep(0.001)
