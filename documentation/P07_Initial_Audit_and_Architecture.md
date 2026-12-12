# Project 07 – CubeSat LoRa Telemetry Interface Board
## Initial compatibility audit and architecture package (Rev A, 2026-12-11)

Status: **for Dhruv's review. No schematic, no PCB, no manufacturing files have been made.**
This is a new project. Nothing was copied or imported from `<workspace>/CubeSat_Communication_Telemetry_Board`
(the separate Murgas radio project). Projects 03–06 were only read; no file in them was changed.

Evidence used in this package:

| Evidence | Path |
|---|---|
| Read-only audit script (kicad-cli netlist export + pcbnew geometry + EBYTE library dump) | `00_Project/scripts/audit_existing.py` |
| Its full output (pin-by-pin nets, J901 pad coordinates, EBYTE footprint pads) | `05_Documentation/Interface_Control_Document/evidence/audit_evidence.txt` |
| Netlists exported from P03–P06 schematics | `05_Documentation/Interface_Control_Document/evidence/P0x_*_netlist.xml` |
| EBYTE E220 user manual (EN, © 2012–2025, 54 pages, from cdebyte.com) | `02_Datasheets/EBYTE_E220-xxxTxxx_UserManual_EN_2025.pdf` |
| EBYTE official Altium footprint library (from cdebyte.com "Pcb_lib") | `02_Datasheets/EBYTE_E220_PcbLib/` |
| EBYTE official 3D model `E220-xxxT22D(3D).step` (from cdebyte.com "3D files") | `02_Datasheets/EBYTE_E220_3D/` |
| Mechanical drawing (manual §3.3, page 13, rendered at 300 dpi) | `02_Datasheets/E220-900T22D_mechanical_drawing_manual_p13.png` |
| Saved copies of both official product pages (2026-12-11) | `02_Datasheets/*_snapshot_2026-12-11.html` |
| SHA-256 of every archived vendor file | `02_Datasheets/SHA256SUMS.txt` |

Labels used below: **[SPEC]** manufacturer document, **[CALC]** calculated here, **[ASSUME]** assumption to be confirmed,
**[VERIFIED]** read from the actual KiCad files of Projects 03–06.

---

## 1. Existing-project compatibility report

| Project | File inspected | What it means for Project 07 |
|---|---|---|
| P03 PDU | `CubeSat_PDU_KiCad/00_Project/CubeSat_PDU.kicad_sch` (+4 sheets), design report `03_Documentation/CubeSat_PDU_Design_Report.md` | Only **one** 5 V output (J3 PAYLOAD_5V, LM2937 400 mA) and it already feeds the OBC. Two 3.3 V outputs (J4, J5) from an LM1117 (800 mA) are **unused** in the current system. See §2. **No PCB exists** for P03. |
| P04 Magnetometer | `CubeSat_Magnetometer_Interface/00_Project/CubeSat_Magnetometer.kicad_sch` | Connects to the OBC by cable (J2 JST GH 6-pin = OBC J801), powered from OBC SENS_3V3. No direct link to P07. **No PCB / outline exists.** |
| P05 Multi-sensor | `CubeSat_Multi_Sensor_Board/00_Project/CubeSat_Multi_Sensor.kicad_sch` | Cable to OBC (J2 JST GH 15-pin = OBC J802): BME280 + TMP117 on I2C2, BMI088 on SPI3. Powered from OBC SENS_3V3. No direct link to P07. **No PCB / outline exists.** |
| P06 OBC | `CubeSat_OBC_Data_Handling_Board/01_KiCad_Project/CubeSat_OBC.kicad_sch` and `.kicad_pcb` | J901 2×10 2.54 mm header is the P07 data interface (verified §3). The P06 PCB is the **only existing board outline**: 90.17 × 95.89 mm, 4 × M3. |

Connector families in use [VERIFIED]: power = JST XH 2.50 mm 2-pin (B2B-XH-A, pin 1 = supply, pin 2 = GND, same on P03 J1–J5, P04/P05 J1, P06 J101); sensor links = JST GH 1.25 mm; board-to-board = Samtec TSW 2.54 mm header (P06 J901).

Firmware [VERIFIED from P06 docs and memory of the build]: `CubeSat_OBC_Data_Handling_Board/04_Firmware` is an STM32CubeIDE project that compiles (0 errors / 0 warnings) but has **not run on hardware**. LPUART1 (PC1 TX / PC0 RX) is reserved for this board. Radio firmware is kept separate from OBC firmware (P06 decision D6).

P04/P05 sensor interfaces stay on the OBC side; P07 never touches I2C2, SPI3 or CAN.

