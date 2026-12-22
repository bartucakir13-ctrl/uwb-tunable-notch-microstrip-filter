# -*- coding: utf-8 -*-
"""
Aşama — Kontrollü DGS=0 vs. Dar/Geniş DGS Analizi ve Grafik Üretimi
===================================================================
ml_project/data/dgs_study/ altındaki tüm gerçek 3B CST .s2p dosyalarını +
run_008.s2p (Seri B kıyas) okuyarak:
  - Seri A (Ref 19, S=0.10, Lc=6.35): W_dgs = 0.00, 0.10, 0.20, 0.40, 0.80 mm
  - Seri B (Run 8,  S=0.10, Lc=5.81): W_dgs = 0.00 vs 0.403 mm
  - Seri C (Ref 19, S=0.15, Lc=6.35): W_dgs = 0.00, 0.40, 0.80 mm
için tüm S11(dB), S21(dB), alt/üst kambur, bant genişliği, grup gecikmesi,
üst durdurma bandı ve güç kaybı+ışıma metriklerini çıkarır; CSV + 3 panelli
yayın kalitesinde grafik (fig12_dgs_zero_vs_narrow_wide.png) üretir.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.stdout.reconfigure(encoding="utf-8")

PROJ = Path(__file__).resolve().parents[1]
DGS_DIR = PROJ / "sample_data" / "dgs_study_s2p"
S2P_DIR = DGS_DIR
RES_DIR = PROJ / "sample_data"
FIG_DIR = PROJ / "figures"

CASES_META = [
    # (series, label, s2p_path, S_mm, Lc_mm, W_dgs_mm)
    ("A (Ref19, S=0.10, Lc=6.35)", "W_dgs=0.00 (DGS YOK)", DGS_DIR / "A1_ref19_W000.s2p", 0.10, 6.35, 0.00),
    ("A (Ref19, S=0.10, Lc=6.35)", "W_dgs=0.10 mm",        DGS_DIR / "A2_ref19_W010.s2p", 0.10, 6.35, 0.10),
    ("A (Ref19, S=0.10, Lc=6.35)", "W_dgs=0.20 (Run 19)",  DGS_DIR / "A3_ref19_W020.s2p", 0.10, 6.35, 0.20),
    ("A (Ref19, S=0.10, Lc=6.35)", "W_dgs=0.40 mm",        DGS_DIR / "A4_ref19_W040.s2p", 0.10, 6.35, 0.40),
    ("A (Ref19, S=0.10, Lc=6.35)", "W_dgs=0.80 mm",        DGS_DIR / "A5_ref19_W080.s2p", 0.10, 6.35, 0.80),

    ("B (Run 8, S=0.10, Lc=5.81)", "W_dgs=0.00 (DGS YOK)", DGS_DIR / "B1_run8_W000.s2p",  0.10, 5.81, 0.00),
    ("B (Run 8, S=0.10, Lc=5.81)", "W_dgs=0.403 (Run 8)",  DGS_DIR / "B2_run8_W0403_ref.s2p", 0.10, 5.81, 0.403),

    ("C (Genis S=0.15, Lc=6.35)",  "W_dgs=0.00 (DGS YOK)", DGS_DIR / "C1_S015_W000.s2p",  0.15, 6.35, 0.00),
    ("C (Genis S=0.15, Lc=6.35)",  "W_dgs=0.40 mm",        DGS_DIR / "C2_S015_W040.s2p",  0.15, 6.35, 0.40),
    ("C (Genis S=0.15, Lc=6.35)",  "W_dgs=0.80 mm",        DGS_DIR / "C3_S015_W080.s2p",  0.15, 6.35, 0.80),
]


def load_s2p(path: Path):
    lines = [ln for ln in path.read_text(encoding="utf-8", errors="replace").splitlines()
             if ln.strip() and not ln.lstrip().startswith(("!", "#"))]
    arr = np.fromstring("\n".join(lines), sep=" ").reshape(-1, 9)
    f = arr[:, 0]
    if f[-1] > 1e6:
        f = f / 1e9
    s11 = arr[:, 1] + 1j * arr[:, 2]
    s21 = arr[:, 3] + 1j * arr[:, 4]
    return f, s11, s21


def db20(z):
    return 20.0 * np.log10(np.maximum(np.abs(z), 1e-12))


def analyze_curve(series, label, path, S_mm, Lc_mm, W_dgs):
    f, s11, s21 = load_s2p(path)
    s11_db = db20(s11)
    s21_db = db20(s21)

    # Notch
    m_n = (f >= 3.2) & (f <= 8.0)
    idx_n = np.where(m_n)[0][np.argmin(s21_db[m_n])]
    f_n = float(f[idx_n])
    s21_n = float(s21_db[idx_n])

    # -3 dB passband (outer edges in 2.0-12.5 GHz)
    m_main = (f >= 2.0) & (f <= 12.5)
    f_m, s21_m = f[m_main], s21_db[m_main]
    ab = np.where(s21_m >= -3.0)[0]
    f_low = float(f_m[ab[0]])
    f_high = float(f_m[ab[-1]])
    bw = f_high - f_low

    # Lower passband hump (3.8-4.7 GHz, only meaningful if notch > 5.0 GHz)
    if f_n > 5.0:
        m_lo = (f >= 3.80) & (f <= 4.70)
        lo_hump = float(s11_db[m_lo].max())
        lo_hump_f = float(f[m_lo][np.argmax(s11_db[m_lo])])
    else:
        # For Run 8 (notch @ 3.92 GHz), check mid-band hump 4.8-7.0 GHz
        m_lo = (f >= 4.80) & (f <= 7.00)
        lo_hump = float(s11_db[m_lo].max())
        lo_hump_f = float(f[m_lo][np.argmax(s11_db[m_lo])])

    # Upper passband hump (7.5-9.0 GHz)
    m_hi = (f >= 7.50) & (f <= 9.00)
    hi_hump = float(s11_db[m_hi].max())
    hi_hump_f = float(f[m_hi][np.argmax(s11_db[m_hi])])

    # Inner passband excluding notch +-0.60 GHz (3.7-10.2 GHz)
    m_in = (f >= 3.70) & (f <= 10.20) & (np.abs(f - f_n) > 0.60)
    mean_s11_in = float(s11_db[m_in].mean())
    max_s11_in = float(s11_db[m_in].max())
    mean_s21_in = float(s21_db[m_in].mean())
    min_s21_in = float(s21_db[m_in].min())

    # Upper stopband (12-15 GHz)
    m_u = (f >= 12.0) & (f <= 15.0)
    s21_12_15_max = float(s21_db[m_u].max())
    s21_13_8 = float(s21_db[np.argmin(np.abs(f - 13.8))])

    # Power loss + radiation (1 - |S11|^2 - |S21|^2)
    loss = (1.0 - np.abs(s11)**2 - np.abs(s21)**2) * 100.0
    loss_in_mean = float(loss[m_in].mean())
    loss_10 = float(loss[np.argmin(np.abs(f - 10.0))])
    loss_7 = float(loss[np.argmin(np.abs(f - 7.0))])

    # Group delay (ns)
    ph = np.unwrap(np.angle(s21))
    gd = -np.gradient(ph, f) / (2.0 * np.pi)
    gd_mean = float(gd[m_in].mean())

    return {
        "series": series, "label": label, "S_mm": S_mm, "Lc_mm": Lc_mm, "W_dgs_mm": W_dgs,
        "f_low_GHz": round(f_low, 3), "f_high_GHz": round(f_high, 3), "BW_GHz": round(bw, 3),
        "f_notch_GHz": round(f_n, 4), "S21_notch_dB": round(s21_n, 2),
        "low_mid_hump_dB": round(lo_hump, 2), "low_mid_f_GHz": round(lo_hump_f, 2),
        "hi_hump_dB": round(hi_hump, 2), "hi_hump_f_GHz": round(hi_hump_f, 2),
        "mean_S11_in_dB": round(mean_s11_in, 2), "max_S11_in_dB": round(max_s11_in, 2),
        "mean_S21_in_dB": round(mean_s21_in, 2), "min_S21_in_dB": round(min_s21_in, 2),
        "s21_12_15_max_dB": round(s21_12_15_max, 2), "s21_13_8_dB": round(s21_13_8, 2),
        "loss_in_mean_pct": round(loss_in_mean, 2), "loss_7GHz_pct": round(loss_7, 2), "loss_10GHz_pct": round(loss_10, 2),
        "gd_mean_ns": round(gd_mean, 3),
    }, (f, s11_db, s21_db)


def main():
    records = []
    curves = {}
    for meta in CASES_META:
        rec, cv = analyze_curve(*meta)
        records.append(rec)
        curves[(meta[0], meta[1])] = cv

    df = pd.DataFrame(records)
    df.to_csv(RES_DIR / "dgs_zero_vs_narrow_wide.csv", index=False)

    pd.set_option("display.max_columns", 30)
    pd.set_option("display.width", 220)
    print("=== FULL DGS=0 vs NARROW/WIDE DGS COMPARISON TABLE ===")
    cols = [
        "series", "label", "f_low_GHz", "f_high_GHz", "BW_GHz",
        "low_mid_hump_dB", "hi_hump_dB", "mean_S11_in_dB", "mean_S21_in_dB",
        "S21_notch_dB", "s21_12_15_max_dB", "loss_in_mean_pct", "loss_10GHz_pct"
    ]
    print(df[cols].to_string(index=False))

    # Build clean 3-panel publication figure (S11 & S21 for Series A, B, C)
    plt.rcParams.update({"font.size": 9.5, "axes.grid": True, "grid.alpha": 0.30, "savefig.dpi": 300})
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 8.0), sharex=True)

    series_order = [
        "A (Ref19, S=0.10, Lc=6.35)",
        "B (Run 8, S=0.10, Lc=5.81)",
        "C (Genis S=0.15, Lc=6.35)",
    ]
    titles = [
        "Seri A: Ref 19 (S = 0,10 mm, Lc = 6,35 mm)",
        "Seri B: Run 8 (S = 0,10 mm, Lc = 5,81 mm)",
        "Seri C: Genis Bosluk (S = 0,15 mm, Lc = 6,35 mm)",
    ]
    palettes = [
        ["#1e293b", "#64748b", "#059669", "#d97706", "#dc2626"],
        ["#1e293b", "#059669"],
        ["#1e293b", "#059669", "#dc2626"],
    ]
    lstyles = [
        ["--", ":", "-", "-.", "-"],
        ["--", "-"],
        ["--", "-", "-."],
    ]

    for col_i, (ser, ttl, pal, ls_list) in enumerate(zip(series_order, titles, palettes, lstyles)):
        ax11 = axes[0, col_i]
        ax21 = axes[1, col_i]
        sub = df[df["series"] == ser]
        for j, (_, row) in enumerate(sub.iterrows()):
            f, s11_db, s21_db = curves[(ser, row["label"])]
            lw = 2.2 if ("0.00" in row["label"] or "Run 19" in row["label"] or "Run 8" in row["label"] or (col_i == 2 and "0.40" in row["label"])) else 1.5
            lbl = f"{row['label']}  (üst kambur: {row['hi_hump_dB']:.1f} dB)"
            ax11.plot(f, s11_db, color=pal[j], ls=ls_list[j], lw=lw, label=lbl)
            ax21.plot(f, s21_db, color=pal[j], ls=ls_list[j], lw=lw, label=row["label"])

        ax11.axvspan(7.5, 9.0, color="#fef3c7", alpha=0.45, label="Üst kambur (7,5–9,0 GHz)" if col_i == 0 else None)
        ax11.axhline(-10.0, color="#94a3b8", ls=":", lw=1.0)
        ax11.axhline(-12.0, color="#059669", ls=":", lw=1.0)
        ax11.set_ylim(-35, 1)
        ax11.set_xlim(1.0, 14.5)
        ax11.set_title(ttl, fontweight="bold", fontsize=10.2)
        if col_i == 0:
            ax11.set_ylabel("S11(dB)")
        ax11.legend(loc="lower left", fontsize=7.6, framealpha=0.92)

        ax21.axvspan(3.1, 10.6, color="#dcfce7", alpha=0.30)
        ax21.axhline(-3.0, color="#94a3b8", ls=":", lw=1.0)
        ax21.axhline(-20.0, color="#64748b", ls=":", lw=0.9)
        ax21.set_ylim(-38, 1)
        ax21.set_xlim(1.0, 14.5)
        ax21.set_xlabel("Frekans (GHz)")
        if col_i == 0:
            ax21.set_ylabel("S21(dB)")
        ax21.legend(loc="lower left", fontsize=7.6, framealpha=0.92)

    fig.suptitle(
        "Kontrollü 3B CST DGS Deneyi: DGS = 0 (Düz Toprak) vs. Dar ve Geniş DGS — İyileşme ve Aşırı Kuplaj (Over-Coupling) Sınırı",
        fontsize=12.0, fontweight="bold", y=0.99
    )
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    out_fig = FIG_DIR / "fig12_dgs_zero_vs_narrow_wide.png"
    fig.savefig(out_fig)
    plt.close(fig)
    print(f"\nSaved figure: {out_fig}")


if __name__ == "__main__":
    main()
