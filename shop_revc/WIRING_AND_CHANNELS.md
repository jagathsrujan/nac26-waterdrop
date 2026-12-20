# Rev C Wiring, Channel Map, Failsafe & BEC Power Budget

Reference: `aircraft/config_revc.json`, `DWG-05_Exploded_Assembly_Order`, `analysis/freecad_flight/REVC_FLIGHT_REPORT.md`, and `RULES.md`.

---

## 1. Competition Compliance — Radio & Control Rules

- **Radio link:** 2.4 GHz FlySky **FS-i6** transmitter + **FS-iA6B** 6-channel PWM receiver.
- **Receiver-only mode:** No onboard gyro, no flight controller, no telemetry-triggered logic, no FPV, and no programmed/timed/automated payload release sequence.
- **Single-channel pilot-commanded release:** Release servo (`RELEASE-SERVO`) is wired directly to **CH5** and actuated solely by a dedicated 2-position physical switch (e.g., `SWA` or `SWD` with safety cover / deliberate throw).

---

## 2. Channel Assignment, Throws & Failsafe Table

| Channel | Function | Actuator / Unit | Endpoint / Mechanical Throw | Failsafe Setting (Mandatory) | Notes |
|---|---|---|---|---|---|
| **CH1** | Aileron Right | `SERVO-W-R` (MG90S) via 30 cm 22 AWG ext | `±15°` (max mechanical clear `±25°`) | Neutral (`1500 µs`) | Verify right stick right -> right aileron UP |
| **CH2** | Elevator | `TSERVO-L` (MG90S) via Ø2 carbon pushrod | `±20°` (beveled 35°, 0.90 mm gap) | Neutral (`1500 µs`) | Verify pull back -> elevator UP |
| **CH3** | Throttle + 5 V SBEC | Hobbywing Skywalker 40A V2 ESC | `1000–2000 µs` (calibrated) | **0% / `-100%` (MOTOR OFF)** | ESC brake **ON** for belly landing |
| **CH4** | Rudder | `TSERVO-R` (MG90S) via Ø2 carbon pushrod | `±25°` (beveled 35°, 0.90 mm gap) | Neutral (`1500 µs`) | Verify right stick -> rudder RIGHT |
| **CH5** | **Water Release** | `RELEASE-SERVO` (MG90S) on `SERVO-MOUNT` | **LOCK = `-45°`** / **OPEN = `+45°`** (`13.44 mm` travel) | **LOCKED (`-45°`)** | Single pilot-commanded switch; NO delay mix |
| **CH6** | Aileron Left | `SERVO-W-L` (MG90S) via 30 cm 22 AWG ext | `±15°` (dual-aileron mix on Tx, or Y-lead on CH1) | Neutral (`1500 µs`) | Verify left aileron DOWN when right is UP |

> **Failsafe verification procedure (PROP REMOVED):** Bind FS-iA6B, program FS-i6 failsafe with CH3 = `-100%`, CH5 = LOCK (`-45°`), CH1/2/4/6 = neutral. With motor armed (no prop, tape flag on bell) at 20% throttle and CH5 in LOCK, switch off the transmitter. **Confirm within 1 second:** motor stops immediately and CH5 remains firmly locked. Repeat with CH5 toggled to OPEN? No — always verify signal loss during loaded flight NEVER commands CH5 to OPEN!

---

## 3. Power & 5 V / 5 A SBEC Current Budget

| Rail / Load | Normal Cruise | Worst-Case Peak | Limit / Rating | Margin |
|---|---:|---:|---:|---:|
| **Main 3S LiPo (`1000 mAh 30C`)** | `4.7 A` (loaded 14 m/s) | `13.9 A` (9×6E fresh static, `166.4 W`) | `30 A` cont / `210 W` motor / `40 A` ESC | Motor 79%, ESC 35%, Batt 46% |
| **5 V SBEC — FS-iA6B Receiver** | `0.04 A` | `0.04 A` | `5.0 A` continuous (`Skywalker 40A V2`) | — |
| **5 V SBEC — 4× Flight MG90S** | `0.40 A` | `3.00 A` (4× `0.75 A` simultaneous stall) | — | — |
| **5 V SBEC — Release MG90S** | `0.02 A` | `0.75 A` (peak stall at unlatch) | — | — |
| **Total 5 V SBEC Demand** | **`0.46 A`** | **`3.79 A`** *(all 5 servos stalled simultaneously)* | **`5.00 A`** | **`+1.21 A` (`24%` reserve)** |

- **Voltage sag check:** Rev C release servo torque margins are verified down to **`4.8 V`** (`5.46×` worst-case max EV45, `2.73×` at 50% derating). Perform bench test `WT-6` under loaded `4.8 V` supply while cycling flight surfaces simultaneously.

---

## 4. Routing, Polarity & Safety-Pin Operational Protocol

1. **Power leads (`16 AWG`):** Battery (`X = -159..-84`, `Z = -76..-59`) XT60 routes cleanly over the aft-left edge of `TRAY` down to `ESC` (`X = -95..-35`, `Z = -87..-79`). Motor 3.5 mm bullets route forward through the nose tray bay clear of `N1`/`N2` and battery Velcro strap.
2. **Wing servo extensions (`2 × 30 cm 22 AWG`):** Exit wing bottom center sheeting (`WIRE_EXIT` at `X = 130, |Y| = 28`), route forward along top-inner pod corner above bottle to `FS-iA6B` (`X = -80.5..-33.5`, `Z = -76..-61`). Secure connectors with clip or tape and label `L` / `R`.
3. **Tail & Release servo leads:** Route along the right inner longeron corner, secured with hot-glue/zip-ties clear of the bottle top-extraction envelope (`X = -26..230`).
4. **Safety Pin (`P10-SAFETY`) & External RBF Flag (`P10-FLAG`) Protocol:**
   - **Ground / Bench / Filling / Weighing / Inspection:** `P10-SAFETY` **INSTALLED** (external pull ring and `60 × 20 mm` red flag clearly visible outside left fuselage wall `Y = -55 mm`).
   - **Qualifier Round (full retention, NO release):** Confirm CH5 = LOCK **AND** keep `P10-SAFETY` **INSTALLED** through the entire flight (or per organizer inspection rule — pin+flag adds `2.53 g`, already modeled in Qualifier mass `751.88 g`).
   - **Main Round (timed drop after ≥ 30 s):** Complete pre-flight check with CH5 = LOCK; immediately before hand launch, designated crew member pulls external `P10-SAFETY` ring cleanly out of left wall, holds red RBF flag aloft, and calls **"SAFETY PIN OUT — CLEAR"** to pilot.