## 2. Project 03 PDU power interface report

PDU outputs [VERIFIED netlist]:

| PDU conn. | Pin 1 net | Source | Rating [SPEC, P03 report] | Allocation in P03 budget | Actual user today |
|---|---|---|---|---|---|
| J3 PAYLOAD_5V | +5V_MAIN | U1 LM2937IMP-5.0 (SOT-223) | 400 mA (SOT-223 limit), 4.75–5.25 V | 250 mA | **P06 OBC J101** (P06 ICD §7) |
| J4 OBC_3V3 | +3V3_MAIN | U2 LM1117IMP-3.3 | 800 mA, thermally limited | 150 mA | **none** (OBC uses 5 V input, P06 ICD §7) |
| J5 SENSOR_3V3 | +3V3_MAIN | U2 LM1117IMP-3.3 | shared with J4 | 50 mA | **none** (sensors fed by OBC SENS_3V3) |

Pin 2 of every connector is GND. Common protection upstream of both regulators: F1 2 A fuse (0466002.NR), D3 SMAJ10A TVS, Q1 DMP3099L reverse-polarity P-FET. **No per-output current limit or switch** (P03 limitation 6).

Load check for the radio [CALC]:

| Case | Load on U1 (+5V_MAIN, 400 mA) | Result |
|---|---|---|
| OBC worst case as documented by P06 (includes the 100 mA J901 3V3 allowance) | 330 mA | 70 mA left (this is the "~70 mA" figure) |
| + radio TX 110 mA [SPEC] + ~5 mA carrier LEDs [ASSUME] | 445 mA | **exceeds 400 mA – not allowed** |
| OBC worst case without the J901 allowance (P07 takes < 5 mA from 3V3) ≈ 216 mA, + radio 115 mA | ≈ 331 mA | inside 400 mA on paper, but U1 then dissipates ≈ (8.4 − 5.0) V × 0.33 A ≈ 1.1 W ⇒ ≈ +66 °C above board at full battery (RθJA 58.3 °C/W) – **marginal; not a dedicated feed** |

Conclusion: **the PDU has no spare, dedicated 5 V output.** Adding a second JST on +5V_MAIN would not add capacity, because the limit is U1 itself. The only verified PDU output with real headroom is **+3V3_MAIN on J4/J5** (U2 LM1117, 800 mA, currently 0 mA used): radio 115 mA ⇒ U2 dissipation ≈ (8.4 − 3.3) × 0.115 ≈ 0.59 W ⇒ ≈ +36 °C [CALC].
The radio may run from 3.3 V (supply range below), but EBYTE only guarantees full output power at ≥ 3.3 V, and the carrier's protection drops ~0.05–0.15 V. At the EU power level we must use anyway (13 dBm, §4) this margin matters much less. **This is decision DQ-1 (§11).** The carrier design does not depend on the choice: its input accepts 3.3–5.5 V on the same JST XH pinout.

The radio is **never** connected to P06 +5V_EXP (J901 pins 17/18 stay unconnected on P07; they are also dead by default because P06 JP901 is open [VERIFIED]).

## 3. Project 06 J901 connector verification report

J901 part [VERIFIED]: Samtec **TSW-110-07-G-D**, footprint `PinHeader_2x10_P2.54mm_Vertical`, top side, rotation −90°.
Every pin below was read from the P06 netlist and traced to the MCU through the series resistors.

| J901 pin | Net on P06 | MCU pin / series part | Brief said | P07 use |
|---|---|---|---|---|
| 1, 2 | +3V3_MAIN | P06 TPS62162 output | +3V3_MAIN ✔ | logic reference only (M0/M1 jumper high level, LED inverter VCC) < 5 mA |
| 3, 4, 14, 15, 16, 19, 20 | GND | – | GND ✔ (all 7) | all connected to P07 GND |
| 5 | EXP_UART_TX_C | R905 100 Ω → U201 pin 9 **PC1 = LPUART1_TX** (AF8) | EXP_UART_TX ✔ | → radio RXD (pin 3) |
| 6 | EXP_UART_RX_C | R906 100 Ω → U201 pin 8 **PC0 = LPUART1_RX** (AF8) | EXP_UART_RX ✔ | ← radio TXD (pin 4) |
| 7, 8 | SENSOR_SCL / SENSOR_SDA (I2C2) | PB10/PB11 | (not listed) | **not connected** on P07 |
| 9, 10 | CAN_H / CAN_L | TCAN332 | (not listed) | **not connected** (no CAN on P07) |
| 11 | EXP_GPIO1_C | R901 100 Ω → pin 11 **PC3** | GPIO1 ✔ | → radio M0 |
| 12 | EXP_GPIO2_C | R902 100 Ω → pin 41 **PA8** | GPIO2 ✔ | → radio M1 |
| 13 | EXP_GPIO3_C | R903 100 Ω → pin 43 **PA10** | GPIO3 ✔ | ← radio AUX |
| 17, 18 | +5V_EXP | JP901 (open by default) → +5V_IN | +5V_EXP ✔ | **not connected** (rule) |

