# Component Selection and Preliminary BOM – Project 07

Status: **preliminary** (for review, nothing ordered). "Datasheet" = file archived in `02_Datasheets/`.
Generic passives are given as a candidate MPN of the right size/rating; any equivalent of the same value, tolerance,
voltage, dielectric and package is acceptable. Ratings quoted are from the archived datasheets; candidates without an
archived datasheet are marked *(confirm at ordering)*.

## 1. Bill of materials

| Ref | Qty | Function | Value / rating | Package (KiCad footprint) | Manufacturer / MPN | Datasheet |
|---|---|---|---|---|---|---|
| U1 | 1 | LoRa UART radio module | E220-900T22D, 850–930 MHz, 22 dBm max, set to 13 dBm | 7 + 3 pins 2.54 mm DIP (project lib `P07_RF:EBYTE_E220-900T22D`) | EBYTE E220-900T22D | E220 user manual EN 2025, PcbLib, STEP |
| XU1a | 1 | Socket for U1 pins 1–7 | 1×7, 2.54 mm, gold | – (assembly item) | Samtec SSW-107-01-G-S | Samtec_SSW_catalog / drawing |
| XU1b | 1 | Socket for U1 fixing pins 8–10 | 1×3, 2.54 mm | – (assembly item) | Samtec SSW-103-01-G-S | idem |
| J1 | 1 | Power input 3.0–5.5 V | 2-pin 2.50 mm, 3 A/contact | `Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical` | JST B2B-XH-A | JST_XH_Connector |
| J2 | 1 | OBC expansion link (P06 J901 mate) | 2×10 2.54 mm | `Connector_PinHeader_2.54mm:PinHeader_2x10_P2.54mm_Vertical` | Samtec TSW-110-07-G-D (bench, with 2×10 IDC ribbon) – stack option SSW-110-01-G-D on the bottom side | Samtec TSW/SSW |
| J3 | 1 | Service / USB-UART header | 1×7 2.54 mm | `PinHeader_1x07_P2.54mm_Vertical` | Samtec TSW-107-07-G-S | Samtec TSW |
| J4 | 1 | UART/AUX link header | 2×3 2.54 mm | `PinHeader_2x03_P2.54mm_Vertical` | Samtec TSW-103-07-G-D | Samtec TSW |
| JP1, JP2 | 2 | M0 / M1 source select | 1×3 2.54 mm | `PinHeader_1x03_P2.54mm_Vertical` | Samtec TSW-103-07-G-S | Samtec TSW |
| – | 5 | Jumper shunts (J4 ×3, JP1, JP2 – fitted only when used) | 2.54 mm | – | Samtec SNT-100-BK-G *(confirm at ordering)* | – |
| F1 | 1 | Resettable fuse | Ihold 0.75 A, Itrip 1.5 A, 16 V | `Fuse:Fuse_1812_4532Metric` | Bourns MF-MSMF075/16X | Bourns_MF-MSMF |
| D1 | 1 | Input TVS | 6.0 V stand-off, VC 10.3 V | `Diode_SMD:D_SMA` | Littelfuse SMAJ6.0A | Littelfuse_SMAJ_Series |
| Q1 | 1 | Reverse-polarity P-MOSFET | −20 V, 150 mΩ @ −2.5 V | `Package_TO_SOT_SMD:SOT-23` | Diodes DMG2301L-7 | Diodes_DMG2301L |
| Z1 | 1 | Gate clamp | 5.6 V zener | `Diode_SMD:D_SOD-123` | Diodes BZT52C5V6-7-F | Diodes_BZT52C |
| D3 | 1 | Logic-supply diode-OR | dual Schottky, common cathode | `Package_TO_SOT_SMD:SOT-23` | Diodes BAT54C-7-F | Diodes_BAT54 |
| U2 | 1 | AUX buffer / LED driver | single inverter, 1.65–5.5 V | `Package_TO_SOT_SMD:SOT-23-5` | TI SN74LVC1G04DBVR | TI_SN74LVC1G04 |
| D2 | 1 | PWR LED (green) | | `LED_SMD:LED_0805_2012Metric` | Kingbright APT2012SGC | Kingbright_APT2012SGC |
| D4 | 1 | ACT LED (green) | | idem | Kingbright APT2012SGC | idem |
| C1 | 1 | Input bulk | 47 µF 10 V X5R | `Capacitor_SMD:C_1210_3225Metric` | Murata GRM32ER61A476KE20L *(confirm at ordering)* | – |
| C2 | 1 | Module local decoupling | 10 µF 16 V X7R | `Capacitor_SMD:C_1206_3216Metric` | Murata GRM31CR71C106KA12L *(confirm)* | – |
| C3 | 1 | Module HF decoupling | 100 nF 50 V X7R | `Capacitor_SMD:C_0603_1608Metric` | Murata GRM188R71H104KA93D *(confirm)* | – |
| C4 | 1 | +3V3_OBC decoupling at J2 | 100 nF 50 V X7R | 0603 | idem | – |
| C5 | 1 | LOGIC_3V3 bulk | 1 µF 16 V X7R | 0603 | Murata GRM188R71C105KA12D *(confirm)* | – |
| C6 | 1 | U2 decoupling | 100 nF 50 V X7R | 0603 | idem C3 | – |
| R1 | 1 | Q1 gate pull-down | 100 kΩ 1 % | `Resistor_SMD:R_0603_1608Metric` | Yageo RC0603FR-07100KL | – |
| R2, R3 | 2 | UART series (module TXD, RXD) | 100 Ω 1 % | 0603 | Yageo RC0603FR-07100RL | – |
| R4, R5 | 2 | M0 / M1 pull-down | 4.7 kΩ 1 % | 0603 | Yageo RC0603FR-074K7L | – |
| R6 | 1 | ACT LED | 330 Ω 1 % | 0603 | Yageo RC0603FR-07330RL | – |
| R7 | 1 | PWR LED | 1 kΩ 1 % | 0603 | Yageo RC0603FR-071KL | – |
| R8 | 1 | U2 input pull-up (AUX idle = high when module unplugged) | 100 kΩ 1 % | 0603 | Yageo RC0603FR-07100KL | – |
| TP1–TP8 | 8 | Test points (VIN, +VRADIO, GND, TXD, RXD, AUX, M0, M1) | THT loop | `TestPoint:TestPoint_Keystone_5000-5004_Miniature` | Keystone 5000 (red) / 5001 (black) *(confirm)* | – |
| H1–H4 | 4 | M3 mounting holes (P06 positions), unplated, not grounded (as P06) | 3.2 mm | `MountingHole:MountingHole_3.2mm_M3` | – | – |

