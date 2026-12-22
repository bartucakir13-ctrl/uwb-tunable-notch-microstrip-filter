# -*- coding: utf-8 -*-
"""
Aşama 2 — Otomatik .s2p İşleme, Özellik Çıkarımı ve L-C Eşdeğer Devre Hesabı
180 adet gerçek CST .s2p dosyasını scikit-rf ile okuyarak:
  - f_notch (GHz), S21_notch_dB, S11_notch_dB
  - max_S11_pb_full_dB (3.1-10.6 GHz, f_notch +- 0.35 GHz hariç)
  - max_S11_pb_inner_dB (3.6-10.2 GHz, f_notch +- 0.35 GHz hariç)
  - max_S11_pb_excl05_dB (3.6-10.2 GHz, f_notch +- 0.50 GHz hariç)
  - f_low_3dB, f_high_3dB, mean_IL_pb_dB
  - Grup gecikmesi tau_g (ns): geçiş bandı ortalama, std, p95
  - Otomatik şönt seri-RLC eşdeğer devre parametreleri: BW_3dB_MHz, BW_10dB_MHz,
    Q_L, Q_u, Q_e, R_eq_ohm, L_eq_nH, C_eq_pF
çıkarır ve ml_project/data/dataset.csv olarak kaydeder.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import skrf as rf
from scipy.signal import find_peaks

Z0 = 50.0  # Ohm

def extract_single_run(s2p_path: Path, row: pd.Series) -> dict:
    ntwk = rf.Network(str(s2p_path))
    f_hz = ntwk.f
    f_ghz = f_hz / 1e9
    s11 = ntwk.s[:, 0, 0]
    s21 = ntwk.s[:, 1, 0]

    s11_mag = np.maximum(np.abs(s11), 1e-12)
    s21_mag = np.maximum(np.abs(s21), 1e-12)
    s11_db = 20.0 * np.log10(s11_mag)
    s21_db = 20.0 * np.log10(s21_mag)

    # --- 1) Çentik (Notch) Tespiti (yerel minimum + fiziksel doğrulama) ---
    # U-slot + C_var çentiği [3.15, 9.20] GHz aralığında S21 yerel minimumu ve S11 yerel tepesi verir
    m_search = (f_ghz >= 3.15) & (f_ghz <= 9.20)
    idx_offset = np.where(m_search)[0][0]
    s21_sub = s21_db[m_search]
    f_sub = f_ghz[m_search]
    s11_sub = s11_db[m_search]

    # En derin prominence >= 4 dB yerel çukurları bul
    peaks, props = find_peaks(-s21_sub, prominence=4.0, distance=25)

    quality_flag = "OK"
    if len(peaks) == 0:
        # Fallback: alt/üst kenar hariç 3.4-8.8 GHz arası global minimum
        m_fb = (f_ghz >= 3.40) & (f_ghz <= 8.80)
        idx_n = np.where(m_fb)[0][np.argmin(s21_db[m_fb])]
        quality_flag = "NO_PEAK_FALLBACK"
    else:
        # Birden fazla çukur varsa, S21 en derin (ve S11 > -5 dB olan) çukuru seç
        best_p = None
        best_val = 1e9
        for p in peaks:
            val = s21_sub[p]
            # Gerçek çentikte S11 yüksektir (> -6 dB)
            if s11_sub[p] > -6.0 and val < best_val:
                best_val = val
                best_p = p
        if best_p is None:
            best_p = peaks[np.argmin(s21_sub[peaks])]
            quality_flag = "LOW_S11_PEAK"
        idx_n = idx_offset + best_p

    f_notch = float(f_ghz[idx_n])
    s21_notch = float(s21_db[idx_n])
    s11_notch = float(s11_db[idx_n])
    s21_mag_n = float(s21_mag[idx_n])

    # Eğer çentik 3.55 GHz altına inip alt kesim kenarıyla birleştiyse bayrakla (ama silme!)
    if f_notch < 3.55:
        quality_flag = "NEAR_LOW_EDGE"
    elif f_notch > 8.0:
        quality_flag = "HIGH_FREQ_NOTCH"

    # --- 2) Geçiş Bandı Kenarları (-3 dB) ---
    # Alt kenar: 2.0 GHz'den başlayıp ilk S21 >= -3 dB noktası (çentik alt kesime yakınsa dikkat)
    idx_lo_cand = np.where((f_ghz >= 2.0) & (f_ghz <= 5.0) & (s21_db >= -3.0))[0]
    f_low_3db = float(f_ghz[idx_lo_cand[0]]) if len(idx_lo_cand) else np.nan

    idx_hi_cand = np.where((f_ghz >= 7.0) & (f_ghz <= 12.5) & (s21_db >= -3.0))[0]
    f_high_3db = float(f_ghz[idx_hi_cand[-1]]) if len(idx_hi_cand) else np.nan

    # --- 3) Geçiş Bandı S11 ve S21 Metrikleri (Çentik Bandı HARİÇ!) ---
    # (a) Tam FCC 3.1-10.6 GHz, f_notch +- 0.35 GHz hariç
    m_pb_full = (f_ghz >= 3.10) & (f_ghz <= 10.60) & (np.abs(f_ghz - f_notch) > 0.35)
    max_s11_pb_full = float(np.max(s11_db[m_pb_full]))

    # (b) İç geçiş bandı 3.60-10.20 GHz, f_notch +- 0.35 GHz hariç (kenar etkisinden arınmış)
    m_pb_inner = (f_ghz >= 3.60) & (f_ghz <= 10.20) & (np.abs(f_ghz - f_notch) > 0.35)
    max_s11_pb_inner = float(np.max(s11_db[m_pb_inner]))
    mean_s11_pb_inner = float(np.mean(s11_db[m_pb_inner]))
    mean_il_pb_inner = float(-np.mean(s21_db[m_pb_inner]))
    min_s21_pb_inner = float(np.min(s21_db[m_pb_inner]))

    # (c) 3.60-10.20 GHz, f_notch +- 0.50 GHz hariç (çentik omuzları tamamen dışarıda)
    m_pb_excl05 = (f_ghz >= 3.60) & (f_ghz <= 10.20) & (np.abs(f_ghz - f_notch) > 0.50)
    max_s11_pb_excl05 = float(np.max(s11_db[m_pb_excl05]))

    # (d) 7.5-9.0 GHz üst geçiş kambur bölgesi (DGS etkisinin en net görüldüğü bölge)
    m_hump = (f_ghz >= 7.50) & (f_ghz <= 9.00) & (np.abs(f_ghz - f_notch) > 0.50)
    max_s11_hump = float(np.max(s11_db[m_hump])) if np.any(m_hump) else np.nan

    # --- 4) Grup Gecikmesi tau_g (ns) ---
    phase_s21 = np.unwrap(np.angle(s21))
    dphi_df = np.gradient(phase_s21, f_hz)
    tau_g_ns = -(1.0 / (2.0 * np.pi)) * dphi_df * 1e9  # ns

    # Çentik +- 0.50 GHz hariç iç geçiş bandında grup gecikmesi
    tau_pb = tau_g_ns[m_pb_excl05]
    tau_g_mean_ns = float(np.mean(tau_pb))
    tau_g_std_ns = float(np.std(tau_pb))
    tau_g_p95_ns = float(np.percentile(tau_pb, 95))

    # --- 5) Otomatik Eşdeğer Devre Çıkarımı (Şönt Seri-RLC Bant-Durduran Modeli) ---
    # Referans geçiş seviyesi: çentikten ~0.6-1.0 GHz uzaktaki sol/sağ omuz ortalaması (veya -0.7 dB)
    m_ref = ((np.abs(f_ghz - f_notch) >= 0.70) & (np.abs(f_ghz - f_notch) <= 1.20) &
             (f_ghz >= 3.60) & (f_ghz <= 10.20))
    s21_ref_db = float(np.median(s21_db[m_ref])) if np.any(m_ref) else -0.7
    s21_ref_db = float(np.clip(s21_ref_db, -2.5, -0.2))

    # -3 dB bant genişliği (S21_ref - 3 dB çizgisini sol ve sağdan kestiği ilk noktalar)
    thresh_3db = s21_ref_db - 3.0
    # Sol kesişim: idx_n'den sola doğru git, ilk >= thresh_3db
    i_l = idx_n
    while i_l > 0 and s21_db[i_l] < thresh_3db:
        i_l -= 1
    # Lineer interpolasyon
    if i_l < idx_n and s21_db[i_l] >= thresh_3db:
        t = (thresh_3db - s21_db[i_l + 1]) / (s21_db[i_l] - s21_db[i_l + 1] + 1e-12)
        f_3l = f_ghz[i_l + 1] + t * (f_ghz[i_l] - f_ghz[i_l + 1])
    else:
        f_3l = np.nan

    i_r = idx_n
    n_tot = len(f_ghz)
    while i_r < n_tot - 1 and s21_db[i_r] < thresh_3db:
        i_r += 1
    if i_r > idx_n and s21_db[i_r] >= thresh_3db:
        t = (thresh_3db - s21_db[i_r - 1]) / (s21_db[i_r] - s21_db[i_r - 1] + 1e-12)
        f_3r = f_ghz[i_r - 1] + t * (f_ghz[i_r] - f_ghz[i_r - 1])
    else:
        f_3r = np.nan

    # -10 dB bant genişliği
    thresh_10db = -10.0
    if s21_notch < thresh_10db:
        j_l = idx_n
        while j_l > 0 and s21_db[j_l] < thresh_10db:
            j_l -= 1
        j_r = idx_n
        while j_r < n_tot - 1 and s21_db[j_r] < thresh_10db:
            j_r += 1
        bw_10db_mhz = float((f_ghz[j_r] - f_ghz[j_l]) * 1000.0)
    else:
        bw_10db_mhz = 0.0

    bw_3db_ghz = float(f_3r - f_3l) if (np.isfinite(f_3l) and np.isfinite(f_3r) and f_3r > f_3l) else np.nan
    bw_3db_mhz = bw_3db_ghz * 1000.0 if np.isfinite(bw_3db_ghz) else np.nan

    # Şönt Seri-RLC Eşdeğer Devre Formülleri (Z0 = 50 Ohm):
    #   S21(w) = 1 / (1 + Z0 / (2 * (R + j*w*L + 1/(j*w*C))))
    #   Q_L = f_notch / BW_3dB
    #   |S21(f_notch)|_norm = |S21(f_notch)| / |S21_ref|
    #   Q_e = Q_L / (1 - |S21|_norm),   Q_u = Q_L / |S21|_norm
    #   L_eq = Z0 * Q_e / (4 * pi * f_notch),   C_eq = 1 / ((2*pi*f_notch)^2 * L_eq)
    #   R_eq = (Z0 / 2) * |S21|_norm / (1 - |S21|_norm)
    if np.isfinite(bw_3db_ghz) and bw_3db_ghz > 0.01:
        f0_hz = f_notch * 1e9
        s21_norm = float(np.clip(10.0 ** ((s21_notch - s21_ref_db) / 20.0), 1e-4, 0.95))
        q_l = f_notch / bw_3db_ghz
        q_e = q_l / (1.0 - s21_norm)
        q_u = q_l / s21_norm
        l_eq_h = (Z0 * q_e) / (4.0 * np.pi * f0_hz)
        c_eq_f = 1.0 / (((2.0 * np.pi * f0_hz) ** 2) * l_eq_h)
        r_eq_ohm = (Z0 / 2.0) * s21_norm / (1.0 - s21_norm)
        l_eq_nh = l_eq_h * 1e9
        c_eq_pf = c_eq_f * 1e12
    else:
        q_l = q_e = q_u = l_eq_nh = c_eq_pf = r_eq_ohm = np.nan

    return {
        "run_id": int(row["run_id"]),
        "L_notch": float(row["L_notch"]),
        "W_notch": float(row["W_notch"]),
        "Lc": float(row["Lc"]),
        "W_dgs": float(row["W_dgs"]),
        "C_var": float(row["C_var"]),
        "f_notch_GHz": round(f_notch, 5),
        "S21_notch_dB": round(s21_notch, 3),
        "S11_notch_dB": round(s11_notch, 3),
        "max_S11_pb_full_dB": round(max_s11_pb_full, 3),
        "max_S11_pb_inner_dB": round(max_s11_pb_inner, 3),
        "max_S11_pb_excl05_dB": round(max_s11_pb_excl05, 3),
        "mean_S11_pb_inner_dB": round(mean_s11_pb_inner, 3),
        "max_S11_hump_dB": round(max_s11_hump, 3) if np.isfinite(max_s11_hump) else np.nan,
        "mean_IL_pb_dB": round(mean_il_pb_inner, 3),
        "min_S21_pb_dB": round(min_s21_pb_inner, 3),
        "f_low_3dB_GHz": round(f_low_3db, 4) if np.isfinite(f_low_3db) else np.nan,
        "f_high_3dB_GHz": round(f_high_3db, 4) if np.isfinite(f_high_3db) else np.nan,
        "tau_g_mean_ns": round(tau_g_mean_ns, 4),
        "tau_g_std_ns": round(tau_g_std_ns, 4),
        "tau_g_p95_ns": round(tau_g_p95_ns, 4),
        "BW_3dB_MHz": round(bw_3db_mhz, 2) if np.isfinite(bw_3db_mhz) else np.nan,
        "BW_10dB_MHz": round(bw_10db_mhz, 2),
        "Q_L": round(q_l, 3) if np.isfinite(q_l) else np.nan,
        "Q_u": round(q_u, 2) if np.isfinite(q_u) else np.nan,
        "Q_e": round(q_e, 3) if np.isfinite(q_e) else np.nan,
        "R_eq_ohm": round(r_eq_ohm, 3) if np.isfinite(r_eq_ohm) else np.nan,
        "L_eq_nH": round(l_eq_nh, 4) if np.isfinite(l_eq_nh) else np.nan,
        "C_eq_pF": round(c_eq_pf, 5) if np.isfinite(c_eq_pf) else np.nan,
        "quality_flag": quality_flag,
    }


def main():
    proj_dir = Path(__file__).resolve().parents[1]
    data_dir = proj_dir / "data"
    s2p_dir = data_dir / "s2p"
    lhs_df = pd.read_csv(data_dir / "lhs_design_matrix.csv")
    log_df = pd.read_csv(data_dir / "run_log.csv")

    records = []
    for _, row in lhs_df.iterrows():
        rid = int(row["run_id"])
        s2p_path = s2p_dir / f"run_{rid:03d}.s2p"
        if not s2p_path.exists():
            print(f"[UYARI] Eksik dosya: {s2p_path}")
            continue
        rec = extract_single_run(s2p_path, row)
        records.append(rec)

    df = pd.DataFrame(records)
    # Logdan gercek sureyi ekle
    df = df.merge(log_df[["run_id", "elapsed_s", "ar_used"]], on="run_id", how="left")

    out_csv = data_dir / "dataset.csv"
    df.to_csv(out_csv, index=False, lineterminator="\n")
    print(f"dataset.csv olusturuldu: {out_csv} | N = {len(df)} satir, {len(df.columns)} sutun\n")

    print("=== Kalite Bayraklari ===")
    print(df["quality_flag"].value_counts().to_string())

    print("\n=== Ana Hedef ve Fiziksel Metrik Ozeti ===")
    cols_show = [
        "f_notch_GHz", "S21_notch_dB", "S11_notch_dB",
        "max_S11_pb_full_dB", "max_S11_pb_inner_dB", "max_S11_pb_excl05_dB", "max_S11_hump_dB",
        "mean_IL_pb_dB", "tau_g_mean_ns", "tau_g_std_ns",
        "BW_3dB_MHz", "Q_L", "Q_u", "L_eq_nH", "C_eq_pF", "R_eq_ohm"
    ]
    print(df[cols_show].describe().loc[["count", "min", "25%", "50%", "75%", "max", "mean"]].round(3).T.to_string())

    print("\n=== Supheli / Uç Bayrakli Kosular (Varsa) ===")
    flagged = df[df["quality_flag"] != "OK"]
    if len(flagged):
        print(flagged[["run_id", "L_notch", "W_notch", "C_var", "f_notch_GHz", "S21_notch_dB", "S11_notch_dB", "quality_flag"]].to_string(index=False))
    else:
        print("Hicbir anomali yok!")

    print("\n=== S21_notch_dB < -20 dB Orani ===")
    n20 = (df["S21_notch_dB"] < -20.0).sum()
    print(f"S21(dB)_notch < -20 dB: {n20} / {len(df)} (%{100.0*n20/len(df):.1f})")

if __name__ == "__main__":
    main()
