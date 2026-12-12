# RF Interface and Link Budget – E220-900T22D on Project 07

Bench demonstrator only. No RF measurement has been made; every RF number below is a datasheet value or a calculation.

## 1. Operating point (ED-10)

| Item | Value | Label / source |
|---|---|---|
| Frequency | **868.125 MHz** = channel 18 (850.125 MHz + 18 × 1 MHz) | SPEC manual §6.3 REG2; EU/DE band 48 (868.0–868.6 MHz) |
| Module power setting | **13 dBm** (REG1 bits 1:0 = 10) | SPEC levels 22/17/13/10 dBm |
| Setting tolerance | ±1 dB | SPEC manual §2.1 note 2 ("error range ±1 dBm"; stated for max power, applied to all levels **[ASSUME]**) |
| Antenna interface | SMA-K (female) on the module, ≈ 50 Ω | SPEC manual §2.1 note 4 |
| Air rate | 2.4 kbit/s default; EBYTE quotes sensitivity "−126 dBm @ 2.4 kbps SF11" | SPEC; BW behind it not published (DQ-5) |
| Carrier PCB RF content | none – no RF trace, no matching network, no RF connector on P07 | design rule |

## 2. ERP calculation method (Dhruv's requirement)

ERP (dBm) = P_conducted,measured + G_antenna (dBi) − 2.15 dB − L_cable − L_connectors

Limit (Vfg. 91/2025 / EU band 48): 25 mW ERP = **13.98 dBm**.
The 13 dBm module setting is our choice, **not** the statutory limit. Worst-case table before measurement
(13 dBm + 1 dB tolerance) [CALC, also sheet "ERP" in Power_Budget.xlsx]:

| Antenna gain | Loss | ERP worst | mW | ≤ 25 mW? |
|---|---|---|---|---|
| 0 dBi | 0 dB | 11.85 dBm | 15.3 | yes |
| 2.0 dBi | 0 dB | 13.85 dBm | 24.3 | yes (0.13 dB margin) |
| 2.15 dBi (λ/2 dipole) | 0 dB | 14.00 dBm | 25.1 | **no** |
| 2.15 dBi | 0.5 dB | 13.50 dBm | 22.4 | yes |
| 3.0 dBi | 0 dB | 14.85 dBm | 30.5 | **no** |
| 5.0 dBi | 0 dB | 16.85 dBm | 48.4 | **no** |

Rule: with the antenna screwed directly onto the SMA, use an antenna of **≤ 2.0 dBi** (datasheet value), or measure the
conducted output first and drop to the 10 dBm setting if the margin is not there. Final ERP is recorded in the test report
from: conducted power measured with spectrum analyser + calibrated attenuator, antenna datasheet gain, measured cable loss.

## 3. Bench measurement setup
Module SMA → 20–30 dB 2 W attenuator → spectrum analyser (or 50 Ω dummy load when not measuring). Never key the
transmitter into an open SMA. First configuration (CH 18, 13 dBm) is done **before** any antenna is connected because the
factory default is 22 dBm (manual §6.4: 868.125 MHz, 22 dBm) – 158 mW, above the limit with any antenna.

## 4. Link budget (illustrative, line of sight) [CALC]

| Term | Value |
|---|---|
| TX power | 13 dBm |
| TX antenna | 2.15 dBi |
| RX antenna | 2.15 dBi |
| RX sensitivity | −126 dBm [SPEC, 2.4 kbps] |
| Budget | 143.3 dB |
| Fade margin | 10 dB [ASSUME] |
| FSPL(d) at 868.125 MHz | 20·log10(d_km) + 91.21 dB |
| Range | ≈ 127 km free-space LOS — theoretical; real bench/ground range far shorter (terrain, Fresnel zone, body loss). Orbit (≥ 400 km) would also need Doppler, pointing and a licensed allocation – **not claimed** |

## 5. Mechanical / antenna clearance (ED-09)

| Check | Design value |
|---|---|
| SMA position | module placed at the board top edge; SMA body overhangs the 90.17 mm × 95.89 mm outline by ≈ 12.5 mm (11.1 mm body + nut), centre 15.6 mm from the module's pin-1-side edge [SPEC drawing p.13] |
| Antenna access | antenna screws on from outside the board outline; no part within 8 mm of the SMA axis on P07 |
| Ground plane | L2 continuous GND under the module (EBYTE: copper under the module must be well-grounded; no signal/power traces under the module on any layer [SPEC §8]) → route keep-out (tracks/vias) under the module outline on both layers, GND pour allowed |
| Mounting | module plugged into Samtec SSW sockets (≈ 8.5 mm body) – module PCB about 9–10 mm above P07; heavy antennas must be strain-relieved (cable + bulkhead) because the SMA force goes into the 2.54 mm pins |
| Adjacent boards | the board above P07 in a stack needs ≥ ≈ 23 mm clearance (socket 8.5 + module 12.8 mm overall) or an antenna cable; P07 should be the top board of the bench stack (DQ-7) |
| Chassis | in a metal enclosure the antenna must be outside (EBYTE §8): use an SMA-to-bulkhead cable and add its loss in §2 |
