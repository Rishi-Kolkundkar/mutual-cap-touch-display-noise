# Mutual-Capacitance Touch Sensing & Display Noise Immunity

LTspice design and analysis of an analog front-end (AFE) for a 2×2 mutual-capacitance touchscreen operating under capacitively coupled display switching interference.

---

## Problem Statement

In touch-integrated displays, the touch electrode matrix sits directly above high-voltage display switching lines. Rapid display transitions couple displacement current (`i_noise = C_p * dV/dt`) into the touch receive (RX) electrodes through parasitic inter-layer capacitance.

Because mutual-capacitance touch sensing detects picofarad-scale drops in coupling capacitance (`5 pF → 3 pF`), coupled display noise can:

- Saturate the receive amplifier chain against the supply rails.
- Rectify inside the demodulator into permanent DC offsets that mask valid touches.
- Leak through analog filters via harmonics, near-band beating, or direct in-band overlap.

This project models the coupled touch-display system in LTspice, designs a narrowband analog front-end to reject out-of-band interference, characterizes the physical limits of analog filtering, and validates display-blanking synchronization to resolve in-band interference.

---

## System Architecture

A `100 kHz`, `3 V` square-wave carrier drives two transmit rows (`TX0`, `TX1`) using time-division multiplexing (TDM) in alternating `5 ms` slots across a 2×2 electrode grid (`C_m = 5 pF` untouched, `3 pF` touched; `3 kΩ` ITO trace resistance). Display interference (`V2`, nominal `30.3 kHz`, `5 V`) couples into both receive columns through `1 pF` parasitic capacitances (`C6`, `C7`).

Each receive column (`RX_channel`) consists of five cascaded stages:

| Stage | Subcircuit / Components | Key Parameters | Role |
| :--- | :--- | :--- | :--- |
| **1. Charge Amplifier** | `U1`, `C4 = 10 pF`, `R1 = 1 MΩ` | High-pass corner `f_c ≈ 15.9 kHz`; passband gain `-C_m / C4` | Converts mutual-capacitance current to voltage; virtual ground shunts RX-to-GND parasitics while `R1` provides DC bias stability |
| **2. Bandpass Filter** | `BPF_100k` (2nd-order MFB) | `f0 = 100 kHz`, `Q = 5`, `BW = 20 kHz`, `A0 = 1` (`R1 = 7.96 kΩ`, `R2 = 162 Ω`, `R3 = 15.9 kΩ`, `C1 = C2 = 1 nF`) | Attenuates out-of-band display noise (`30.3 kHz`) and carrier odd harmonics (`300 kHz`) by `~23.5 dB` (`15×`) |
| **3. AC Gain Stage** | `U2`, `R4 = 1 kΩ`, `R5 = 1.8 kΩ` | Non-inverting gain `G = 2.8×` | Lifts the filtered `100 kHz` sine wave above the diode forward drop while preserving `~1.6 V` headroom below `+5 V` |
| **4. Envelope Detector & LPF** | `Env_detector` (`D1`, `22 nF`, `10 kΩ`) + `R6 = 10 kΩ`, `C5 = 100 nF` | Envelope `τ = 220 µs`; LPF `τ = 1 ms` (`f_c ≈ 159 Hz`) | Demodulates the `100 kHz` carrier amplitude into a steady DC voltage, eliminating high-speed ADC requirements |
| **5. Output Buffer** | `U3`, `R7 = 1 kΩ`, `R8 = 1 kΩ` | Non-inverting gain `G = 2×` | Isolates the RC filter from downstream loads and scales `DC_OUT` into `0–3.5 V` |

---

## Touch Test Cases

Touch patterns are parameterized via `.param case=x` in `ltspice/touch_matrix_top.asc`:

| `case` | Scenario | Capacitive Drop (`dC00, dC01, dC10, dC11`) |
| :---: | :--- | :--- |
| `0` | Baseline (No Touch) | `0, 0, 0, 0 pF` |
| `1` | Single Touch at `(0,0)` | `2.0, 0, 0, 0 pF` |
| `2` | Single Touch at `(1,1)` | `0, 0, 0, 2.0 pF` |
| `3` | Interpolated / Off-Center Touch | `1.4, 0.6, 0, 0 pF` |
| `4` | Multi-Touch `(0,0)` & `(1,1)` | `2.0, 0, 0, 2.0 pF` |
| `5` | Palm / Full-Panel Touch | `1.8, 1.8, 1.8, 1.8 pF` |

---

## Experimental Results

All five interference experiments were evaluated on `Case = 1` (node `(0,0)` touched during `TX0`, `0–5 ms`; both nodes untouched during `TX1`, `5–10 ms`) with `R5 = 1.8 kΩ` and a `~2.4 V` fixed detection threshold.

