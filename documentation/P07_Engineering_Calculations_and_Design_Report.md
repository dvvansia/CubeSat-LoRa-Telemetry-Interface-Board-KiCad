# Project 07 – CubeSat LoRa Telemetry Interface Board
## Engineering calculations and design report, rev 0.1 (2026-12-11)

Educational bench design. **Not flight qualified, not RF tested.** No ERP, spurious-emission or conformity measurement has
been made. Labels used: **[SPEC]** manufacturer document in `02_Datasheets/`, **[VERIFIED]** read from the Project 03/06
KiCad files (Projects 03–06 opened read-only, nothing modified), **[CALC]** computed (`03_Engineering_Calculations/calc_p07.py`
→ `Power_Budget/Power_Budget.xlsx`), **[ASSUME]** to be confirmed on the bench.

### Documents
| Topic | File |
|---|---|
| Decisions ED-01…ED-12, open questions | `00_Project/Engineering_Decision_Log.md` |
| Power budget (live formulas) | `03_Engineering_Calculations/Power_Budget/Power_Budget.xlsx` |
| Power architecture | `05_Documentation/Architecture/Power_Architecture.md` |
| UART | `03_Engineering_Calculations/UART_Interface/UART_Interface.md` |
| Mode control | `05_Documentation/Architecture/Mode_Control.md` |
| RF / ERP / link budget | `03_Engineering_Calculations/RF_Analysis/RF_Link_Budget.md` |
| German / EU regulatory limits | `05_Documentation/Interface_Control_Document/Regulatory_Operating_Constraints.md` |
| Component selection, BOM | `05_Documentation/Component_Selection.md`, `06_Exports/CubeSat_LoRa_Telemetry_BOM.csv` |
| Schematic PDF, ERC | `05_Documentation/Schematics/` |
| PCB plots, 3D render, DRC | `05_Documentation/PCB_Layout/` |
| KiCad project | `01_KiCad_Project/CubeSat_LoRa_Telemetry.kicad_pro` (+ `Libraries/P07_LoRa`) |
| Generators / checks | `00_Project/scripts/` (gen_lib_p07, gen_p07, verify_nets_p07, build_pcb_p07, build_sch.sh) |

## 1. Key calculations

### 1.1 Power [CALC]
| Quantity | Result | Basis |
|---|---|---|
| TX current (13 dBm setting) | **110 mA design value** | EBYTE gives only 90–110 mA at 22 dBm and says current is not proportional to power → max used, not scaled |
| RX / idle | 16.8 mA | worse of two EBYTE values (8 / 16.8 mA) |
| Sleep | 5 µA (+ PWR LED 1–3 mA) | [SPEC] |
| Board peak | 112.8 mA at 5 V (0.564 W); 110.9 mA at 3.3 V | + LED |
| Average at 1 % TX duty | 20.5 mA / 0.103 W at 5 V | |
| Bench supply limit | ≥ 1.3 × peak = 0.147 A → set **0.20 A**, OVP ≤ 5.5 V | EBYTE ≥ 30 % margin |
| PDU 3.3 V (LM1117, 800 mA) | 13.9 % loaded; +0.56 W in U2 → +34.5 °C | J4/J5 unused today [VERIFIED] |
| Worst module voltage, PDU feed | 3.168 V − 0.111 A × 0.818 Ω = **3.08 V** (≥ 3.0 V, < 3.3 V full-power spec → test gate) | PTC 0.45 Ω max, FET 0.15 Ω, harness 0.10 Ω, PCB 0.118 Ω |
| Worst module voltage, 5 V bench | 4.66 V (4.91 V at 5.00 V) | |
| Track 0.5 mm / 1 oz | 1.45 A at 10 °C rise (13 × peak) | IPC-2221 |
| Bulk droop | 47 mV with C1 47 µF (50 % DC-bias derating) | 10 µs source response [ASSUME] |
| Input L–C | f0 46 kHz, Q ≤ 0.70 – damped | harness 0.5 µH [ASSUME] |

### 1.2 UART
3.3 V CMOS both sides; OBC LPUART1 PC1 (TX) / PC0 (RX) via P06 100 Ω + P07 100 Ω; 9600 8N1 default (mode-3
configuration always 9600 8N1). 200 Ω × 50 pF = 10 ns ≪ 104 µs bit time. AUX → PA10 input.

### 1.3 Mode control
4.7 kΩ pull-downs (changed from the provisional 10 kΩ, ED-04): EBYTE states only "very weak pull-up", no value or
thresholds; 4.7 kΩ keeps the pin ≤ 0.3 × VDD for any internal pull-up ≥ 11 kΩ (10 kΩ only for ≥ 23 kΩ). Forced-high
load 0.64 mA per pin. **Verify on the bench** by measuring M0/M1 with the jumper open (expect < 0.3 V).

