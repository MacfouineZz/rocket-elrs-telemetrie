#!/usr/bin/env python3
"""Simulation numérique du buck TPS54202 de KESTREL-FC.
Étage de puissance : synchro, L = 10 µH (NR4018T100M), C_out = 44 µF + 3 µF vus,
f = 500 kHz. Boucle : PI (périodique, anti-windup, saturation de rapport cyclique).
Consigne : Vref 0,596 V × (1 + 100,0499k/13k) = 5,18 V."""
import math

L, C, f = 10e-6, 47e-6, 500e3
T = 1 / f
Vcons = 0.596 * (1 + (100_000 + 49.9) / 13_000)

Kp, Ki, BIAIS = 0.02, 120.0, 0.6


def simule(vin, iload, tmax=10e-3, trace=False):
    vout, il, integ, d = 0.0, 0.0, 0.0, 0.0
    dt = T / 20
    N = int(tmax / T)
    vfin, ipk, dem = [], 0.0, []
    for n in range(N):
        err = Vcons - vout
        integ = max(-0.3, min(0.3, integ + err * T))
        d = max(0.0, min(1.0, BIAIS + Kp * err + Ki * integ))
        ton = d * T
        for k in range(20):
            on = (k + 0.5) * dt < ton
            il += ((vin - vout) if on else -vout) / L * dt
            if not on:
                il = max(0.0, il)
            vout += (il - iload) / C * dt
            if n >= N - 200:
                ipk = max(ipk, il)
                vfin.append(vout)
        if trace and n % 500 == 0:
            dem.append((n * T * 1000, vout, d))
    vmoy = sum(vfin) / len(vfin)
    return vmoy, (max(vfin) - min(vfin)) * 1000, ipk, d, dem


print(f"consigne = {Vcons:.2f} V\n")
print("Vin [V]  charge [A]   Vout [V]   ondulation [mV]   I_L crête [A]   duty")
for vin in (8.4, 7.4, 6.6):
    for iload in (0.15, 0.35, 0.50):
        v, ond, ipk, d, _ = simule(vin, iload)
        print(f"  {vin:4.1f}     {iload:4.2f}       {v:5.3f}         {ond:5.1f}           {ipk:4.2f}        {d:4.2f}")

print("\ndémarrage (Vin 8,4 V, charge 0,35 A) — Vout / duty :")
v, ond, ipk, d, dem = simule(8.4, 0.35, tmax=15e-3, trace=True)
for t_ms, vv, dd in dem:
    print(f"  t = {t_ms:6.1f} ms   Vout = {vv:5.3f} V   duty = {dd:4.2f}")
print(f"régime établi : {v:.3f} V, ondulation {ond:.0f} mV, crête {ipk:.2f} A")
