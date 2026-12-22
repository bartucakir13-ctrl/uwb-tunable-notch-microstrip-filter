# 3.1–10.6 GHz Tunable-Notch UWB Microstrip Bandpass Filter (Rogers RO4350B)

**Full-Wave 3D EM Design (CST Studio Suite), Controlled DGS Coupling Analysis, Electronic Varactor Notch Tuning & Automated `scikit-rf` Shunt-RLC Extraction**

*Pre-Capstone & TÜBİTAK 2209-A Research Project (Work Package 3 Completed) — Bartu Çakır, Kocaeli University ECE*

---

## 1. RF Design Overview & Substrate Stackup

This project designs and characterizes a planar **Ultra-Wideband (UWB, 3.1–10.6 GHz)** microstrip bandpass filter on **Rogers RO4350B**, combining:
1. A **Multi-Mode Resonator (MMR)** stepped-impedance microstrip core with parallel-coupled `λg/4` feed lines (synthesized analytically via copper-thickness-corrected Hammerstad-Jensen equations),
2. Bottom-ground **Defected Ground Structure (DGS)** apertures beneath the coupling gaps to enhance tight capacitive coupling at practical PCB trace/gap tolerances (`S ≥ 0.10 mm`) and flatten upper-band return loss,
3. A **varactor-loaded U-slot quarter-wave notch resonator** (`C_var = 0.05–0.40 pF`, series `R_ESR = 0.2 Ω`) etched into the central MMR section for continuous electronic suppression of **Wi-Fi 5/6E & 5G NR n79** interference without changing the physical PCB geometry.

<p align="center">
  <img src="figures/01_filter_architecture_ro4350b.png" width="90%" alt="Proposed RO4350B MMR + DGS + Varactor U-Slot UWB Filter Architecture" />
</p>

### Substrate & Physical Specifications

| Parameter | Value | Notes |
| :--- | :--- | :--- |
| **Substrate** | Rogers RO4350B | High-frequency hydrocarbon ceramic laminate |
| **Dielectric Constant (`εr`)** | `3.66` | Design value @ 10 GHz |
| **Loss Tangent (`tanδ`)** | `0.0037` | @ 10 GHz |
| **Substrate Thickness (`h`)** | `0.508 mm` (20 mil) | Standard commercial thickness |
| **Copper Cladding (`t_cu`)** | `35 µm` (1 oz) | Annealed copper modeled with surface losses |
| **50 Ω Feed Width (`W_feed`)** | `1.075 mm` | Analytical Hammerstad-Jensen (`Z0 = 50.0 Ω`, `ε_eff = 2.86`) |
| **MMR Impedance Ratio (`R_Z = Z1/Z2`)** | `2.97` | Places first 3 MMR modes at `4.56 / 6.85 / 9.14 GHz` inside UWB band |
| **EM Solver Setup** | CST Studio Suite (Time Domain) | 15 cells/λ, AR-Filter enabled, 5001 frequency points (`1–15 GHz`) |

---

## 2. Analytical MMR Synthesis & Full-Wave 3D EM Performance

Using `rf_analysis/ro4350b_synthesis.py`, the stepped-impedance MMR ratio `R_Z = Z1 / Z2` positions the odd and even resonant modes (`f_m1`, `f_m2`, `f_m3`) symmetrically across the FCC UWB mask (`f0 = 6.85 GHz`).

<p align="center">
  <img src="figures/03_mmr_odd_even_modes.png" width="49%" alt="MMR odd and even resonant modes versus impedance ratio" />
  <img src="figures/02_cst_mmr_3d_model.png" width="49%" alt="CST Studio Suite 3D microstrip MMR filter model" />
</p>

### Reference Filter Performance (Run 19, `S = 0.10 mm`, `W_dgs = 0.20 mm`, `C_var = 0.10 pF`)

| RF Metric | Full-Wave 3D CST Result |
| :--- | :--- |
| **-3 dB Passband (`f_low – f_high`)** | **3.34 – 10.63 GHz** (`7.29 GHz` bandwidth) |
| **Mean Passband Insertion Loss (`|S21|`)** | **0.73 dB** *(Series B Run 8 achieves **0.56 dB**)* |
| **Mean Passband Return Loss (`|S11|`)** | **-15.01 dB** *(upper-band pole **-45.0 dB @ 10.0 GHz**)* |
| **Nominal Notch Frequency (`C_var = 0.10 pF`)** | **5.41 GHz** |
| **Nominal Notch Attenuation (`S21`)** | **-24.58 dB** |
| **Passband Group Delay (`τ_g`)** | **0.293 ns** mean *(bare MMR baseline `0.203–0.290 ns`, `Δτ_g = 0.087 ns`)* |
| **Electronic Varactor Tuning (`0.05 → 0.40 pF`)** | **5.78 GHz → 4.01 GHz** (**1.77 GHz continuous sweep**, `S21 ≤ -24.0 dB` everywhere) |

<p align="center">
  <img src="figures/04_ref19_s11_s21_uwb_notch.png" width="92%" alt="Reference Run 19 S11 and S21 UWB filter response" />
</p>

<p align="center">
  <img src="figures/05_varactor_electronic_tuning_1p77ghz.png" width="92%" alt="Continuous 1.77 GHz electronic varactor notch sweep from 0.05 to 0.40 pF" />
</p>

<p align="center">
  <img src="figures/06_uwb_group_delay_flatness.png" width="85%" alt="UWB passband group delay flatness in CST" />
</p>

---

## 3. Controlled 3D CST DGS Study: Return-Loss Improvement vs. Over-Coupling