R8 note: a 100 kΩ pull-up to LOGIC_3V3 keeps the U2 input defined when U1 is out of its socket. EBYTE does not publish the
AUX output type; the manual (p.24) says AUX is an internally pulled-up input at the start of T2 and must not be pulled low
externally for > 1 s – a pull-**up** cannot do that, and it costs ≤ 33 µA when the module drives AUX low. Residual point:
with LOGIC_3V3 present and the radio unpowered, ≤ 30 µA can flow into AUX through the module's input protection (not
specified by EBYTE) – fit R8 as DNP if bench tests show any back-powering.

## 2. Rejected / changed options
| Option | Reason |
|---|---|
| Onboard 3.3 V regulator | not needed – module 2.3/2.6–5.5 V; would add drop on the 3.3 V feed (ED-02) |
| MF-MSMF030/050 PTC | R1max 3.0 / 1.3 Ω would pull the module below 3.0 V on the PDU 3.3 V feed |
| DMP3099L (used on P03/P06) | RDS(on) only specified at −4.5 V VGS, not usable from a 3.0 V input |
| SMAJ5.0A (used on P06) | stand-off 5.0 V < 5.5 V maximum input – would conduct at the top of the window |
| 10 kΩ M0/M1 pull-downs (provisional) | replaced by 4.7 kΩ: margin against the module's unpublished internal pull-ups (ED-04, Mode_Control.md) |
| AUX directly driving an LED | EBYTE says AUX must not drive an LED; buffered by U2 |
| E220-900T22S (SMD) | the T22D DIP version with SMA was specified; socketed for removal and bench RF testing |

## 3. Cost/lead time
Not quoted – no supplier was contacted (no ordering without approval).
