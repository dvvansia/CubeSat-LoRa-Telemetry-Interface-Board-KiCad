# Power Architecture – Project 07 LoRa Telemetry Interface Board

Labels: **[SPEC]** manufacturer document in `02_Datasheets`, **[VERIFIED]** read from the Project 03/06 KiCad files
(evidence: `05_Documentation/Interface_Control_Document/evidence/audit_evidence.txt`), **[CALC]** computed in
`03_Engineering_Calculations/calc_p07.py` → `Power_Budget/Power_Budget.xlsx`, **[ASSUME]** to be confirmed.

## 1. Sources (decision ED-01)

| Phase | Source | Connector | Status |
|---|---|---|---|
| Development | Current-limited bench supply, 5.0 V, limit 0.20 A, OVP ≤ 5.5 V if available | P07 J1 (JST XH 2-pin) | approved |
| Integration | Project 03 PDU **J4 OBC_3V3** (or J5 SENSOR_3V3) = +3V3_MAIN from U2 LM1117IMP-3.3 [VERIFIED] | PDU J4 → P07 J1, same JST XH pinout (1 = supply, 2 = GND) | **gated**: approved only after the 3.3 V bench tests in §6 pass |
| Never | Project 06 J901 pins 17/18 +5V_EXP | – | J2 pins 17/18 are unconnected on P07 (ERC no-connect flags) |

