# UART Interface – OBC (Project 06) ↔ E220-900T22D

## 1. Signal map (TX/RX crossed) [VERIFIED P06 netlist + SPEC E220 manual §3.3]

| Function | STM32L476 pin (P06) | P06 series R | J901 = P07 J2 pin | P07 path | E220 pin |
|---|---|---|---|---|---|
| OBC → radio data | PC1 LPUART1_TX (AF8) | R905 100 Ω | 5 EXP_UART_TX | J4 link 1–2 → RADIO_RXD → R3 100 Ω | 3 RXD (input) |
| radio → OBC data | PC0 LPUART1_RX (AF8) | R906 100 Ω | 6 EXP_UART_RX | J4 link 3–4 ← RADIO_TXD ← R2 100 Ω | 4 TXD (output) |
| busy/idle status | PA10 GPIO input | R903 100 Ω | 13 EXP_GPIO3 | J4 link 5–6 ← RADIO_AUX | 5 AUX (output) |
| reference | – | – | 3, 4, 14, 15, 16, 19, 20 GND | GND plane | 7 GND |

Removing the three J4 shunts isolates the OBC so a 3.3 V USB-UART adapter on the service header J3 can talk to the
module (configuration, EBYTE PC tool, firmware upgrade per manual §5.3).

## 2. Voltage levels

| Parameter | OBC STM32L476 [SPEC DS10198 Tables 70/71, VDD = 3.3 V] | E220 [SPEC] | Margin [CALC] |
|---|---|---|---|
| Output high | VOH ≥ VDD − 0.4 = **2.9 V** @ 8 mA | not published ("3.3 V serial port") | – |
| Output low | VOL ≤ **0.4 V** @ 8 mA | not published | – |
| Input high | VIH ≥ 0.7 × VDD = **2.31 V** | not published | E220 VOH assumed ≥ 2.9 V (3.3 V CMOS) → 0.6 V **[ASSUME]** |
| Input low | VIL ≤ 0.3 × VDD = **0.99 V** | not published | E220 VOL assumed ≤ 0.4 V → 0.59 V **[ASSUME]** |
| 5 V tolerance | PC0/PC1/PA10 are FT pins (5 V tolerant) | "5 V TTL risks burnout" (ebyte.com) | both sides 3.3 V ⇒ **no level shifter** (ED-07) |

The E220 thresholds are not in either EBYTE document (risk R-3). Both devices are 3.3 V CMOS, which is the
interface EBYTE specifies; the margins above use standard CMOS output levels and are confirmed by scope at bring-up
(test plan). The module's I/O stays at 3.3 V logic whether VCC is 3.3 V or 5 V (EBYTE: "communication level 3.3 V").

## 3. Baud rate

| Item | Value |
|---|---|
| Module default / configuration mode | 9600 8N1 (mode 3 is fixed at 9600 8N1) [SPEC manual §6.3] |
| Supported | 1200 … 115200 bit/s [SPEC REG0] |
| LPUART1 (P06) | clocked from PCLK1; 9600 and 115200 are standard LPUART rates **[ASSUME: confirm baud error in STM32CubeMX for the P06 clock tree]** |
| Plan | start at 9600 8N1; 68-byte frame = 71 ms on the UART, shorter than the 0.35–0.41 s air time, so 9600 does not limit the 1 % duty-cycle throughput. 115200 can be used later; both ends then need the same setting |

## 4. Signal integrity and series resistors (ED-07)

- Edge rate: STM32 output speed set to "low" in firmware (≤ 2 MHz class) → rise time a few ns; trace + cable length
  ≤ 0.2 m on a stacked/ribbon link ⇒ electrically short at UART rates (λ/10 ≫ 0.2 m). No termination needed.
- P06 already has 100 Ω in series at the MCU (R905/R906). P07 adds **R2 = R3 = 100 Ω** next to the module:
  source damping for the module's TXD edge and current limiting (≤ 3.3 V / 200 Ω = 16 mA) if the OBC and a USB-UART
  adapter are accidentally connected at the same time, or if one board is unpowered (back-feed into a 0 V pin).
- Total series R on RXD 200 Ω with ~20 pF input + trace → τ ≈ 4 ns ≪ 104 µs bit time at 9600 (8.7 µs at 115200).
- Unpowered-OBC case: module TXD idles high into PC0 through 200 Ω; PC0 is FT (no clamp to VDD), injection
  ≤ 16 mA worst case, normally far less. Documented risk R-4.

## 5. AUX handling

AUX goes to the OBC (PA10 input, interrupt-capable) and to the input of U2 SN74LVC1G04 (ACT LED). **No pull-up or
pull-down** is fitted: EBYTE warns that AUX held low > 1 s during power-up forces upgrade mode [SPEC §5.2.1].
U2 input leakage is ±5 µA and its Ioff feature keeps the input high-impedance when LOGIC_3V3 is absent [SPEC TI SCES214AF].
Firmware must wait for AUX high before sending a frame and before changing M0/M1 (mode switch 9–11 ms, AUX low).