### 1.4 RF and regulatory
868.125 MHz = CH 18; 13 dBm ± 1 dB setting. ERP limit 25 mW = 13.98 dBm (Vfg. 91/2025 band 48). Worst case with a
2.0 dBi antenna 13.85 dBm (24.3 mW) – compliant by 0.13 dB; a 2.15 dBi dipole without loss is 14.0 dBm – not compliant →
measure conducted power first. Duty cycle 1 % → 36 s/h; worst-case ToA 0.411 s per 68 B frame (SF9/BW125) → ≤ 70 TM frames
per hour plus 43 ACKs; ground station has its own 36 s. Link budget 143.3 dB (≈ 127 km LOS, theoretical only).

## 2. Power architecture
```
Bench 5.0 V, 0.20 A limit  ─┐
PDU J4 3.3 V (after tests) ─┴─ J1 ─ F1 MF-MSMF075/16X ─┬─ Q1 DMG2301L (reverse block) ─ +VRADIO ─┬─ U1 E220 VCC
                                                       D1 SMAJ6.0A       Z1 5V6 / R1 100k        ├─ C1 47 µF, C2 10 µF, C3 100 nF
                                                                                                 └─ D2 PWR LED (R7 1 k)
P06 J901-1/2 +3V3 ─ D3a ─┐
J3-7 3V3_EXT ───── D3b ─┴─ LOGIC_3V3 (~3.0 V, < 5 mA) → JP1/JP2 "HIGH", U2 inverter, D4 ACT LED
P06 J901-17/18 +5V_EXP: not connected (ED-01)
```

## 3. UART / signal table
| P06 J901 / P07 J2 pin | P06 net (MCU pin) | P07 path | E220 pin |
|---|---|---|---|
| 1, 2 | +3V3_MAIN | +3V3_OBC → D3 → LOGIC_3V3 (logic only, not radio power) | – |
| 3, 4, 14, 15, 16, 19, 20 | GND | GND pours | 7 GND |
| 5 | EXP_UART_TX (PC1 LPUART1_TX, R905) | J4 1–2 → RADIO_RXD → R3 100 Ω | 3 RXD |
| 6 | EXP_UART_RX (PC0 LPUART1_RX, R906) | J4 3–4 ← RADIO_TXD ← R2 100 Ω | 4 TXD |
| 7, 8 / 9, 10 | SENSOR I2C / CAN | not connected | – |
| 11 | EXP_GPIO1 (PC3, R901) | JP1 1–2 → RADIO_M0 (R4 4.7 k ↓) | 1 M0 |
| 12 | EXP_GPIO2 (PA8, R902) | JP2 1–2 → RADIO_M1 (R5 4.7 k ↓) | 2 M1 |
| 13 | EXP_GPIO3 (PA10, R903) | J4 5–6 ← RADIO_AUX | 5 AUX |
| 17, 18 | +5V_EXP | **not connected** | – |

## 4. Mode table
| M1 | M0 | Mode (manual §5) | How on P07 |
|---|---|---|---|
| 0 | 0 | 0 – transmission (**default**) | no shunts on JP1/JP2 (pull-downs) or OBC GPIOs LOW |
| 0 | 1 | 1 – WOR transmit | JP1 2–3 or PC3 HIGH |
| 1 | 0 | 2 – WOR receive | JP2 2–3 or PA8 HIGH |
| 1 | 1 | 3 – sleep / configuration, 9600 8N1 | both HIGH (configure CH 18, 13 dBm here) |
Each 1×3 header has the OBC GPIO and LOGIC_3V3 on opposite pins, so they can never be shorted; no state floats.

## 5. Schematic hierarchy (KiCad 9, 7 sheets)
| Sheet | Content |
|---|---|
| 00 ROOT | sheet symbols, architecture and signal summary |
| 01 POWER_INPUT_PROTECTION | J1, F1, D1, Q1, R1, Z1, C1, R7, D2, TP1–TP3, PWR_FLAGs |
| 02 RADIO_MODULE_INTERFACE | U1 E220-900T22D, R2, R3, C2, C3 |
| 03 OBC_UART_INTERFACE | J2 (all 20 pins drawn, NC on 7–10, 17, 18), C4, J4 link header |
| 04 MODE_CONTROL_STATUS | JP1, JP2, R4, R5, D3, C5, U2, C6, R8, R6, D4 |
| 05 ANTENNA_INTERFACE | documentation only (RF path is inside U1) |
| 06 TEST_AND_DEBUG | J3 service header, TP4–TP8, H1–H4 |

