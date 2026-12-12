# Regulatory Operating Constraints – 868 MHz SRD operation in Germany

## 1. Legal basis (documents archived in `02_Datasheets/Regulatory/`)

| Document | What it says for this project |
|---|---|
| **Bundesnetzagentur Vfg. 91/2025** "Allgemeinzuteilung von Frequenzen zur Nutzung durch Geräte geringer Reichweite (SRD)", November 2025, valid until **31.12.2035** (`BNetzA_Vfg_91_2025_SRD.pdf`) | Implements Decision 2006/771/EC as last amended by **(EU) 2025/105** (22 Jan 2025) in Germany; replaces Vfg. 133/2019. Table 2, **Band 48: 868–868.6 MHz, non-specific SRD, 25 mW ERP; spectrum-access and mitigation techniques [7] apply, alternatively duty cycle ≤ 1 %**. Duty cycle = Ton/Tobs of a single transmitter, **Tobs = continuous 1 hour**, Fobs = that band. Use is non-exclusive, must not cause harmful interference and is unprotected. Note 2: frequencies may only be used with radio equipment that complies with the **FuAG** (German Radio Equipment Act = RED 2014/53/EU). |
| Commission Implementing Decision (EU) 2022/180 (read on eur-lex 2026-12-11) | Same band 48 row (868–868.6 MHz, 25 mW ERP, 1 %); confirms neighbouring bands 47 (865–868 MHz, 25 mW, 1 %) and 50 (868.7–869.2 MHz, 25 mW, 0.1 %). The current amendment is 2025/105 (cited by Vfg. 91/2025). |
| EN 300 220 (harmonised standard) | Measurement methods referenced by BNetzA note 6; not purchased/read – listed as open item. |

## 2. Operating limits for Project 07 (ED-10, ED-11)

| Parameter | Limit | Our setting |
|---|---|---|
| Frequency | inside 868.0–868.6 MHz incl. occupied bandwidth | 868.125 MHz (CH 18). With BW 500 kHz the emission would span 867.875–868.375 MHz and cross into band 47 → **occupied BW must be measured (DQ-5)**; if it is 500 kHz, reconfigure the LoRa BW (AT+ULORAM, EBYTE test command) or move to a centre giving ≥ BW/2 from both edges |
| Power | ≤ 25 mW ERP | 13 dBm setting, antenna ≤ 2.0 dBi, verified by measurement (RF_Link_Budget.md) |
| Duty cycle | ≤ 1 % per transmitter in any 1 h → **36.0 s TX per hour** | firmware limit 36 s, allocation below |
| Equipment | must comply with FuAG/RED | **open: no EU Declaration of Conformity for the E220-900T22D found on EBYTE's pages (only FCC). Risk R-7** – request the DoC from EBYTE before transmitting with an antenna; until then, conducted tests into a dummy load only |

## 3. Duty-cycle budget [CALC, LoRa time-on-air formula, 8-symbol preamble, explicit header, CRC on, CR 4/5]

| Air-rate candidate (EBYTE "2.4k") | ToA 68 B telemetry frame | ToA 16 B TC acknowledgement | ToA 200 B max packet |
|---|---|---|---|
| SF11 / BW 500 kHz (matches "2.4 kbps @ SF11") | 0.349 s | 0.144 s | 0.841 s |
| SF10 / BW 250 kHz | 0.370 s | 0.165 s | 0.923 s |
| SF9 / BW 125 kHz | **0.411 s** (worst, used) | 0.165 s | 1.005 s |

Spacecraft-side (P07 transmitter) allocation per rolling hour:

| Traffic | Allocation | Count at worst ToA |
|---|---|---|
| Telemetry frames (68 B) | 28.8 s (80 %) | 70 frames/h → one every **≥ 52 s** |
| TC acknowledgements / beacons (16 B) | 7.2 s (20 %) | 43 per hour |
| Total | **36.0 s = 1 %** | |

Ground station: its own transmitter, its own 1 % (36 s/h) for telecommands, enforced in the ground software
(e.g. ≤ 200 × 16 B commands/h at 0.165 s). Both sides are counted; neither may borrow from the other.

## 4. Firmware enforcement (P06 OBC, documented for the firmware milestone)
1. Before each transmission compute ToA(n) from the configured SF/BW/CR (or a measured table) and add a 10 % margin.
2. Keep a rolling 3600 s ledger (ring buffer of (timestamp, ToA)); refuse to transmit if sum + ToA(n) > 36 s (TM limited
   to 28.8 s, ACK to 7.2 s).
3. Cross-check with AUX-low time (upper bound of the real air time, includes UART buffering).
4. A refused frame is queued or dropped and counted in housekeeping; the limiter cannot be disabled by telecommand.
5. Packet length ≤ 200 B (module packet limit); typical 68 B.

## 5. What is NOT claimed
No over-the-air test, no ERP measurement, no conformity assessment, no space-use authorisation. SRD bands are not
satellite allocations; an in-orbit system would need ITU/BNetzA coordination and an appropriate service allocation.