All the brief's claimed pins are confirmed. Additional facts the brief did not list: pins 7–10 carry I2C2 and CAN (left open on P07), the UART/GPIO lines already have 100 Ω series resistors on the OBC, and +5V_EXP is unpowered unless JP901 is bridged.

Mechanical [VERIFIED, P06 `.kicad_pcb`]: outline 90.17 × 95.89 mm (KiCad reports 90.27 × 95.99 because it includes the 0.1 mm line width). M3 holes (3.2 mm) at (4.00, 4.00), (86.17, 4.00), (4.00, 91.89), (86.17, 91.89) mm from the top-left corner. J901 pad 1 at (64.43, 88.725) mm; odd pins on the row at y = 88.725, even pins at y = 91.265, pins 1→19 running toward −x in 2.54 mm steps (full table in the evidence file). P06 itself marks its mechanics as provisional until a CubeSat structure is chosen.

Mating part: **no mating part is recorded in P06.** Proposed: Samtec **SSW-110-01-G-D** socket strip (SSW is Samtec's standard socket for TSW posts; the TSW-110-07-G-D listing gives 0.23 in mating length). Mated stack height and post engagement **must be checked on the Samtec drawings** before the footprint is fixed (DQ-4). If P07 stacks above the OBC, the socket sits on P07's **bottom** side, so its footprint is mirrored: pin 1 must land over P06 pad 1 at the same (x, y). This mirror is the most likely assembly error and gets its own check in the verification script.

## 4. Radio module datasheet and footprint review (EBYTE E220-900T22D)

Two official EBYTE sources disagree in places; both are archived. The **conservative envelope** is used for design.

| Item | Brief | EN manual 2025 [SPEC] | ebyte.com product page [SPEC] | Design value |
|---|---|---|---|---|
| RF chip | LLCC68 | "SEMTECH RF chip" (LLCC68 not named in this manual) | – | LLCC68 [ASSUME, from product title only] |
| Frequency | 850.125–930.125 MHz | 850–930 MHz; channel = 850.125 MHz + CH × 1 MHz, CH 0–83 | 850.125 / 873.125 typ / 930.125 MHz | **868.125 MHz (CH 18)**, see below |
| Max TX power | 22 dBm | 22 dBm ±1 dB; levels 22/17/13/10 dBm | 21.5–22.5 dBm | **13 dBm setting** (EU) |
| TX current | ~110 mA | 90–110 mA @ 22 dBm | 110 mA | 110 mA (+ margin in calcs) |
| RX current | ~16.8 mA | ≈ 8 mA | 16.8 mA | 16.8 mA (worse value) |
| Sleep | – | ≈ 3 µA | 5 µA | 5 µA |
| Supply | 3.0–5.5 V | 2.6–5.5 V, full power guaranteed ≥ 3.3 V, > 5.5 V destroys module | 2.3–5.5 V, ≥ 3.3 V guarantees power | **3.3–5.5 V** design window, 5 V nominal |
| UART logic | 3.3 V | 3.3 V; 5 V MCU needs level conversion | 3.3 V; "5 V TTL risks burnout" | 3.3 V – OBC is 3.3 V ⇒ **no level shifter** |
| UART default | – | 9600 8N1; config mode fixed 9600 8N1 | – | 9600 8N1 first, faster later |
| Factory default | – | 868.125 MHz, 2.4 kbps, **22 dBm** | 873.125 MHz typ. | **must be reconfigured before any TX** |
| Size | ~21 × 36 mm | 21.0 × 36.0 mm, ±0.2 | – | ✔ |
| Antenna | SMA-K | SMA-K, ≈ 50 Ω | – | ✔ |
| Temp. | – | −40 to +85 °C | −40 to +85 °C | ✔ |
| Packet | – | 200 B max per packet, 400 B buffer | – | frame ≤ 200 B |

Pinout [SPEC, manual §3.3 table, page 13] – the T22D has **no RESET pin** (only the S version does):

| Pin | Name | Dir. | Note from manual |
|---|---|---|---|
| 1 | M0 | in, very weak pull-up | with M1 selects mode, **must not float** |
| 2 | M1 | in, very weak pull-up | **must not float** |
| 3 | RXD | in | 3.3 V UART input ← OBC TX |
| 4 | TXD | out | 3.3 V UART output → OBC RX |
| 5 | AUX | out | low = busy, high = idle. **Do not drive LEDs or pull down**: if held low at power-up the module may enter firmware-upgrade mode |
| 6 | VCC | power | – |
| 7 | GND | power | – |
| 8, 9, 10 | fixing holes | – | mechanical only; no net given ⇒ left unconnected on P07 [ASSUME, DQ-6] |

Modes (M1, M0) [SPEC §5]: 0,0 = mode 0 transmission; 0,1 = mode 1 WOR transmit; 1,0 = mode 2 WOR receive; 1,1 = mode 3 configuration / sleep.

Footprint review – manual drawing vs official EBYTE Altium library (`PE220-400T22D`; the library has no "900T22D" entry, but manual §3.3 states one drawing for 400/900T22D):

| Dimension | Manual drawing | EBYTE PcbLib | Comment |
|---|---|---|---|
| Pins 1–7 pitch | 2.54 | 2.54 | ✔ |
| Pin pad / drill | 1.50 × 2.00 oval / 0.90 | 1.50 × 2.00 / 0.90 | ✔ |
| Fixing pads 8–10 | 1.50 × 2.00 / 0.90 | 1.60 round / 1.00 | differs |
| Row-to-row (pin row ↔ fixing row) | 36.0 − 1.50 − 3.00 = 31.50 | 31.49 | ✔ |
| Fixing row offset from pin 1 (pad 10) | 3.50 − 2.88 = 0.62 | 0.35 | **0.27 mm mismatch** |
| Module edge to pin 1 | 2.88 (pins symmetric: 2.88 + 15.24 + 2.88 = 21.0) | – | ✔ self-consistent |
| SMA | centre 15.6 mm from the pin-1 side edge (bottom view), sticks out 12.5 mm past the antenna-end edge | – | needs board-edge placement |
| Height | 12.8 mm overall (side view), shield 4.20 | – | stack clearance item |

No footprint is drawn yet. The P07 footprint will be generated from these numbers with pad 10 position **held open** until a physical module is measured (DQ-6). Drill 1.0 mm is proposed for all ten holes (0.64 mm square pins have a 0.91 mm diagonal, so 0.90 mm is too tight). The module plugs into 1×7 and 1×3 2.54 mm sockets so it can be removed (BOM).

Regulatory check – Germany/EU [SPEC: Commission Implementing Decision (EU) 2022/180, Annex, read from eur-lex.europa.eu on 2026-12-11]:

| EU band | Range | Limit | Duty cycle | Reachable on E220 1 MHz raster? |
|---|---|---|---|---|
| 47 | 865–868 MHz | 25 mW e.r.p. | 1 % (or LBT+AFA) | yes: CH 15/16/17 = 865.125/866.125/867.125 |
| **48** | **868.0–868.6 MHz** | **25 mW e.r.p.** | **1 % (or LBT+AFA)** | **yes: CH 18 = 868.125 MHz** |
| 50 | 868.7–869.2 MHz | 25 mW e.r.p. | 0.1 % | CH 19 = 869.125 MHz |
| 54 | 869.4–869.65 MHz | 500 mW e.r.p. | 10 % | **no** (869.525 MHz not on raster) |
| 56b | 869.7–870 MHz | 25 mW e.r.p. | 1 % | no |

Germany applies these through a Bundesnetzagentur general assignment for short-range devices; a search on 2026-12-11 indicates the current one is **Vfg. 91/2025** (which replaced Vfg. 133/2019). The German text has **not yet been read** – DQ-3.

Proposed operating point [CALC]: CH 18 = 868.125 MHz, band 48. 25 mW e.r.p. = 14.0 dBm e.r.p. e.r.p. = P_TX + G_ant(dBi) − 2.15 − cable loss. With the 13 dBm setting and an antenna ≤ 3.1 dBi, e.r.p. ≤ 14.0 dBm ✔. The 17 dBm and 22 dBm settings would exceed the limit with any ordinary antenna. Duty cycle ≤ 1 % ⇒ ≤ 36 s of transmission per hour. The E220 LBT feature (AT+LBT) is **not** claimed as EN 300 220 LBT+AFA compliant, so the 1 % limit is applied in OBC firmware. Unknown: the LoRa bandwidth behind the E220 "air rate" setting (not given in the manual); 868.125 MHz ± BW/2 must stay inside 868.0–868.6 MHz, which holds for BW ≤ 250 kHz [ASSUME, DQ-5].

Bench practice: first power-up and configuration with a 50 Ω dummy load or attenuator on the SMA, never transmitting without a load. The E220 FCC certificate (archived) is not an EU RED/CE declaration; **no EU declaration of conformity was found** on the EBYTE pages (DQ-3).

## 5. System block diagram

```
                       PDU (P03)                                   OBC (P06)
          J4 OBC_3V3 or J3 PAYLOAD_5V  (DQ-1)           J901 2x10 TSW-110-07-G-D (top side)
                    │ JST XH 2-pin                         │ 1,2 +3V3_MAIN   5 TX  6 RX  11-13 GPIO1-3
                    ▼                                      │ GND 3,4,14,15,16,19,20   (7-10,17,18 n.c.)
 ┌──────────────────────────────────────────────────────────┼───────────────────────────────────────────┐
 │ P07 CubeSat LoRa Telemetry Interface Board (2-layer)     ▼                                           │
 │                                                   J2 SSW-110-01-G-D (bottom side, mirrored, DQ-4)   │
 │ 01 POWER_INPUT_PROTECTION                                │                                           │
 │  J1 JST XH ─ PTC F1 ─ P-FET Q1 (rev. pol.) ─ TVS D1 ─ +VRADIO ─ bulk C ─ PWR LED                     │
 │                         │                                │                                           │
 │ 02 RADIO_MODULE_INTERFACE        03 OBC_UART_INTERFACE   │                                           │
 │  U1 socket E220-900T22D ◄─RXD── JP2 ◄── EXP_UART_TX (5) ─┤                                           │
 │   VCC ◄── +VRADIO       ──TXD──► JP3 ──► EXP_UART_RX (6) ┤                                           │
 │   M0/M1 ◄── 04 MODE_CONTROL_STATUS: 10k pull-downs + jumper/OBC GPIO1, GPIO2 (11, 12)                │
 │   AUX ───► GPIO3 (13) + high-Z inverter ─► ACT LED (+3V3 from J901 pins 1,2)                         │
 │   SMA-K ──► 05 ANTENNA_INTERFACE: module SMA at board edge, 50 Ω antenna / dummy load, no RF on PCB  │
 │ 06 TEST_AND_DEBUG: TP +VRADIO, GND, TXD, RXD, AUX, M0, M1; J3 1x7 service header (USB-UART, manual   │
 │                    upgrade pin set M1 M0 AUX TXD RXD VCC GND)                                        │
 └──────────────────────────────────────────────────────────────────────────────────────────────────────┘
                    ║ 868.125 MHz LoRa, ≤ 13 dBm conducted, ≤ 1 % duty
              Ground station: second E220-900T22D + USB-UART + PC
```

## 6. Power architecture

```
J1 (JST XH B2B-XH-A, pin1 VIN / pin2 GND)
  → F1 resettable PTC (hold ≈ 0.25–0.35 A, value from §9 calc)
  → Q1 P-MOSFET reverse-polarity (DMP3099L, same part as P03 Q1 and P06 Q101, datasheet already verified there)
  → D1 TVS to GND (stand-off ≥ 5.5 V class so a 5.25 V rail does not sit above stand-off; part chosen in calc)
  → +VRADIO: 47 µF bulk + 10 µF + 100 nF at the module VCC pin
  → E220 VCC (pin 6), green power LED (~1 mA)
+3V3_MAIN from J901 pins 1/2 (OBC side, ≤ 5 mA): M0/M1 jumper high level, AUX inverter supply, ACT LED.
GND: J1 pin 2, all 7 J901 GND pins, module pin 7, L2 plane – one common ground (OBC and PDU already share GND).
```

Input window 3.3–5.5 V [SPEC module limits], so one design serves DQ-1 options A, B and C. No regulator on P07: the module regulates internally, and adding one would only add heat and dropout. Nothing connects to +5V_EXP.

## 7. UART and GPIO interface mapping

| Function | STM32 (P06) | J901 pin | P07 path | E220 pin | Default without OBC drive |
|---|---|---|---|---|---|
| OBC → radio data | PC1 LPUART1_TX (+R905 100 Ω) | 5 | shunt JP2 → TP_RXD | 3 RXD | – |
| radio → OBC data | PC0 LPUART1_RX (+R906 100 Ω) | 6 | shunt JP3 → TP_TXD | 4 TXD | – |
| Mode bit M0 | PC3 GPIO (EXP_GPIO1) | 11 | shunt/0 Ω, 10 k pull-down, TP, header | 1 M0 | **0** |
| Mode bit M1 | PA8 GPIO (EXP_GPIO2) | 12 | shunt/0 Ω, 10 k pull-down, TP, header | 2 M1 | **0** |
| Busy/idle status | PA10 GPIO input (EXP_GPIO3) | 13 | direct + high-Z inverter → ACT LED, TP | 5 AUX | module output |
| Not used | PB10/PB11, CAN_H/L, +5V_EXP | 7–10, 17, 18 | no connection (pads only) | – | – |

Notes:
- Crossed UART exactly as required (OBC TX → radio RXD, radio TXD → OBC RX). Both sides are 3.3 V CMOS, so **no level shifter**.
- Pulling M0/M1 **down** makes the power-up default mode 0 (normal). Mode 0 only transmits when the OBC sends UART data, so the radio is silent while the OBC is off. The alternative, pull-ups to mode 3, needs a 3.3 V source that exists only while the OBC runs, so it is not proposed. Choice to confirm: DQ-2.
- No pull-down on AUX: the manual warns a low AUX at power-up can force upgrade mode. The LED is driven through a CMOS inverter with Ioff (partial power-down) input, e.g. a 74LVC1G04 [ASSUME: part datasheet to be downloaded and checked].
- Removing shunts JP2/JP3 isolates the OBC so a USB-UART on the service header can configure the module (9600 8N1, mode 3) without fighting the OBC.
- STM32 GPIOs reset to analog/high-Z, so during OBC reset the pull-downs define M0/M1 ✔.

## 8. Preliminary BOM (no part is final until its datasheet is in `02_Datasheets` and checked)

| Ref | Qty | Function | Candidate | Status |
|---|---|---|---|---|
| U1 | 1 | LoRa UART module | EBYTE E220-900T22D | datasheet archived ✔ |
| J1 | 1 | Power input | JST B2B-XH-A (mate XHP-2) – same family as P03/P06 | reuse, datasheet to copy |
| J2 | 1 | OBC J901 mate | Samtec SSW-110-01-G-D (bottom) | **verify mating/stack (DQ-4)** |
| J4, J5 | 1+1 | Module sockets 1×7 + 1×3, 2.54 mm | Samtec SSW-107-01-G-S, SSW-103-01-G-S [ASSUME] | verify |
| J3 | 1 | Service header 1×7 (M1 M0 AUX TXD RXD VCC GND) | Samtec TSW-107-07-G-S | reuse family |
| JP2, JP3 (+ M0/M1 select) | 2–4 | UART/mode isolation shunts | 2.54 mm 2-pin + shunt (as P06 JP601) | reuse |
| F1 | 1 | PTC fuse | Bourns MF-MSMF series, hold 0.25–0.35 A | calc then verify |
| Q1 | 1 | Reverse-polarity P-FET | Diodes DMP3099L-7 | verified in P03/P06 |
| D1 | 1 | TVS | SMAJ-series (stand-off ≥ 5.5 V) | calc then verify |
| D2, D3 | 2 | PWR / ACT LED | Kingbright APT2012SGC (as P03/P06) | verified in P03 |
| U2 | 1 | AUX LED inverter | 74LVC1G04 (Nexperia or TI) | datasheet needed |
| C | ~6 | 47 µF bulk, 10 µF, 2 × 100 nF, inverter 100 nF | X5R/X7R ceramics | calc |
| R | ~6 | 2 × 10 k pull-down, LED resistors, 0 Ω links | 0603 | calc |
| TP1–TP7 | 7 | +VRADIO, GND, TXD, RXD, AUX, M0, M1 | TestPoint_Pad_D1.5mm (as P03) | reuse |
| H1–H4 | 4 | M3 holes | at P06 positions (DQ-7) | – |
| – | 1 | Antenna | 868 MHz SMA-male antenna, gain ≤ 3 dBi, or 50 Ω dummy load / attenuator for bench | user choice |

## 9. Engineering calculation plan (to be done in `03_Engineering_Calculations/` before the schematic is frozen)

| # | Calculation | Inputs (label) | Method / output | Folder |
|---|---|---|---|---|
| 1 | Radio power budget | TX 110 mA, RX 16.8 mA, sleep 5 µA [SPEC]; 3.3 / 5.0 V | power per mode, board total incl. LEDs and inverter | Power_Budget |
| 2 | Peak and average current | duty ≤ 1 % [SPEC EU]; RX rest of time [ASSUME] | I_avg = 0.01·110 + 0.99·16.8 ≈ 17.7 mA (+ LEDs) [CALC preliminary]; peak 110 mA + inrush | Power_Budget |
| 3 | PDU load compatibility | P03 U1/U2 ratings, P06 load [VERIFIED] | per DQ-1 option: load, margin, regulator dissipation & ΔT (§2 table) | Power_Budget |
| 4 | Connector current | JST XH 3 A, Samtec TSW/SSW per-pin rating [SPEC to fetch] | margin of J1 and J2 GND/3V3 pins | Protection |
| 5 | Fuse | I_peak, temperature derating at 60/85 °C [SPEC Bourns] | hold > 1.25 × peak at 60 °C; trip < supply/PDU limit | Protection |
| 6 | Reverse polarity | DMP3099L R_DS(on), V_GS at 3.3 V and 5 V [SPEC] | voltage drop, P_loss, gate drive margin at 3.3 V | Protection |
| 7 | Decoupling | 110 mA step, harness L [ASSUME ≈ 0.5 µH], allowed droop 100 mV | C_bulk = I·Δt/ΔV, ESR target | Power_Budget |
| 8 | Voltage drop | harness length/AWG [ASSUME], PTC R, FET R | V at module pin, worst case 3.3 V option must stay ≥ 3.0 V | Power_Budget |
| 9 | Thermal | module 0.55 W at 5 V TX; PTC, FET, PDU regulator | ΔT, especially PDU U1/U2 | Power_Budget |
| 10 | UART compatibility | STM32L476 V_OH/V_OL/V_IH/V_IL [SPEC DS10198]; E220 "3.3 V" only | margins; flag missing E220 V_IH/V_IL | UART_Interface |
| 11 | Telemetry data rate | frame size (§10a), air rate, 1 % duty | e.g. 68 B ≈ 0.23 s raw at 2.4 kbit/s ⇒ ≈ 120 frames/h max, about one every 30 s [CALC, LoRa overhead ASSUME; measure with AUX] | UART_Interface |
| 12 | Antenna / RF | 13 dBm, antenna gain, cable loss, e.r.p. ≤ 14 dBm; 50 Ω, SMA-K; link budget with −126 dBm sensitivity [SPEC] | e.r.p. table, free-space range estimate (bench only) | RF_Analysis |

### 10a. Telemetry frame concept (OBC firmware; the radio just carries bytes)

| Field | Size | Content |
|---|---|---|
| Sync | 2 B | fixed pattern, e.g. 0xEB90 (value to confirm) |
| Spacecraft ID | 1 B | assigned by Dhruv (DQ-8) |
| Packet type | 1 B | e.g. housekeeping / sensor / event (codes to define) |
| Sequence | 2 B | wraps at 65535 |
| Timestamp | 4 B | seconds from P06 MCP7940N RTC |
| Payload length | 1 B | ≤ 187 so the whole frame ≤ 200 B (E220 packet limit) |
| Payload | n B | P04 MMC5983MA X/Y/Z; P05 BME280 T/P/H, BMI088 accel + gyro, TMP117 T; P06 status (VIN_SENSE, uptime, reset cause, error flags, SD state) – about 55 B |
| CRC | 2 B | CRC-16/CCITT-FALSE over all previous fields |

Telecommand path: ground E220 → air → P07 E220 TXD → LPUART1 RX (PC0) → OBC frame parser (sync, length, CRC, spacecraft ID, sequence check) → command dispatcher → acknowledgement frame. **No command codes are defined here**; the command list is Dhruv's decision. Nothing has been tested on hardware.

### 10b. Proposed hierarchical schematic plan (structure kept as briefed – no reason found to change it)

| Sheet | Content | Hierarchical pins to root |
|---|---|---|
| 00_ROOT | sheet symbols, block diagram, title block, net summary, DQ references | – |
| 01_POWER_INPUT_PROTECTION | J1, F1, Q1, D1, bulk C, PWR LED, TP_VRADIO, TP_GND | +VRADIO, GND |
| 02_RADIO_MODULE_INTERFACE | U1 E220 (sockets J4/J5), local 10 µF + 100 nF at pin 6, fixing pads 8–10 | RADIO_RXD, RADIO_TXD, RADIO_M0, RADIO_M1, RADIO_AUX, +VRADIO |
| 03_OBC_UART_INTERFACE | J2 (J901 mate, every pin drawn with its own symbol, 7–10/17/18 no-connect flags), JP2/JP3 | EXP_UART_TX, EXP_UART_RX, EXP_GPIO1–3, +3V3_OBC |
| 04_MODE_CONTROL_STATUS | M0/M1 10 k pull-downs, OBC/jumper select, U2 inverter + ACT LED | RADIO_M0/M1/AUX, EXP_GPIO1–3, +3V3_OBC |
| 05_ANTENNA_INTERFACE | documentation sheet: SMA-K on module, 50 Ω, keep-out, regulatory settings; no RF parts | – |
| 06_TEST_AND_DEBUG | J3 service header, TP_TXD/RXD/AUX/M0/M1 | RADIO_* |

Generated by script (as in P03–P06) with ERC + netlist verification, including an automated check of J2 against the P06 J901 netlist and of the module pins against manual §3.3.

## 11. Open questions and unresolved risks

| ID | Question / risk | Recommendation |
|---|---|---|
| **DQ-1** | **Radio power source.** The PDU has no spare dedicated 5 V. Options: **A** PDU J4 +3V3_MAIN (dedicated, unused, 800 mA LDO; radio at ~3.2 V at the module, power guaranteed only ≥ 3.3 V); **B** share PDU J3 +5V_MAIN with the OBC (≈ 331 mA of 400 mA only if the OBC J901 3V3 allowance is dropped; U1 ≈ 1.1 W); **C** current-limited bench 5 V for the demonstrator, plus a later P03 revision with a second 5 V regulator. | **C for the bench build, A as the integrated-system feed.** The board input takes 3.3–5.5 V, so the hardware is the same. A P03 change is a separate task. |
| DQ-2 | M0/M1 default | 10 k pull-downs (mode 0), OBC GPIO1/2 control via shunts, manual mode-3 jumper for configuration |
| DQ-3 | German rules: read Vfg. 91/2025 text; EU RED/CE status of the E220 (only FCC found) | I can fetch and file the BNetzA text next; module CE status asked of EBYTE |
| DQ-4 | J901 mate and stack height (SSW-110-01-G-D vs elevated socket) and mirrored pin 1 | confirm from Samtec drawings before footprint |
| DQ-5 | LoRa bandwidth/SF behind the E220 air-rate setting (not in manual) | measure occupied BW with SDR/spectrum analyser, or ask EBYTE |
| DQ-6 | Fixing-pin row offset (manual 0.62 mm vs library 0.35 mm) and whether pins 8–10 are real pins or plated holes | measure a real module with calipers before PCB |
| DQ-7 | Board outline: reuse P06 90.17 × 95.89 mm and its 4 M3 holes (only existing reference), SMA overhanging one edge by ~12.5 mm, 12.8 mm tall module | accept as provisional like P06 |
| DQ-8 | Spacecraft ID, sync word, packet type codes, command list | Dhruv defines |
| R-1 | Two EBYTE documents disagree (RX 8 vs 16.8 mA, supply min 2.3/2.6 V, default 868.125 vs 873.125 MHz) | design to worst case; measure |
| R-2 | Factory default 22 dBm exceeds the EU 25 mW e.r.p. limit | configure 13 dBm / CH 18 with a dummy load before connecting any antenna |
| R-3 | E220 input thresholds (V_IH/V_IL) not published | 3.3 V ↔ 3.3 V assumed compatible; scope check at bring-up |
| R-4 | Radio powered while OBC is off: radio TXD idles high into PC0 (FT pin, 100 Ω) | acceptable for FT pins; documented; both boards share the PDU in options A/B |
| R-5 | Not flight hardware: COTS module, no radiation data, SRD band is not a satellite allocation (space use needs ITU/BNetzA filings) | stated in every report; bench demonstrator only |

## 12. Proposed milestones

| # | Milestone | Exit criterion |
|---|---|---|
| M0 | This audit package | **Dhruv's review and decisions DQ-1…DQ-8** ← we are here |
| M1 | Calculations 1–12 + datasheets for every new part (fuse, TVS, inverter, sockets) | all values traced to a datasheet in `02_Datasheets` |
| M2 | Custom symbol/footprint for E220-900T22D in `01_KiCad_Project/Libraries` (project-relative) + J2 mirrored mate footprint | scripted pad check vs manual and PcbLib; J2 vs P06 J901 check |
| M3 | Hierarchical schematic (7 sheets), ERC 0/0, netlist verification, PDF | review by Dhruv |
| M4 | PCB placement (2-layer, L2 GND, outline/holes per DQ-7), DRC, 3D check with EBYTE STEP | review before routing |
| M5 | Routing, DRC 0, exports (only after approval; no ordering) | review |
| M6 | Firmware integration notes: LPUART1 driver, mode control, frame encoder/decoder, duty-cycle limiter (in OBC FW, separate radio module) | builds, not hardware-tested |
| M7 | Bench test plan (dummy load, current measurement, loopback with second E220), final report, GitHub release prepared (published only with approval) | – |
