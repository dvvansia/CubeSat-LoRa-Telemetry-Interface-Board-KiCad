# Mode Control – M0 / M1 / AUX

## 1. Truth table [SPEC E220 manual §5.1, p.17]

| Mode | M1 | M0 | Function | Used for |
|---|---|---|---|---|
| 0 | 0 | 0 | Transmission: UART and radio on, transparent | **normal operation – power-up default (approved)** |
| 1 | 0 | 1 | WOR transmit (wake-on-radio sender) | not planned |
| 2 | 1 | 0 | WOR receive | not planned |
| 3 | 1 | 1 | Sleep / configuration (registers, 9600 8N1 fixed) | setting CH 18, 13 dBm, air rate, baud |

Mode changes: AUX goes low for 9–11 ms; the new mode is only read while AUX is high [SPEC §5.2.4]. Leaving mode 3
resets/re-loads user parameters (AUX low) [SPEC §5.2.4 note 3].

## 2. Circuit (ED-04)

```
 OBC EXP_GPIO1 (PC3, J2-11) ─ JP1 pin1 ┐                      ┌ JP2 pin1 ─ OBC EXP_GPIO2 (PA8, J2-12)
                     RADIO_M0 ─ JP1 pin2 ┼─ TP6, J3-5, U1 pin1  │ JP2 pin2 ─ RADIO_M1 ─ TP7, J3-6, U1 pin2
                    LOGIC_3V3 ─ JP1 pin3 ┘                      └ JP2 pin3 ─ LOGIC_3V3
                     RADIO_M0 ─ R4 4.7 kΩ ─ GND                   RADIO_M1 ─ R5 4.7 kΩ ─ GND
```

| Jumper position (JP1 for M0, JP2 for M1) | Result | Conflict possible? |
|---|---|---|
| none | pull-down → **0** | no |
| 1–2 (OBC) | OBC GPIO drives the pin; pull-down defines 0 while the OBC is off/reset/high-Z | no: push-pull vs 4.7 kΩ is a normal load (0.70 mA at 3.3 V) |
| 2–3 (forced high) | LOGIC_3V3 (≈3.0 V) → **1** (e.g. mode 3 for configuration from the service header) | no: a single 3-pin header cannot select OBC and 3V3 at once |

Driving M0/M1 from the service header (J3-5/6) is allowed only with JP1/JP2 **open** (documented on the silkscreen and
sheet 06).

## 3. Pull-down value: provisional 10 kΩ → **4.7 kΩ** (change logged as ED-04)

The internal pull-up is only described as "very weak" [SPEC §3.3]; no value or input threshold is published.
Requirement: V(Mx) ≤ VIL of the module's input. Using the CMOS default VIL = 0.3 × 3.3 V = 0.99 V **[ASSUME]**:

R_pd ≤ R_pu × 0.99 / (3.3 − 0.99) = 0.43 × R_pu

| R_pd | Works for any internal pull-up ≥ | OBC/LOGIC current when driven high |
|---|---|---|
| 10 kΩ | 23 kΩ | 0.33 mA |
| **4.7 kΩ** | **11 kΩ** | 0.70 mA (0.63 mA from LOGIC_3V3) |

MCU-class weak pull-ups are typically 25–55 kΩ (e.g. the STM32 on P06: 25–55 kΩ [SPEC DS10198 Table 70]); with
4.7 kΩ the pin stays low even for a pull-up four times stronger than "weak". The current cost is negligible.
**Verification at bring-up:** measure V(M0), V(M1) with jumpers open on a powered module (expected < 0.3 V) and confirm
the module reports mode 0 (transparent echo between two modules).

## 4. OBC GPIO control (P06 firmware)

- PC3 (M0) and PA8 (M1): push-pull outputs, low speed, default LOW, initialised **after** the clock tree; until then the
  pins are analog/high-Z [SPEC STM32 reset state] and the pull-downs hold mode 0.
- PA10 (AUX): input, EXTI on both edges; firmware waits for AUX high before a mode change or a UART frame.
- Mode change sequence: wait AUX high → set M1/M0 → wait ≥ 2 ms, then wait AUX high (9–11 ms) → proceed.

## 5. Reset and start-up behaviour

| Event | M1,M0 | Radio state | TX possible? |
|---|---|---|---|
| Radio powered, OBC off | 0,0 (pull-downs) | mode 0, receiving; any received packet is sent out of TXD (into PC0 via 200 Ω) | only if UART data arrives – none from an unpowered OBC |
| OBC in reset / booting | 0,0 | same | no |
| OBC running | firmware-controlled | as commanded | yes, limited by the duty-cycle scheduler |
| Power-up of the module | AUX low ~16 ms, then high [SPEC §5.2.1] | AUX must not be held low > 1 s → no pull-down on AUX | no |

## 6. AUX status LED
AUX → U2 SN74LVC1G04 inverter (VCC = LOGIC_3V3, input high-Z, Ioff) → R6 330 Ω → D4 ACT LED. LED on = module busy
(start-up, mode switch, transmitting/receiving buffer). Current (3.0 − 0.1 − 2.2 V)/330 Ω ≈ 2.1 mA typ, ≥ 1.0 mA at
Vf max 2.5 V [CALC from SPEC APT2012SGC Vf 2.2/2.5 V]. EBYTE advises against driving LEDs directly from AUX [SPEC §4].