A controlled 10-point 3D CST parametric study (`sample_data/dgs_study_s2p/`) isolated the effect of bottom-ground DGS slot width (`W_dgs = 0` solid ground vs. narrow vs. wide DGS) across three coupling-gap regimes:

- **Series B (`S = 0.10 mm, Lc = 5.81 mm`):** Optimal DGS (`W_dgs = 0.403 mm`) reduces the upper-band (`7.5–9.0 GHz`) `S11` hump from **`-9.23 dB` → `-13.67 dB`** (**4.4 dB return-loss improvement**) and lowers mean insertion loss from `0.76 dB` to **`0.56 dB`**.
- **Series C (Relaxed PCB Gap `S = 0.15 mm`):** `W_dgs = 0.40 mm` improves the upper-band hump from **`-11.77 dB` → `-14.29 dB`**, while widening further to `W_dgs = 0.80 mm` crosses the **over-coupling boundary** (`-10.30 dB`), confirming a clear physical optimum for DGS aperture sizing.

<p align="center">
  <img src="figures/07_dgs_controlled_overcoupling_study.png" width="96%" alt="Controlled 3D CST DGS zero vs narrow vs wide over-coupling study" />
</p>

---

## 4. Automated Shunt Series-RLC Equivalent Circuit Extraction (`scikit-rf`)

To bridge 3D full-wave EM behavior with lumped microwave circuit theory, `rf_analysis/extract_s2p_and_rlc.py` parses Touchstone (`.s2p`) networks in `scikit-rf` and automatically extracts the 50 Ω **shunt series-RLC bandstop equivalent model** (`L_eq`, `C_eq`, `R_eq`, `Q_L`, `Q_u`, `Q_e`) for the tunable U-slot notch:

- Across **180 automated CST Time-Domain simulations** (`cst_automation/run_parametric_sweep.bas`), **178/180 (98.9%)** satisfied `S21_notch < -20 dB` (mean `-26.89 dB` across `3.32–7.68 GHz`).
- On representative Run 028 (`L_eq = 7.02 nH`, `C_eq = 0.121 pF`, `R_eq = 1.61 Ω`, `Q_L = 9.1`), the extracted analytical shunt series-RLC network reproduces full-wave 3D CST `S21` within **1.21 dB RMSE** across a `2.4 GHz` window around the notch.

<p align="center">
  <img src="figures/08_rlc_equivalent_circuit_fit.png" width="94%" alt="180 CST runs coverage and shunt series-RLC equivalent circuit verification" />
</p>

---

## 5. CST Parametric Automation & Fast Inverse Synthesis Verification

To accelerate iterative geometry tuning in CST (`~115 s` per full-wave 3D run), a fast surrogate-assisted inverse solver (GPR + Differential Evolution, `< 1 s` runtime) was benchmarked against **4 unseen target specifications** directly re-simulated in 3D CST:

| Validation Target | Regime | Target `f_notch` | CST 3D EM `f_notch` | Frequency Error | CST `S21_notch` |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **5G NR n79** | In-Distribution | `4.800 GHz` | `4.7996 GHz` | **`0.4 MHz`** | `-24.17 dB` |
| **Wi-Fi 5 (UNII)** | In-Distribution | `5.500 GHz` | `5.4968 GHz` | **`3.2 MHz`** | `-24.36 dB` |
| **Wi-Fi 6E** | In-Distribution | `6.400 GHz` | `6.3928 GHz` | **`7.2 MHz`** | `-24.66 dB` |
| **X-Band Edge** | Extrapolation | `7.900 GHz` | `7.9272 GHz` | `27.2 MHz` | `-24.79 dB` |

*In-distribution mean frequency error: **`3.60 MHz`** across all three wireless bands, with **`S21 < -24.1 dB`** confirmed on 4/4 full-wave CST runs.*

<p align="center">
  <img src="figures/09_cst_4pt_inverse_verification.png" width="92%" alt="4-point unseen 3D CST verification of inverse synthesized geometries" />
</p>

---

## 6. Repository Structure & Quick Start

```text
├── figures/                         # CST 3D layouts, S11/S21 plots, varactor sweep, DGS & RLC figures
├── rf_analysis/
│   ├── ro4350b_synthesis.py         # Hammerstad-Jensen microstrip & MMR mode analytical calculator
│   ├── plot_sample_s2p.py           # Quick-start scikit-rf Touchstone (.s2p) & RLC analyzer on sample data
│   ├── extract_s2p_and_rlc.py       # Full batch Touchstone S-parameter & shunt series-RLC extractor
│   └── analyze_dgs_study.py         # Controlled DGS 3-series comparison script
├── cst_automation/
│   └── run_parametric_sweep.bas     # CST Studio Suite VBA parametric sweep & .s2p export macro
└── sample_data/
    ├── dgs_study_s2p/               # Verified 3D CST Touchstone (.s2p) files (Series A/B/C DGS study)
    ├── dgs_comparison_metrics.csv   # Full RF metrics table across all 10 DGS configurations
    └── cst_4pt_verification.csv     # 4-point unseen 3D CST verification metrics
```

### Run Locally (`Python 3.10+`, `scikit-rf`, `numpy`, `scipy`, `matplotlib`)
```bash
# 1. Analytical Hammerstad-Jensen RO4350B MMR synthesis
python rf_analysis/ro4350b_synthesis.py

# 2. Parse sample 3D CST .s2p files & extract passband S11/S21, group delay & shunt-RLC parameters
python rf_analysis/plot_sample_s2p.py
```

*(Note: Raw `.cst` binary project files and the complete 180-run dataset are retained privately pending TÜBİTAK 2209-A final reporting and planned VNA measurement validation at Kocaeli University MİLTEK Lab.)*
