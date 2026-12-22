# -*- coding: utf-8 -*-
"""
Quick-Start Touchstone (.s2p) RF & Shunt Series-RLC Analyzer (scikit-rf)
Runs directly on the verified 3D CST sample .s2p files in sample_data/dgs_study_s2p/.
"""
from pathlib import Path
import numpy as np
import skrf as rf


def analyze_s2p(s2p_path: Path, z0: float = 50.0) -> dict:
    ntwk = rf.Network(str(s2p_path))
    f_hz = ntwk.f
    f_ghz = f_hz / 1e9
    s11 = ntwk.s[:, 0, 0]
    s21 = ntwk.s[:, 1, 0]

    s11_db = 20.0 * np.log10(np.maximum(np.abs(s11), 1e-12))
    s21_db = 20.0 * np.log10(np.maximum(np.abs(s21), 1e-12))

    # Locate tunable U-slot notch inside 3.5-8.0 GHz
    m_search = (f_ghz >= 3.5) & (f_ghz <= 8.0)
    idx_n = np.where(m_search)[0][np.argmin(s21_db[m_search])]
    f_notch = float(f_ghz[idx_n])
    s21_notch = float(s21_db[idx_n])

    # Passband metrics excluding +-0.5 GHz notch guard band
    m_pb = (f_ghz >= 3.6) & (f_ghz <= 10.2) & (np.abs(f_ghz - f_notch) > 0.5)
    m_hump = (f_ghz >= 7.5) & (f_ghz <= 9.0) & (np.abs(f_ghz - f_notch) > 0.5)
    mean_il = float(-np.mean(s21_db[m_pb]))
    mean_s11 = float(np.mean(s11_db[m_pb]))
    max_s11_hump = float(np.max(s11_db[m_hump]))

    # Passband group delay (ns)
    phase_s21 = np.unwrap(np.angle(s21))
    tau_g_ns = -(1.0 / (2.0 * np.pi)) * np.gradient(phase_s21, f_hz) * 1e9
    gd_mean = float(np.mean(tau_g_ns[m_pb]))

    # 3-dB bandwidth & shunt series-RLC equivalent model at notch
    lvl_3db = -3.0
    left = np.where((f_ghz < f_notch) & (s21_db >= lvl_3db))[0]
    right = np.where((f_ghz > f_notch) & (s21_db >= lvl_3db))[0]
    if len(left) and len(right):
        bw_hz = float((f_ghz[right[0]] - f_ghz[left[-1]]) * 1e9)
        f0_hz = f_notch * 1e9
        q_l = f0_hz / max(bw_hz, 1e6)
        s21_lin = float(np.abs(s21[idx_n]))
        # Shunt series-RLC: |S21(f0)| = 2*R / (Z0 + 2*R) -> R = Z0 * |S21| / (2*(1-|S21|))
        r_eq = (z0 * s21_lin) / max(2.0 * (1.0 - s21_lin), 1e-6)
        q_u = q_l / max(s21_lin, 1e-6)
        l_nh = (q_u * r_eq) / (2.0 * np.pi * f0_hz) * 1e9
        c_pf = 1.0 / ((2.0 * np.pi * f0_hz) ** 2 * (l_nh * 1e-9)) * 1e12
    else:
        q_l, r_eq, l_nh, c_pf = np.nan, np.nan, np.nan, np.nan

    return {
        "file": s2p_path.name,
        "f_notch_GHz": f_notch,
        "S21_notch_dB": s21_notch,
        "mean_IL_dB": mean_il,
        "mean_S11_dB": mean_s11,
        "hump_S11_dB": max_s11_hump,
        "gd_mean_ns": gd_mean,
        "L_eq_nH": l_nh,
        "C_eq_pF": c_pf,
        "R_eq_ohm": r_eq,
        "Q_L": q_l,
    }


def main() -> None:
    s2p_dir = Path(__file__).resolve().parent.parent / "sample_data" / "dgs_study_s2p"
    files = sorted(s2p_dir.glob("*.s2p"))
    header = (
        f"{'File':<22} {'f_n(GHz)':>8} {'S21_n(dB)':>9} {'IL(dB)':>7} "
        f"{'S11_pb':>7} {'Hump':>7} {'GD(ns)':>7} {'L(nH)':>6} {'C(pF)':>6} {'R(Ohm)':>7}"
    )
    print(header)
    print("-" * len(header))
    for fp in files:
        r = analyze_s2p(fp)
        print(
            f"{r['file']:<22} {r['f_notch_GHz']:8.3f} {r['S21_notch_dB']:9.2f} "
            f"{r['mean_IL_dB']:7.2f} {r['mean_S11_dB']:7.2f} {r['hump_S11_dB']:7.2f} "
            f"{r['gd_mean_ns']:7.3f} {r['L_eq_nH']:6.2f} {r['C_eq_pF']:6.3f} {r['R_eq_ohm']:7.2f}"
        )


if __name__ == "__main__":
    main()