PDU 3.3 V capacity [VERIFIED + SPEC + CALC]: U2 LM1117 is rated 800 mA; J4 and J5 have **no load today** (the OBC takes
5 V from J3; Projects 04/05 are fed by the OBC's SENS_3V3 because their JP1 is open). With the radio (0.111 A peak) the
3.3 V rail is at 14 % of rating. U2 extra dissipation (8.35 V − 3.3 V) × 0.111 A = 0.56 W ⇒ +34.5 °C junction rise
(RθJA 61.6 °C/W). PDU input current rises by 0.11 A (linear regulator), still far below the 2 A F1 fuse.

## 2. Board power path

```
 J1 pin1 VIN ──[F1 MF-MSMF075/16X PTC]── VIN_FUSED ──┬──[Q1 DMG2301L P-FET, D→S]──┬── +VRADIO ──┬── U1 E220 VCC (pin 6)
 (3.0–5.5 V)                                         │      G │        ┌─[Z1 5V6]──┘            ├── C1 47 µF bulk
                                                    [D1 SMAJ6.0A]      └─R1 100 k─ GND          ├── C2 10 µF + C3 100 nF at pin 6
                                                     │                                          ├── D2 PWR LED + R7 1 k
 J1 pin2 ─────────────────────────────────────────── GND (L2 plane) ────────────────────────────└── TP1
 J2 pins 1,2 +3V3_OBC ──►|─┐ D3 BAT54C (diode-OR)
 J3 pin 7  3V3_EXT   ──►|─┴─ LOGIC_3V3 (≈2.9–3.0 V, < 5 mA): M0/M1 "high" jumper position, U2 inverter + ACT LED
```

No regulator on P07 (ED-02): the module accepts 3.0–5.5 V (design window; EBYTE allows 2.3/2.6–5.5 V) and has its
own internal regulation; a P07 regulator would only add drop and heat.

## 3. Current budget [CALC from SPEC/ASSUME inputs]

| Mode | Radio | Board at 5 V | Board at 3.3 V | Note |
|---|---|---|---|---|
| Transmit, 13 dBm setting | **110 mA design value** | 112.8 mA / 0.564 W | 110.9 mA | EBYTE gives only the 22 dBm figure (90–110 mA) and states current does **not** fall in proportion with power (manual p.33) → 22 dBm maximum used, to be measured |
| Receive / idle (mode 0) | 16.8 mA | 19.6 mA | 17.7 mA | worse of the two EBYTE values (8 / 16.8 mA) |
| Sleep (mode 3) | 5 µA | 2.8 mA (LED) | 0.9 mA (LED) | power LED dominates |
| Average at 1 % TX duty | 17.7 mA | 20.5 mA / 0.103 W | – | 0.01·110 + 0.99·16.8 + LED |
| Startup | not published | – | – | T1 = 16 ms to ready, AUX low during start-up [SPEC]; inrush set by C1+C2+C3 ≈ 57 µF and the source limit |

LOGIC_3V3 load (from the OBC 3.3 V allowance, not from the radio feed): ACT LED 2.0 mA + two pull-downs 0.63 mA each
when forced high + inverter < 0.1 mA ⇒ ≤ 3.4 mA ≪ the 100 mA J901 allowance in Project 06.

## 4. Protection sizing (ED-03)

| Part | Choice | Rating [SPEC] | Check [CALC] |
|---|---|---|---|
| F1 PTC | Bourns **MF-MSMF075/16X** (1812) | Ihold 0.75 A / Itrip 1.50 A at 23 °C; 0.50 A hold at 60 °C, 0.37 A at 85 °C; Vmax 16 V; Imax 100 A; R 0.11–0.45 Ω | hold at 85 °C = 3.3 × peak current, never trips in normal use; trips on a short before the 3 A JST XH contact rating; lower-current PTCs (MSMF030: R1max 3.0 Ω) would drop up to 0.33 V and break the 3.0 V minimum on the PDU 3.3 V feed |
| D1 TVS | Littelfuse **SMAJ6.0A** (uni, SMA) | VR 6.0 V, VBR 6.67–7.37 V, VC 10.3 V @ 38.8 A, IR 800 µA @ 6 V | stand-off ≥ 5.5 V max input; reverse-polarity: conducts forward and the PTC trips (same crowbar principle as P03). VC exceeds the module's 5.5 V absolute limit: D1 handles ESD / hot-plug energy only, a sustained over-voltage must be prevented by the bench OVP (residual risk R-6) |
| Q1 reverse FET | Diodes **DMG2301L** (P-ch, SOT-23) | −20 V, VGS ±8 V, RDS(on) ≤ 150 mΩ @ −2.5 V, VGS(th) −0.4 to −1.0 V | fully enhanced from 3.0 V input; drop ≤ 0.111 A × 0.15 Ω = 17 mV; reverse input → VGS ≥ 0, FET off |
| Z1 gate clamp | Diodes **BZT52C5V6** (SOD-123) + R1 100 kΩ | VZ 5.2–6.0 V @ 5 mA | keeps \|VGS\| ≤ 6 V during TVS clamping (10.3 V), inside the ±8 V rating; ≈ 0 current at 5.0 V |
| D3 diode-OR | Diodes **BAT54C** (SOT-23, common cathode) | VF ≤ 0.32 V @ 1 mA, ≤ 0.40 V @ 10 mA | LOGIC_3V3 ≈ 3.0 V; prevents the service-header 3V3_EXT and OBC +3V3 from back-feeding each other |

## 5. Voltage drop, decoupling, tracks [CALC]

| Item | Result | Inputs |
|---|---|---|
| Harness (2 × 0.3 m 26 AWG + 2 contacts) | 0.100 Ω | [ASSUME] 0.133 Ω/m, 10 mΩ/contact |
| PCB power path (0.5 mm, 60 mm, 35 µm, out and back) | 0.118 Ω (conservative; return is the L2 plane) | [ASSUME] |
| **Worst module voltage on PDU 3.3 V** | 3.168 V − 0.111 A × (0.45 + 0.15 + 0.100 + 0.118) Ω = **3.08 V** | ≥ 3.0 V requirement met; **below 3.3 V**, so EBYTE's full-power guarantee does not apply → test gate in §6 |
| Worst module voltage on 5 V bench | 4.75 V − 0.092 V = 4.66 V (bench at 5.0 V: ≈ 4.91 V) | |
| Track capacity, 0.5 mm 1 oz external, 10 °C rise | 1.45 A (IPC-2221) | 13 × the peak current |
| Bulk droop on the TX step | 0.11 A × 10 µs / (47 µF × 0.5 DC-bias) = 47 mV | [ASSUME] 10 µs source response |
| Harness L–C resonance | 46 kHz, Z0 = 0.15 Ω, Q ≤ 0.70 with the PTC/harness resistance | damped, no input ringing on hot-plug |
| Local decoupling | C2 10 µF X7R + C3 100 nF at module pin 6; C1 47 µF X5R (10 V) at the input | |

## 6. Integration test gate for the PDU 3.3 V feed (Dhruv's condition)

Run with the module on a 50 Ω dummy load/attenuator, supply set to **3.17 V** (LM1117 minimum) through a real harness:
1. Start-up: AUX goes high within ~16 ms + margin; module answers configuration in mode 3 at 9600 8N1.
2. TX current at 13 dBm measured (scope + shunt) and compared with the 110 mA design value.
3. Conducted RF output measured with a spectrum analyser at 13 dBm (and the 3.08 V worst case).
4. Pass criteria to be agreed: start-up OK, current ≤ 110 mA, output within EBYTE ±1 dB tolerance.
Until all pass, only the bench 5 V supply is approved.

## 7. Diagram reference
The same path is drawn on schematic sheet 01_POWER_INPUT_PROTECTION and summarised on 00_ROOT.
