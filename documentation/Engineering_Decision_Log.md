# Engineering Decision Log – Project 07 CubeSat LoRa Telemetry Interface Board

| ID | Date | Decision | Decided by | Rationale / evidence | Status |
|---|---|---|---|---|---|
| ED-01 | 2026-12-11 | Development power = current-limited external **5 V bench supply** (limit 0.20 A, OVP ≤ 5.5 V). Final integration = unused **P03 PDU J4 OBC_3V3** (+3V3_MAIN, LM1117 800 mA), only after the 3.3 V start-up/TX-current/RF-output tests pass. **Never** P06 +5V_EXP (J901 17/18 left unconnected). | Dhruv | PDU 5 V (LM2937 400 mA) already feeds the OBC; PDU 3.3 V has no load today [VERIFIED netlists]. Power_Architecture.md §1, §6 | approved / 3.3 V gated |
| ED-02 | 2026-12-11 | Input window **3.0–5.5 V**, no onboard regulator; protection, filtering and decoupling only. | Dhruv | Module supply 2.6–5.5 V (manual) / 2.3–5.5 V (web), full power guaranteed ≥ 3.3 V [SPEC]. Worst-case 3.08 V at the module on the PDU feed [CALC] | approved |
| ED-03 | 2026-12-11 | Protection: F1 MF-MSMF075/16X PTC, D1 SMAJ6.0A TVS, Q1 DMG2301L reverse-polarity P-FET with Z1 BZT52C5V6 + R1 100 kΩ, C1 47 µF bulk, C2 10 µF + C3 100 nF at module VCC. | Claude (engineering) | Sizing in Power_Architecture.md §4/§5; lower-current PTCs and SMAJ5.0A / DMP3099L rejected (Component_Selection.md §2) | proposed |
| ED-04 | 2026-12-11 | M0/M1 individual pull-downs **4.7 kΩ** (changed from the provisional 10 kΩ). | Claude, from Dhruv's "verify 10 k" instruction | EBYTE gives only "very weak pull-up", no value, no VIH/VIL. 4.7 kΩ keeps V ≤ 0.3·VDD for any internal pull-up ≥ 11 kΩ (R_pd ≤ 0.43·R_pu); 10 kΩ only for ≥ 23 kΩ. Load when forced high 0.64 mA. Mode_Control.md §4 | proposed – verify by measuring pin voltage on the bench |
| ED-05 | 2026-12-11 | Mode default (M1,M0) = (0,0) normal mode; per-pin 1×3 headers JP1/JP2: no shunt = pull-down only (LOW), 1–2 = OBC GPIO control, 2–3 = forced HIGH (configuration). Test points on M0/M1. No floating state possible. | Dhruv (default, links) / Claude (header form) | OBC GPIO and LOGIC_3V3 can never be connected together because one 3-pin header carries both on opposite ends | proposed |
| ED-06 | 2026-12-11 | UART: OBC LPUART1 (J2-5 TX → module RXD, J2-6 RX ← module TXD) through link header J4; 100 Ω series at the module (R2, R3); 9600 8N1 default, 3.3 V CMOS both sides. | Dhruv (UART, 3.3 V) / Claude | P06 series 100 Ω on its side [VERIFIED]; total 200 Ω, edge rate < 10 ns irrelevant at 9.6–115 kbit/s. UART_Interface.md | proposed |
| ED-07 | 2026-12-11 | AUX → OBC GPIO3 (J2-13, PA10) via J4 5–6; ACT LED through SN74LVC1G04 inverter, never directly on AUX; R8 100 kΩ pull-up at the inverter input. | Claude | EBYTE: AUX must not drive LEDs or be held low > 1 s at power-up [SPEC p.16, p.24] | proposed |
| ED-08 | 2026-12-11 | LOGIC_3V3 = diode-OR (BAT54C) of OBC +3V3 (J2-1/2) and service-header 3V3_EXT (J3-7). | Claude | Allows configuration with a USB-UART adapter without the OBC, no back-feeding between sources | proposed |
| ED-09 | 2026-12-11 | PCB 90.17 × 95.89 mm, 2 layers, P06 M3 holes (4.00/86.17, 4.00/91.89), **J2 pads at exactly the P06 J901 pad coordinates**; module at the top edge with the SMA overhanging ≈ 12.5 mm. | Dhruv (outline) / Claude (placement) | Outline and pads read from the P06 PCB with pcbnew [VERIFIED]; RF_Link_Budget.md §5 | approved outline / proposed placement |
| ED-10 | 2026-12-11 | Radio set-up: CH 18 = **868.125 MHz**, power **13 dBm**, antenna ≤ 2.0 dBi when connected directly; ERP = measured conducted + gain − 2.15 − losses ≤ 25 mW (13.98 dBm). Configure before connecting any antenna (factory default 22 dBm). | Dhruv (frequency, 13 dBm, 25 mW) / Claude (gain limit) | Vfg. 91/2025 band 48; RF_Link_Budget.md §2 | approved |
| ED-11 | 2026-12-11 | Duty-cycle ≤ 1 % per transmitter, Tobs 1 h rolling → 36 s/h; spacecraft TX: TM 28.8 s + ACK 7.2 s; ground station separate 36 s; enforced in OBC firmware, not by the radio. | Dhruv (1 %) / Claude (allocation) | Regulatory_Operating_Constraints.md §3, §4 | approved limit / proposed split |
| ED-12 | 2026-12-11 | Module footprint: pins 1–7 from the manual, fixing pads 8–10 at the **midpoint** between the manual drawing and the EBYTE Altium library (0.27 mm apart) with 1.3 mm drills; module socketed in Samtec SSW strips. | Claude | Manual p.13 vs PcbLib PE220-400T22D [SPEC both]; oversize drill covers both; socket allows removal for RF tests | proposed – check with the physical module before fabrication |

Superseded proposals from the M0 audit (`P07_Initial_Audit_and_Architecture.md`): 10 kΩ pull-downs (→ ED-04), LOGIC
supply from J901 only (→ ED-08), J2 as a bottom SSW socket only (→ ED-09: footprint keeps both options).

## Open decisions / questions
| ID | Question | Needed for |
|---|---|---|
| DQ-5 | LoRa bandwidth behind EBYTE "2.4 kbps" – measure occupied BW; if 500 kHz the channel overlaps band 47 | before over-the-air use |
| DQ-7 | Stack position: P07 as top board of the bench stack (antenna/module height ≈ 23 mm) or ribbon-connected | mechanical integration |
| DQ-9 | EU Declaration of Conformity for E220-900T22D (FuAG note 2) – request from EBYTE | before transmitting with an antenna |
| DQ-10 | Physical check of module fixing pins 8–10 position against ED-12 | before PCB fabrication |