**Verification:** ERC 0 errors / 0 warnings. `verify_nets_p07.py` compares 108 pins with a hand-written map (E220
manual pin table, P06 J901 netlist, SOT-23/SMA datasheet pinouts) and checks every symbol pin against its footprint pads:
0 problems. No +5V_EXP net exists on P07.

## 6. PCB (rev 0.1 layout)
| Item | Value |
|---|---|
| Outline | 90.17 × 95.89 mm, 2 layers, 1.6 mm, 1 oz [same as P06, VERIFIED] |
| Mounting | M3 (3.2 mm NPTH) at (4.00, 4.00), (86.17, 4.00), (4.00, 91.89), (86.17, 91.89) – script-checked against P06 |
| J2 | 2×10 pads at the exact P06 J901 pad coordinates (pad 1 at 64.43/88.725, −90°) – script-checked |
| U1 | top edge, body x 34.5–55.5 mm, y 0–36 mm; SMA overhangs ≈ 12.5 mm; rule area (no tracks / vias, GND pour allowed) over the module except the pin-row strip |
| Copper | GND pour on both layers, 138 GND stitching vias (6 mm grid), power nets 0.5 mm, signals 0.25 mm |
| Routing | Freerouting CLI; all nets routed |
| DRC | **0 violations, 0 unconnected, 0 schematic-parity issues** (`05_Documentation/PCB_Layout/DRC_report.rpt`) |
| Not done | Gerber / drill / pick-and-place files (not requested; no fabrication or ordering without approval) |

## 7. Component recommendations
See `Component_Selection.md`. Main choices: E220-900T22D in Samtec SSW sockets; MF-MSMF075/16X PTC (low R so the PDU
3.3 V feed stays ≥ 3.0 V); SMAJ6.0A (6.0 V stand-off, above 5.5 V max input); DMG2301L (specified at −2.5 V VGS, works
from 3.0 V) with BZT52C5V6 gate clamp; BAT54C diode-OR; SN74LVC1G04 to keep the LED load off AUX; Samtec TSW headers.
Preliminary BOM: 37 placed parts + 2 sockets + shunts (`06_Exports/CubeSat_LoRa_Telemetry_BOM.csv`).

## 8. Risks and open items
| ID | Risk / open item | Mitigation |
|---|---|---|
| R-1 | EBYTE documents disagree (RX 8 / 16.8 mA, supply min 2.3 / 2.6 V) | worst case used; measure |
| R-2 | Factory default 22 dBm (158 mW) | configure 13 dBm / CH 18 in mode 3 into a dummy load before any antenna |
| R-3 | E220 VIH/VIL and internal pull-up values unpublished | 4.7 kΩ pull-downs; measure pin voltages; scope UART at bring-up |
| R-4 | Radio powered with OBC off: TXD idles high into PC0 | FT pin + 200 Ω limits current |
| R-5 | COTS module, SRD band is not a satellite allocation | bench demonstrator only |
| R-6 | TVS clamp 10.3 V > module 5.5 V abs. max | bench OVP ≤ 5.5 V; D1 is ESD / hot-plug only |
| R-7 | No EU Declaration of Conformity found for E220 (FuAG / Vfg. note 2) | request from EBYTE (DQ-9); conducted tests only until then |
| R-8 | LoRa bandwidth behind "2.4 kbps" unknown; 500 kHz at 868.125 MHz crosses into band 47 | measure occupied BW (DQ-5); adjust BW or channel |
| R-9 | Fixing pins 8–10: 0.27 mm discrepancy manual vs library | midpoint + 1.3 mm drill; check a physical module before fabrication (DQ-10) |
| R-10 | Stacking: module + socket ≈ 23 mm tall; SSW stack gap ≈ 11 mm vs OBC part heights unchecked | bench uses IDC ribbon; P07 as top board (DQ-7) |
| R-11 | PDU 3.3 V feed leaves the module at ≈ 3.08 V worst case, below EBYTE's 3.3 V full-power condition | 3.3 V test gate before approval (ED-01) |
| R-12 | AUX pull-up R8 may back-power the unpowered module slightly | fit R8 as DNP if observed |

## 9. How the board works
The bench supply (later the PDU 3.3 V output) enters at J1, passes the resettable fuse, TVS and reverse-blocking P-FET
and becomes +VRADIO, which feeds only the E220 module and the power LED. The OBC (Project 06) connects through J2 – a
pin-for-pin image of its J901 header – and talks to the module over LPUART1 through the J4 link shunts. Two OBC GPIOs
select the module's mode through the JP1/JP2 headers; with no shunt the 4.7 kΩ pull-downs hold the module in normal
transmission mode. AUX goes back to the OBC and, through an inverter, lights the ACT LED while the module is busy.
The OBC's 3.3 V (or the service adapter's) supplies only the small logic net. Firmware on the OBC must enforce the 1 %
duty cycle; the radio itself does not.
