# CubeSat LoRa Telemetry Interface Board (KiCad 9)

A 2-layer carrier board that connects an **EBYTE E220-900T22D** LoRa UART module (868 MHz) to the
[CubeSat OBC & Data Handling Board](https://github.com/dvvansia/CubeSat-OBC-Data-Handling-Board-KiCad) through its
2×10 expansion header J901. Educational bench design, rev 0.1.

> **Status:** schematic and routed PCB complete, ERC and DRC clean. **Not built, not RF tested, not flight qualified.**
> No ERP, spurious-emission or conformity measurement has been made. The manufacturing files are **preliminary –
> do not order** (open items below).

![PCB top render](images/PCB_3D_top.png)

## What it does
- Powers the radio from **3.0–5.5 V** on J1 (JST XH): a current-limited 5 V bench supply for development; later the
  Project 03 PDU 3.3 V output, only after start-up / TX-current / RF-output tests at 3.3 V. The OBC's +5V_EXP is never used.
- Input protection: PTC fuse (MF-MSMF075/16X), TVS (SMAJ6.0A), reverse-blocking P-MOSFET (DMG2301L + 5.6 V gate clamp).
  No regulator: the module accepts 2.6–5.5 V.
- UART to the OBC's LPUART1 through a 2×3 link header (J4), 100 Ω series resistors, 3.3 V logic.
- M0/M1 mode pins: 4.7 kΩ pull-downs (default normal mode), 1×3 headers select OBC GPIO / LOW / forced HIGH, test points.
- AUX to an OBC GPIO and, through an inverter, to an activity LED (EBYTE says AUX must not drive an LED).
- Service header J3 for a 3.3 V USB-UART adapter (configuration without the OBC).
- Board outline 90.17 × 95.89 mm and M3 holes identical to the OBC; J2 pads at the exact coordinates of the OBC's J901.
  The module sits at the board edge with the SMA overhanging ~12.5 mm; no tracks or vias under the module.

## Radio and regulatory settings (Germany / EU)
| Item | Value |
|---|---|
| Channel | CH 18 = 868.125 MHz (SRD band 48, 868.0–868.6 MHz) |
| Module power setting | 13 dBm (factory default 22 dBm – reconfigure into a dummy load first) |
| Limit | 25 mW ERP (BNetzA Vfg. 91/2025, EU 2006/771/EC as amended by 2025/105) |
| Antenna | ≤ 2.0 dBi when screwed directly on the SMA (worst case 24.3 mW ERP) |
| Duty cycle | ≤ 1 % per transmitter, 1 h rolling = 36 s TX/h, enforced in the OBC firmware |

## Repository layout
| Path | Content |
|---|---|
| `hardware/` | KiCad 9 project (`CubeSat_LoRa_Telemetry.kicad_pro`), 7-sheet schematic, PCB, project library `P07_LoRa`, netlist, STEP, `Manufacturing/PRELIMINARY_Rev0.1_DO_NOT_ORDER` |
| `documentation/` | design report, decision log, power / UART / mode / RF / regulatory calculations, `Power_Budget.xlsx`, schematic PDF, PCB plots, ERC/DRC reports |
| `documentation/scripts/` | generators and checks: `gen_lib_p07.py`, `gen_p07.py`, `verify_nets_p07.py`, `build_sch.sh`, `build_pcb_p07.py`, `calc_p07.py` |
| `images/` | PCB renders and copper plots |
| `BOM.csv` | preliminary bill of materials |
| `datasheets/README.md` | links to the manufacturer and regulator documents (not redistributed) |

Start with [documentation/P07_Engineering_Calculations_and_Design_Report.md](documentation/P07_Engineering_Calculations_and_Design_Report.md).

## Verification done
- ERC: 0 errors, 0 warnings.
- `verify_nets_p07.py`: 108 pins compared with a hand-written map from the E220 manual, the OBC J901 netlist and the
  part datasheets; every symbol pin matches a footprint pad – 0 problems.
- DRC: 0 violations, 0 unconnected items, schematic parity OK. J2 pads and mounting holes script-checked against the OBC PCB.

## Open items before any fabrication
1. **E220 fixing pins 8–10:** EBYTE's manual drawing and EBYTE's own footprint library disagree by 0.27 mm; the footprint
   uses the midpoint with an oversized drill. Check against a physical module.
2. **EU Declaration of Conformity** for the E220-900T22D not found (German FuAG / RED requirement). Conducted tests only until available.
3. **LoRa occupied bandwidth** behind EBYTE's "2.4 kbps" setting is not published; at 500 kHz the emission at
   868.125 MHz would extend below 868.0 MHz. Measure, then adjust bandwidth or channel.
4. 3.3 V PDU feed: worst-case 3.08 V at the module, below EBYTE's 3.3 V full-power condition – test gate.
5. Stack height (module + socket ≈ 23 mm) versus neighbouring boards.

## Rebuild
```
bash documentation/scripts/build_sch.sh                 # library, schematic, ERC, netlist check, PDF
"C:/Program Files/KiCad/9.0/bin/python.exe" documentation/scripts/build_pcb_p07.py <project root>   # PCB + Freerouting
```
The scripts expect the original working-folder layout (see `documentation/Project_Progress.md`).

## Licence
Hardware CERN-OHL-P-2.0, scripts MIT, documentation CC BY 4.0 – see [LICENSE.md](LICENSE.md).