| Exp | Test Condition | Touched `V(dc_rx0)` | Untouched `V(dc_rx1)` | Observations & Analysis |
| :---: | :--- | :---: | :---: | :--- |
| **1** | **Display OFF (`0 V`) vs. ON (`5 V`, `30.3 kHz`)**, BPF ON | `1.48 V → 1.71 V` | `3.29 V → 3.39 V` | Touch margin remains strong (`1.81 V → 1.68 V`, `~93%` preserved). The `+0.23 V` residual shift comes from the display's `90.9 kHz` 3rd harmonic falling inside the `90.4–110.4 kHz` BPF passband. |
| **2** | **BPF Bypassed vs. BPF Active** (`Vdisp = 5 V`, `30.3 kHz`) | `3.20 V → 1.70 V` | `4.97 V → 3.40 V` | Without the BPF, unfiltered display spikes and carrier harmonics rectify into a `+1.50 V` false DC offset on the touched node and clip the untouched channel at the `+5 V` rail (`4.97 V`). Enabling the BPF restores `1.6 V` of linear headroom. |
| **3** | **Display Slew-Rate Sweep** (`tr = 10 ns, 100 ns, 1 µs, 5 µs`) | `1.71 V` (`≤ 1 µs`) / `1.48 V` (`5 µs`) | `3.40 V` (`≤ 1 µs`) / `3.29 V` (`5 µs`) | Edges from `10 ns` to `1 µs` overlap identically at DC because their spectral corner (`f_c = 1 / (π * tr) ≥ 318 kHz`) is already blocked by the BPF. Slowing `tr` to `5 µs` drops `f_c` to `63.7 kHz`, attenuating the `90.9 kHz` 3rd harmonic before it reaches the filter. |
| **4** | **Display Frequency Sweep** (`15.2` to `100.0 kHz`) | `1.52 V` to `2.95 V` (see breakdown below) | `3.30 V` to `4.80 V` (see breakdown below) | Exposes three analog BPF failure modes: sub-harmonic sneak-through (`33.3 kHz`), near-band beating (`99.0 kHz`), and direct in-band collapse (`100.0 kHz`). |
| **5** | **Display Blanking Sync** (`100 kHz` ON `0–10 ms`, OFF `10–15 ms`) | `2.95 V → 1.52 V` | `4.80 V → 3.30 V` | Gating acquisition to the display blanking interval recovers node `(0,0)` from missed touch (`2.95 V`) back to clean detection (`1.52 V`, `1.78 V` margin). Sampling must occur at the settled tail of the slot (`~4–4.5 ms` after switching due to the `1 ms` RC time constant). |

### Experiment 4 Frequency Sweep Breakdown

| Display Frequency | Touched `V(dc_rx0)` | Untouched `V(dc_rx1)` | Failure Mode / Behavior |
| :---: | :---: | :---: | :--- |
| `15.2 kHz` | `1.52 V` | `3.30 V` | Out-of-band; cleanly rejected by BPF |
| `30.3 kHz` | `1.72 V` | `3.40 V` | Nominal display clock; minor `+0.20 V` shift from `90.9 kHz` 3rd harmonic |
| `33.3 kHz` | `2.02 V` | `3.82 V` | Sub-harmonic sneak-through; 3rd harmonic lands directly at `100 kHz` (`+0.50 V` shift) |
| `99.0 kHz` | `1.73–2.11 V` | `3.20–3.70 V` | Near-band beating; `1 kHz` beat ripple (`0.4–0.5 V` p-p) survives the `1 ms` RC averager |
| `100.0 kHz` | `2.95 V` | `4.80 V` | In-band collapse; crosses the `~2.4 V` threshold and causes a missed touch |

---

## Key Conclusions

1. **Frequency-domain filtering is necessary but insufficient:** The 2nd-order `100 kHz` MFB bandpass filter prevents rail saturation and rejects out-of-band noise by `~23.5 dB`, but cannot suppress interference whose fundamental or odd harmonics fall inside the `90–110 kHz` passband.
2. **Slew-rate control has a clear threshold:** Limiting display edge rates only improves post-BPF touch SNR once `1 / (π * tr)` falls below the `100 kHz` touch carrier frequency.
3. **Time-domain synchronization closes the gap:** Combining analog bandpass filtering with display-blanking synchronization (`V-blank`/`H-blank`) and tail-end TDM sampling eliminates in-band interference while keeping the readout hardware simple.

---

## How to Run

1. Open `ltspice/touch_matrix_top.asc` in **LTspice** (tested on LTspice 26.0.2).
2. Keep all `.asc` and `.asy` files inside `ltspice/` so hierarchical subcircuits (`RX_channel`, `BPF_100k`, `Env_detector`) resolve automatically.
3. Set `.param case=x` (`0`–`5`) to run an individual touch case, or comment it out and add `.step param case 0 5 1` to sweep all six cases.
4. Run the transient simulation and probe `V(dc_rx0)` and `V(dc_rx1)`.

---
