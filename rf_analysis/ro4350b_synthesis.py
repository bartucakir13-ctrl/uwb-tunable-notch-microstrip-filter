# -*- coding: utf-8 -*-
"""
Rogers RO4350B (er=3.66, h=0.508 mm, t_cu=0.035 mm) için
UWB MMR Filtre Analitik Sentez Hesaplayıcısı (f0 = 6.85 GHz)
Hammerstad-Jensen mikroşerit denklemleri (bakır kalınlığı düzeltmeli).
"""
import math

c0 = 299.792458  # mm * GHz
f0 = 6.85        # GHz (FCC UWB merkez frekansı)
er = 3.66        # RO4350B bağıl dielektrik sabiti
h = 0.508        # mm (20 mil)
t = 0.035        # mm (1 oz bakır)
lam0 = c0 / f0

def microstrip_z0_eeff(W, h=h, er=er, t=t):
    """Hammerstad-Jensen + bakır kalınlığı düzeltmesi (W_eff)."""
    # Etkin genişlik düzeltmesi (t > 0)
    u = W / h
    du = (t / (math.pi * h)) * math.log(1.0 + (4.0 * math.e) / ((t / h) * (1.0 / math.tanh(math.sqrt(6.517 * u)))**2))
    u_eff = u + du * 0.5 * (1.0 + 1.0 / math.cosh(math.sqrt(er - 1.0)))
    # Etkin dielektrik sabiti
    a = 1.0 + (1.0 / 49.0) * math.log((u_eff**4 + (u_eff / 52.0)**2) / (u_eff**4 + 0.432)) \
        + (1.0 / 18.7) * math.log(1.0 + (u_eff / 18.1)**3)
    b = 0.564 * ((er - 0.9) / (er + 3.0))**0.053
    eeff = (er + 1.0) / 2.0 + ((er - 1.0) / 2.0) * (1.0 + 10.0 / u_eff)**(-a * b)
    # Karakteristik empedans
    f_u = 6.0 + (2.0 * math.pi - 6.0) * math.exp(-((30.666 / u_eff)**0.7528))
    Z0 = (60.0 / math.sqrt(eeff)) * math.log(f_u / u_eff + math.sqrt(1.0 + (2.0 / u_eff)**2))
    return Z0, eeff

def find_width_for_Z(Z_target):
    lo, hi = 0.05, 10.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        Z, _ = microstrip_z0_eeff(mid)
        if Z > Z_target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)

W_feed = find_width_for_Z(50.0)
Z_feed, eeff_feed = microstrip_z0_eeff(W_feed)

W1 = 0.15  # mm (ince yüksek empedanslı yan kol)
Z1, eeff1 = microstrip_z0_eeff(W1)
lamg1 = lam0 / math.sqrt(eeff1)

W2 = 1.60  # mm (geniş düşük empedanslı merkez blok)
Z2, eeff2 = microstrip_z0_eeff(W2)
lamg2 = lam0 / math.sqrt(eeff2)

RZ = Z1 / Z2
theta1_deg = math.degrees(math.atan(math.sqrt(RZ)))
fm1 = f0 * (theta1_deg / 90.0)
fm2 = f0
fm3 = f0 * ((180.0 - theta1_deg) / 90.0)

print(f"f0 = {f0:.2f} GHz | lam0 = {lam0:.2f} mm")
print(f"50 Ohm Besleme: W_feed = {W_feed:.3f} mm | Z0 = {Z_feed:.2f} Ohm | eeff = {eeff_feed:.3f}")
print(f"Yan Kol (W1):   W1 = {W1:.2f} mm | Z1 = {Z1:.2f} Ohm | eeff1 = {eeff1:.3f} | lamg1/4 = {lamg1/4:.2f} mm (x0.90 = {0.90*lamg1/4:.2f} mm)")
print(f"Merkez (W2):    W2 = {W2:.2f} mm | Z2 = {Z2:.2f} Ohm | eeff2 = {eeff2:.3f} | lamg2/2 = {lamg2/2:.2f} mm (x0.90 = {0.90*lamg2/2:.2f} mm)")
print(f"Empedans Orani: R_Z = Z1/Z2 = {RZ:.2f}")
print(f"Teorik Ilk 3 MMR Modu: f_m1 = {fm1:.2f} GHz | f_m2 = {fm2:.2f} GHz | f_m3 = {fm3:.2f} GHz")
