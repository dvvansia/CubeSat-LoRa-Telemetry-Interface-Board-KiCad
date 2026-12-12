"""Generate the Project 07 CubeSat LoRa Telemetry Interface Board hierarchical schematic (KiCad 9).

Sheets: 00 ROOT, 01 POWER_INPUT_PROTECTION, 02 RADIO_MODULE_INTERFACE, 03 OBC_UART_INTERFACE,
04 MODE_CONTROL_STATUS, 05 ANTENNA_INTERFACE (documentation), 06 TEST_AND_DEBUG.
Symbols: official KiCad 9.0 libraries + project library P07_LoRa (gen_lib_p07.py).
Nets used on more than one sheet become hierarchical labels with a sheet pin on ROOT.
Rails +VRADIO, +3V3_OBC, LOGIC_3V3 and GND are power symbols whose Value is the net name.
Connectivity is checked independently afterwards (kicad-cli ERC + netlist + verify_nets_p07.py).

Usage:  python gen_p07.py <project_root>    (writes into <project_root>/01_KiCad_Project)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kisexpr as K  # noqa: E402
import p07_framework as FW  # noqa: E402
from p07_framework import Sheet, uid, q, f, eff, ROOT_UUID, POWER, PROJECT  # noqa: E402

DS = {
    "E220": "https://www.cdebyte.com/products/E220-900T22D",
    "JST_XH": "https://www.jst-mfg.com/product/pdf/eng/eXH.pdf",
    "MFMSMF": "https://www.bourns.com/docs/product-datasheets/mf-msmf.pdf",
    "SMAJ": "https://www.littelfuse.com/assetdocs/littelfuse-tvs-diode-smaj-datasheet",
    "DMG2301L": "https://www.diodes.com/assets/Datasheets/DMG2301L.pdf",
    "BZT52C": "https://www.diodes.com/assets/Datasheets/ds18004.pdf",
    "BAT54": "https://www.diodes.com/assets/Datasheets/ds11005.pdf",
    "LVC1G04": "https://www.ti.com/lit/ds/symlink/sn74lvc1g04.pdf",
    "APT2012": "https://www.kingbrightusa.com/images/catalog/SPEC/APT2012SGC.pdf",
    "TSW": "https://suddendocs.samtec.com/catalog_english/tsw_th.pdf",
    "SSW": "https://suddendocs.samtec.com/catalog_english/ssw_th.pdf",
    "KEYSTONE": "https://www.keyelco.com/userAssets/file/M65p55.pdf",
}
FP = {
    "C0603": "Capacitor_SMD:C_0603_1608Metric", "C1206": "Capacitor_SMD:C_1206_3216Metric",
    "C1210": "Capacitor_SMD:C_1210_3225Metric", "R0603": "Resistor_SMD:R_0603_1608Metric",
    "LED": "LED_SMD:LED_0805_2012Metric", "TP": "TestPoint:TestPoint_Keystone_5000-5004_Miniature",
}
CAPS = {
    "47uF": ("C1210", "47uF 10V X5R 10% 1210", "Murata", "GRM32ER61A476KE20L"),
    "10uF": ("C1206", "10uF 16V X7R 10% 1206", "Murata", "GRM31CR71C106KA12L"),
    "1uF": ("C0603", "1uF 16V X7R 10% 0603", "Murata", "GRM188R71C105KA12D"),
    "100nF": ("C0603", "100nF 50V X7R 10% 0603", "Murata", "GRM188R71H104KA93D"),
}
RES_MPN = {"100": "RC0603FR-07100RL", "330": "RC0603FR-07330RL", "1k": "RC0603FR-071KL",
           "4.7k": "RC0603FR-074K7L", "100k": "RC0603FR-07100KL"}


def mfr(m, mpn, spec, ds=""):
    d = {"Manufacturer": m, "MPN": mpn, "Spec": spec}
    if ds:
        d["Datasheet"] = ds
    return d


def cap(sh, ref, val, x, y, n1, n2="GND"):
    fpk, spec, m, mpn = CAPS[val]
    c = sh.part("Device", "C", ref, val, x, y, fp=FP[fpk],
                fields={"Spec": spec, "Datasheet": "", "Description": "Ceramic capacitor", "Manufacturer": m,
                        "MPN": mpn + " (or equivalent)"})
    sh.connect(c, {1: n1, 2: n2})
    return c


def res(sh, ref, val, x, y, n1, n2, horiz=False, spec=None):
    r = sh.part("Device", "R", ref, val, x, y, rot=90 if horiz else 0, fp=FP["R0603"],
                fields={"Spec": spec or ("%s 1%% 0.1W thick film 0603" % val), "Datasheet": "",
                        "Description": "Chip resistor", "Manufacturer": "Yageo", "MPN": RES_MPN[val] + " (or equivalent)"})
    sh.connect(r, {1: n1, 2: n2})
    return r


def tp(sh, ref, net, x, y, black=False):
    t = sh.part("Connector", "TestPoint", ref, net, x, y, fp=FP["TP"], ref_at=(x + 1.905, y - 2.54),
                val_at=(x + 1.905, y - 1.27), hide_value=True,
                fields=mfr("Keystone", "5001" if black else "5000",
                           "THT miniature test loop, %s" % ("black (GND)" if black else "red"), DS["KEYSTONE"]))
    a = t.p(1)
    b = (a[0], a[1] + 2.54)
    sh.wire(a, b)
    if net in POWER:
        sh.power(net, b[0], b[1], (0, 1))
    else:
        sh.label(net, b, 270)
    return t


def flag(sh, net, x, y):
    sh.pwr_flag(net, x, y)
    b = (x, y + 2.54)
    sh.wire((x, y), b)
    if net in POWER:
        sh.power(net, b[0], b[1], (0, 1))
    else:
        sh.label(net, b, 270)


def led(sh, ref, x, y, anode, cathode="GND"):
    d = sh.part("Device", "LED", ref, "LED_GREEN", x, y, rot=90, fp=FP["LED"],
                fields=mfr("Kingbright", "APT2012SGC", "Green LED 0805", DS["APT2012"]))
    sh.connect(d, {1: cathode, 2: anode})      # rot 90: K bottom, A top
    return d


def notes(sh, x, y, lines, size=1.27):
    sh.text("\n".join(lines), x, y, size=size)


def header(sh, lib, name, ref, value, x, y, fp, mpn, spec, mirror=False):
    return sh.part(lib, name, ref, value, x, y, mirror=mirror, fp=fp, fields=mfr("Samtec", mpn, spec, DS["TSW"]))


# =============================================================================  01 POWER
def build_power():
    sh = Sheet("POWER_INPUT_PROTECTION", "Schematic/01_POWER_INPUT_PROTECTION.kicad_sch",
               "P07 - 01 POWER_INPUT_PROTECTION", page="2")
    sh.rect(15.24, 25.4, 134.62, 124.46, "3.0-5.5 V INPUT: CONNECTOR, PTC, TVS, REVERSE-POLARITY P-FET")
    j = sh.part("Connector_Generic", "Conn_01x02", "J1", "PWR_IN_3V0-5V5", 30.48, 50.8, mirror=True,
                ref_at=(22.86, 44.45), val_at=(22.86, 46.99),
                fp="Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
                fields=mfr("JST", "B2B-XH-A(LF)(SN)", "2-pin 2.50 mm, 3 A; pin 1 supply, pin 2 GND (same as PDU J4)", DS["JST_XH"]))
    sh.connect(j, {1: None, 2: "GND"})
    fu = sh.part("Device", "Polyfuse", "F1", "0.75A PTC", 50.8, 50.8, rot=90, fp="Fuse:Fuse_1812_4532Metric",
                 fields=mfr("Bourns", "MF-MSMF075/16X", "PTC, Ihold 0.75 A, Itrip 1.5 A, 16 V, R 0.11-0.45 Ohm, 1812", DS["MFMSMF"]))
    sh.connect(fu, {1: None, 2: None})
    tv = sh.part("Diode", "SMAJ6.0A", "D1", "SMAJ6.0A", 66.04, 60.96, rot=270, fp="Diode_SMD:D_SMA",
                 fields=mfr("Littelfuse", "SMAJ6.0A", "TVS uni, VR 6.0 V, VBR 6.67-7.37 V, VC 10.3 V @ 38.8 A, SMA (pad 1 = cathode)", DS["SMAJ"]))
    sh.connect(tv, {1: None, 2: "GND"})
    qf = sh.part("Transistor_FET", "DMG2301L", "Q1", "DMG2301L", 88.9, 53.34, rot=90,
                 fields=mfr("Diodes Inc.", "DMG2301L-7", "P-MOSFET -20 V, VGS +/-8 V, RDS(on) 150 mOhm @ -2.5 V, SOT-23 (1 G 2 S 3 D)", DS["DMG2301L"]))
    sh.connect(qf, {3: None, 2: "+VRADIO", 1: "Q1_GATE"})
    node = (tv.p(1)[0], fu.p(2)[1])
    sh.wire(j.p(1), fu.p(1))
    sh.wire(fu.p(2), node, qf.p(3))
    sh.wire(tv.p(1), node)
    sh.label("VIN_RAW", (j.p(1)[0] + 5.08, j.p(1)[1]), 0)
    sh.label("VIN_FUSED", (node[0] + 3.81, node[1]), 0)
    res(sh, "R1", "100k", 88.9, 76.2, "Q1_GATE", "GND")
    z = sh.part("Diode", "BZT52Bxx", "Z1", "BZT52C5V6", 106.68, 76.2, rot=270, fp="Diode_SMD:D_SOD-123",
                fields=mfr("Diodes Inc.", "BZT52C5V6-7-F", "Zener 5.6 V (5.2-6.0 V) 500 mW SOD-123, gate-source clamp", DS["BZT52C"]))
    sh.connect(z, {1: "+VRADIO", 2: "Q1_GATE"})
    notes(sh, 17.78, 93.98, [
        "J1 pin 1 = supply, pin 2 = GND (same order as PDU J4 OBC_3V3 / J5 SENSOR_3V3).",
        "Development: current-limited 5.0 V bench supply, 0.20 A limit, OVP <= 5.5 V.",
        "Integration: PDU J4 3.3 V only after the 3.3 V start-up / TX current / RF tests (ED-01).",
        "F1 0.75 A PTC: hold 0.37 A at 85 C = 3.3 x radio peak; R <= 0.45 Ohm keeps >= 3.0 V at U1.",
        "D1 SMAJ6.0A: ESD / hot-plug only. Clamp 10.3 V > module 5.5 V max: bench OVP required.",
        "Q1 P-FET (drain = input, source = output): reverse input -> off.  Z1 keeps |VGS| <= 6 V.",
        "NEVER connect P06 +5V_EXP (J901 17/18) to this rail.",
    ])
    sh.rect(137.16, 25.4, 279.4, 124.46, "+VRADIO BULK, POWER LED, FLAGS, TEST POINTS")
    cap(sh, "C1", "47uF", 152.4, 50.8, "+VRADIO")
    res(sh, "R7", "1k", 175.26, 50.8, "+VRADIO", "LED_PWR_A")
    led(sh, "D2", 175.26, 71.12, "LED_PWR_A")
    flag(sh, "+VRADIO", 200.66, 45.72)
    flag(sh, "GND", 213.36, 45.72)
    tp(sh, "TP1", "VIN_RAW", 236.22, 50.8)
    tp(sh, "TP2", "+VRADIO", 248.92, 50.8)
    tp(sh, "TP3", "GND", 261.62, 50.8, black=True)
    notes(sh, 139.7, 93.98, [
        "C1 47 uF X5R at the input: 47 mV droop on the 0.11 A TX step (calc).",
        "D2 power LED: (5.0 - 2.1) V / 1 k = 2.9 mA at 5 V, 1.2 mA at 3.3 V.",
        "No regulator on P07: E220 accepts 2.6-5.5 V (manual), full power >= 3.3 V (ED-02).",
        "TP1 VIN_RAW, TP2 +VRADIO, TP3 GND (current shunt / scope points).",
    ])
    return sh


# =============================================================================  02 RADIO
def build_radio():
    sh = Sheet("RADIO_MODULE_INTERFACE", "Schematic/02_RADIO_MODULE_INTERFACE.kicad_sch",
               "P07 - 02 RADIO_MODULE_INTERFACE", page="3")
    sh.rect(15.24, 25.4, 236.22, 165.1, "U1 EBYTE E220-900T22D (socketed, Samtec SSW-107 + SSW-103)")
    sh.part("P07_LoRa", "E220-900T22D", "U1", "E220-900T22D", 127.0, 88.9,
            fields=mfr("EBYTE", "E220-900T22D", "LoRa UART module 850-930 MHz, set to CH18 868.125 MHz, 13 dBm; "
                       "sockets Samtec SSW-107-01-G-S + SSW-103-01-G-S", DS["E220"]))
    u = sh.parts[-1]
    sh.connect(u, {1: "RADIO_M0", 2: "RADIO_M1", 3: "U1_RXD", 4: "U1_TXD", 5: "RADIO_AUX", 6: "+VRADIO", 7: "GND",
                   8: "NC", 9: "NC", 10: "NC"})
    res(sh, "R2", "100", 63.5, 116.84, "U1_TXD", "RADIO_TXD", horiz=True,
        spec="100 Ohm 1% 0603, series in module TXD (output)")
    res(sh, "R3", "100", 63.5, 132.08, "RADIO_RXD", "U1_RXD", horiz=True,
        spec="100 Ohm 1% 0603, series in module RXD (input)")
    cap(sh, "C2", "10uF", 172.72, 88.9, "+VRADIO")
    cap(sh, "C3", "100nF", 185.42, 88.9, "+VRADIO")
    notes(sh, 17.78, 142.24, [
        "U1 pins (EBYTE E220 manual EN 2025, T22D table): 1 M0, 2 M1, 3 RXD (in), 4 TXD (out), 5 AUX (out), 6 VCC, 7 GND,",
        "8-10 fixing pins (no electrical function in the table: left unconnected).  ANT = SMA-K on the module.",
        "R2/R3 100 Ohm at the module + 100 Ohm in P06 (R905/R906): fault-current limit, < 1 ns RC at 50 pF.",
        "C2 10 uF + C3 100 nF within 3 mm of pin 6 (EBYTE: >= 30 % supply margin, low ripple).",
        "Logic is 3.3 V CMOS. VIH/VIL not published by EBYTE (risk R-3).",
    ])
    notes(sh, 160.02, 109.22, ["U1 on CH 18 = 850.125 + 18 x 1 MHz", "= 868.125 MHz, power setting 13 dBm.",
                               "Factory default is 22 dBm: configure in", "mode 3 BEFORE fitting any antenna."])
    return sh


# =============================================================================  03 OBC UART
def build_obc():
    sh = Sheet("OBC_UART_INTERFACE", "Schematic/03_OBC_UART_INTERFACE.kicad_sch", "P07 - 03 OBC_UART_INTERFACE", page="4")
    sh.rect(15.24, 25.4, 165.1, 165.1, "J2 = MATE OF PROJECT 06 J901 (2x10 2.54 mm, pads at the J901 coordinates)")
    j = header(sh, "Connector_Generic", "Conn_02x10_Odd_Even", "J2", "OBC_J901", 88.9, 76.2,
               "Connector_PinHeader_2.54mm:PinHeader_2x10_P2.54mm_Vertical", "TSW-110-07-G-D",
               "2x10 2.54 mm header (bench: IDC ribbon to P06 J901); stack option SSW-110-01-G-D")
    sh.connect(j, {1: "+3V3_OBC", 2: "+3V3_OBC", 3: "GND", 4: "GND", 5: "OBC_UART_TX", 6: "OBC_UART_RX",
                   7: "NC", 8: "NC", 9: "NC", 10: "NC", 11: "OBC_GPIO1", 12: "OBC_GPIO2", 13: "OBC_GPIO3",
                   14: "GND", 15: "GND", 16: "GND", 17: "NC", 18: "NC", 19: "GND", 20: "GND"})
    cap(sh, "C4", "100nF", 139.7, 63.5, "+3V3_OBC")
    flag(sh, "+3V3_OBC", 152.4, 58.42)
    notes(sh, 17.78, 116.84, [
        "J901 signals (Project 06 netlist, read-only evidence):",
        " 1,2 +3V3_MAIN (OBC)      3,4,14,15,16,19,20 GND",
        " 5 LPUART1_TX (PC1, R905 100 Ohm)  -> radio RXD",
        " 6 LPUART1_RX (PC0, R906 100 Ohm)  <- radio TXD",
        " 7,8 SENSOR I2C, 9,10 CAN: not used here (NC)",
        " 11 GPIO1 PC3 -> M0, 12 GPIO2 PA8 -> M1, 13 GPIO3 PA10 <- AUX",
        " 17,18 +5V_EXP: NOT CONNECTED on P07 (decision ED-01)",
    ])
    sh.rect(167.64, 25.4, 300.99, 165.1, "J4 LINK HEADER: OBC <-> RADIO (remove all shunts to use J3 with a USB-UART)")
    j4 = header(sh, "Connector_Generic", "Conn_02x03_Odd_Even", "J4", "LINK", 233.68, 76.2,
                "Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical", "TSW-103-07-G-D",
                "2x3 2.54 mm link header + 3 shunts (Samtec SNT-100-BK-G)")
    sh.connect(j4, {1: "OBC_UART_TX", 2: "RADIO_RXD", 3: "OBC_UART_RX", 4: "RADIO_TXD", 5: "OBC_GPIO3", 6: "RADIO_AUX"})
    notes(sh, 170.18, 116.84, [
        "Shunt 1-2: OBC TX  -> radio RXD",
        "Shunt 3-4: OBC RX  <- radio TXD",
        "Shunt 5-6: OBC GPIO3 (PA10 input) <- radio AUX",
        "All open: radio isolated from the OBC; service via J3.",
        "UART 9600 8N1 default (mode 3 config is always 9600 8N1).",
    ])
    return sh


# =============================================================================  04 MODE / STATUS
def build_mode():
    sh = Sheet("MODE_CONTROL_STATUS", "Schematic/04_MODE_CONTROL_STATUS.kicad_sch", "P07 - 04 MODE_CONTROL_STATUS", page="5")
    sh.rect(15.24, 25.4, 147.32, 190.5, "M0 / M1: PULL-DOWN DEFAULT, 3-WAY HEADER (OBC GPIO / LOW / HIGH)")
    jp1 = header(sh, "Connector_Generic", "Conn_01x03", "JP1", "M0_SEL", 50.8, 63.5,
                 "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "TSW-103-07-G-S",
                 "1x3 header: 1-2 OBC GPIO1, 2-3 forced HIGH, open = LOW")
    sh.connect(jp1, {1: "OBC_GPIO1", 2: "RADIO_M0", 3: "LOGIC_3V3"})
    res(sh, "R4", "4.7k", 96.52, 71.12, "RADIO_M0", "GND", spec="4.7 kOhm 1% 0603, M0 pull-down (ED-04)")
    jp2 = header(sh, "Connector_Generic", "Conn_01x03", "JP2", "M1_SEL", 50.8, 109.22,
                 "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "TSW-103-07-G-S",
                 "1x3 header: 1-2 OBC GPIO2, 2-3 forced HIGH, open = LOW")
    sh.connect(jp2, {1: "OBC_GPIO2", 2: "RADIO_M1", 3: "LOGIC_3V3"})
    res(sh, "R5", "4.7k", 96.52, 116.84, "RADIO_M1", "GND", spec="4.7 kOhm 1% 0603, M1 pull-down (ED-04)")
    notes(sh, 17.78, 139.7, [
        "MODE TABLE (M1, M0)          E220 manual sec. 5",
        " 0 0  mode 0 transmission   <- DEFAULT (no shunts)",
        " 0 1  mode 1 WOR transmit",
        " 1 0  mode 2 WOR receive",
        " 1 1  mode 3 sleep / configuration (9600 8N1)",
        "JP open: R4/R5 hold LOW. JP 1-2: OBC GPIO drives (push-pull).",
        "JP 2-3: forced HIGH from LOGIC_3V3. GPIO and LOGIC_3V3 are on",
        "opposite pins of one header: they can never be shorted.",
        "4.7 k: LOW guaranteed for internal pull-ups >= 11 k (unpublished).",
    ])
    sh.rect(149.86, 25.4, 381.0, 101.6, "LOGIC_3V3: DIODE-OR OF OBC +3V3 AND SERVICE 3V3_EXT")
    d3 = sh.part("Diode", "BAT54C", "D3", "BAT54C", 205.74, 58.42, fp="Package_TO_SOT_SMD:SOT-23",
                 fields=mfr("Diodes Inc.", "BAT54C-7-F", "Dual Schottky common cathode SOT-23 (1 A1, 2 A2, 3 K)", DS["BAT54"]))
    sh.connect(d3, {1: "+3V3_OBC", 2: "3V3_EXT", 3: "LOGIC_3V3"})
    cap(sh, "C5", "1uF", 251.46, 58.42, "LOGIC_3V3")
    flag(sh, "LOGIC_3V3", 269.24, 53.34)
    notes(sh, 152.4, 81.28, [
        "LOGIC_3V3 ~ 3.0 V (3.3 V - BAT54 VF), load < 5 mA: M0/M1 HIGH position, U2, ACT LED.",
        "Lets a USB-UART adapter on J3 (3V3_EXT) configure the radio without the OBC; no back-feed between sources.",
    ])
    sh.rect(149.86, 104.14, 381.0, 190.5, "ACT LED: AUX BUFFERED BY AN INVERTER (EBYTE: AUX must not drive LEDs)")
    res(sh, "R8", "100k", 177.8, 132.08, "LOGIC_3V3", "RADIO_AUX", spec="100 kOhm 1% 0603, AUX idle pull-up (may be DNP)")
    u2 = sh.part("74xGxx", "74LVC1G04", "U2", "SN74LVC1G04DBVR", 233.68, 142.24, fp="Package_TO_SOT_SMD:SOT-23-5",
                 fields=mfr("Texas Instruments", "SN74LVC1G04DBVR", "Single inverter 1.65-5.5 V, Ioff, SOT-23-5 (1 NC 2 A 3 GND 4 Y 5 VCC)", DS["LVC1G04"]))
    sh.connect(u2, {1: "NC", 2: "RADIO_AUX", 3: "GND", 4: "ACT_DRV", 5: "LOGIC_3V3"})
    cap(sh, "C6", "100nF", 210.82, 124.46, "LOGIC_3V3")
    res(sh, "R6", "330", 271.78, 142.24, "ACT_DRV", "LED_ACT_A", horiz=True)
    led(sh, "D4", 289.56, 152.4, "LED_ACT_A")
    notes(sh, 152.4, 167.64, [
        "AUX LOW = module busy (TX, RX output, start-up, mode change) -> U2 output HIGH -> D4 on.",
        "D4: (3.0 V - 2.1 V) / 330 Ohm = 2.7 mA from LOGIC_3V3 (not from AUX). AUX load: U2 input (< 5 uA) + R8.",
        "R8 only pulls UP: AUX is never held low externally (manual: > 1 s low at power-up = upgrade mode).",
    ])
    return sh


# =============================================================================  05 ANTENNA (documentation)
def build_antenna():
    sh = Sheet("ANTENNA_INTERFACE", "Schematic/05_ANTENNA_INTERFACE.kicad_sch", "P07 - 05 ANTENNA_INTERFACE", page="6")
    sh.rect(15.24, 25.4, 381.0, 190.5, "ANTENNA INTERFACE - DOCUMENTATION ONLY (the RF path is entirely inside U1)")
    notes(sh, 20.32, 35.56, [
        "1. Antenna port: SMA-K (female) on the E220-900T22D module, ~50 Ohm. No RF trace, matching network or RF connector on P07.",
        "2. Frequency: CH 18 = 868.125 MHz (EU/DE SRD band 48, 868.0-868.6 MHz).  Module setting 13 dBm (+/-1 dB).",
        "3. Limit: 25 mW ERP = 13.98 dBm (BNetzA Vfg. 91/2025, Table 2 band 48; (EU) 2006/771 as amended by 2025/105).",
        "   ERP = P_conducted(measured) + G_antenna(dBi) - 2.15 dB - cable/connector loss.",
        "   Antenna directly on the SMA: gain <= 2.0 dBi (worst case 13 + 1 + 2.0 - 2.15 = 13.85 dBm = 24.3 mW).",
        "   A 2.15 dBi dipole with no loss gives 14.0 dBm = 25.1 mW -> exceeds the limit: measure first or use 10 dBm.",
        "4. Duty cycle <= 1 % per transmitter, Tobs = 1 h rolling -> 36 s TX per hour (firmware-enforced on the OBC).",
        "5. Bench rule: configure 13 dBm / CH 18 in mode 3 BEFORE any antenna is fitted (factory default 22 dBm = 158 mW).",
        "   Conducted measurements into a 20-30 dB attenuator / 50 Ohm dummy load; never transmit into an open SMA.",
        "6. PCB: module at the board edge, SMA overhangs the outline by ~12.5 mm. No tracks or vias under the module",
        "   (EBYTE layout advice), continuous GND pour on both layers there; antenna outside any metal enclosure.",
        "7. Not claimed: RF test, ERP measurement, EU conformity (no EU DoC for the E220 found yet), flight qualification.",
        "",
        "Details: 03_Engineering_Calculations/RF_Analysis/RF_Link_Budget.md and",
        "         05_Documentation/Interface_Control_Document/Regulatory_Operating_Constraints.md",
    ], size=1.8)
    return sh


# =============================================================================  06 TEST / DEBUG
def build_test():
    sh = Sheet("TEST_AND_DEBUG", "Schematic/06_TEST_AND_DEBUG.kicad_sch", "P07 - 06 TEST_AND_DEBUG", page="7")
    sh.rect(15.24, 25.4, 165.1, 127.0, "J3 SERVICE HEADER (3.3 V USB-UART adapter, e.g. for configuration)")
    j3 = header(sh, "Connector_Generic", "Conn_01x07", "J3", "SERVICE", 101.6, 66.04,
                "Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical", "TSW-107-07-G-S",
                "1x7 2.54 mm service header")
    sh.connect(j3, {1: "GND", 2: "RADIO_TXD", 3: "RADIO_RXD", 4: "RADIO_AUX", 5: "RADIO_M0", 6: "RADIO_M1", 7: "3V3_EXT"})
    notes(sh, 17.78, 91.44, [
        "1 GND   2 RADIO_TXD (out of module -> adapter RX)   3 RADIO_RXD (adapter TX -> module)",
        "4 AUX   5 M0   6 M1   7 3V3_EXT (adapter 3.3 V -> LOGIC_3V3 via D3, not to the radio supply)",
        "Remove the J4 shunts before driving RADIO_RXD from J3 (no two drivers).",
        "Adapter must be 3.3 V logic. Radio power still comes from J1.",
    ])
    sh.rect(167.64, 25.4, 381.0, 127.0, "SIGNAL TEST POINTS + MOUNTING")
    for k, net in enumerate(["RADIO_TXD", "RADIO_RXD", "RADIO_AUX", "RADIO_M0", "RADIO_M1"]):
        tp(sh, "TP%d" % (4 + k), net, 182.88 + k * 15.24, 50.8)
    for k in range(4):
        sh.part("Mechanical", "MountingHole", "H%d" % (1 + k), "M3", 190.5 + k * 20.32, 88.9,
                fp="MountingHole:MountingHole_3.2mm_M3",
                fields=mfr("-", "-", "M3 clearance hole, NPTH 3.2 mm, at the Project 06 positions"))
    notes(sh, 170.18, 104.14, [
        "TP4 TXD, TP5 RXD, TP6 AUX, TP7 M0, TP8 M1 (scope / logic analyser).",
        "H1-H4: M3 holes at (4.00, 4.00), (86.17, 4.00), (4.00, 91.89), (86.17, 91.89) mm",
        "from the lower-left board corner - identical to Project 06 (pcbnew evidence).",
    ])
    return sh


SHEETS = [
    ("POWER_INPUT_PROTECTION", build_power, "01"), ("RADIO_MODULE_INTERFACE", build_radio, "02"),
    ("OBC_UART_INTERFACE", build_obc, "03"), ("MODE_CONTROL_STATUS", build_mode, "04"),
    ("ANTENNA_INTERFACE", build_antenna, "05"), ("TEST_AND_DEBUG", build_test, "06"),
]
FW.SRC.update({"RADIO_TXD": "RADIO_MODULE_INTERFACE", "RADIO_AUX": "RADIO_MODULE_INTERFACE",
               "OBC_GPIO1": "OBC_UART_INTERFACE", "OBC_GPIO2": "OBC_UART_INTERFACE", "OBC_GPIO3": "MODE_CONTROL_STATUS",
               "RADIO_M0": "MODE_CONTROL_STATUS", "RADIO_M1": "MODE_CONTROL_STATUS", "3V3_EXT": "TEST_AND_DEBUG"})
FW.SRC.pop("OBC_GPIO3")


def sheet_symbol(root, child, x, y, w, pins_left, pins_right, page):
    h = max(len(pins_left), len(pins_right), 1) * 2.54 + 5.08
    su = uid("sheetsym", child.key)
    child.path = "/%s/%s" % (ROOT_UUID, su)
    s = "\t(sheet (at %s %s) (size %s %s) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (fields_autoplaced yes)\n" % (
        f(x), f(y), f(w), f(h))
    s += "\t\t(stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000)) (uuid %s)\n" % q(su)
    s += "\t\t(property \"Sheetname\" %s (at %s %s 0) %s)\n" % (q(child.key), f(x), f(y - 0.7116), eff("left bottom"))
    s += "\t\t(property \"Sheetfile\" %s (at %s %s 0) %s)\n" % (q(child.filename), f(x), f(y + h + 0.5884), eff("left top"))
    for side, plist in (("left", pins_left), ("right", pins_right)):
        for k, name in enumerate(plist):
            py = y + 5.08 + 2.54 * k
            typ = child.shape(name)
            if side == "right":
                px, ang, j = x + w, 0, "right"
                root.wire((px, py), (px + 2.54, py))
                root.label(name, (px + 2.54, py), 0)
            else:
                px, ang, j = x, 180, "left"
                root.wire((px, py), (px - 2.54, py))
                root.label(name, (px - 2.54, py), 180)
            s += "\t\t(pin %s %s (at %s %s %d) (uuid %s) %s)\n" % (q(name), typ, f(px), f(py), ang, q(uid("sp", child.key, name)), eff(j))
    s += "\t\t(instances (project %s (path %s (page %s))))\n\t)" % (q(PROJECT), q("/" + ROOT_UUID), q(page))
    root.sheets.append(s)
    return h


def build_root(subs):
    root = Sheet("root", PROJECT + ".kicad_sch", "CubeSat LoRa Telemetry Interface Board - 00 ROOT", paper="A3")
    by = {s.key: s for s in subs}
    pages = {k: str(int(n) + 1) for k, _, n in SHEETS}
    y = 50.8
    for k in ("POWER_INPUT_PROTECTION", "OBC_UART_INTERFACE", "ANTENNA_INTERFACE"):
        h = sheet_symbol(root, by[k], 63.5, y, 50.8, [], sorted(by[k].hier), pages[k])
        y += h + 15.24
    y = 50.8
    for k in ("RADIO_MODULE_INTERFACE", "MODE_CONTROL_STATUS", "TEST_AND_DEBUG"):
        h = sheet_symbol(root, by[k], 190.5, y, 50.8, sorted(by[k].hier), [], pages[k])
        y += h + 15.24
    root.text("PROJECT 07 - CUBESAT LoRa TELEMETRY INTERFACE BOARD - rev 0.1", 20.32, 17.78, size=2.5, bold=True)
    root.text("Educational bench design. NOT flight qualified, NOT RF tested, no ERP or conformity measurement made.\n"
              "Rails +VRADIO, +3V3_OBC, LOGIC_3V3 and GND are global power symbols; all other inter-sheet nets are sheet pins.",
              20.32, 24.13, size=1.5)
    root.text("POWER ARCHITECTURE\n"
              "Bench 5.0 V (0.20 A limit)  or  PDU J4 3.3 V (gated by tests)\n"
              "  -> J1 -> F1 PTC 0.75 A -> D1 SMAJ6.0A -> Q1 DMG2301L -> +VRADIO -> U1 E220 VCC\n"
              "OBC J901 +3V3 (J2-1/2) --|>|-- D3 BAT54C --+-- LOGIC_3V3 (~3.0 V, < 5 mA)\n"
              "J3-7 3V3_EXT ------------|>|---------------+\n"
              "P06 +5V_EXP (J901 17/18): NOT CONNECTED\n\n"
              "SIGNALS\n"
              "J901-5 LPUART1_TX -> J4 1-2 -> R3 -> U1 RXD      J901-6 LPUART1_RX <- J4 3-4 <- R2 <- U1 TXD\n"
              "J901-11 PC3 -> JP1 -> M0 (R4 4.7k pull-down)      J901-12 PA8 -> JP2 -> M1 (R5 4.7k pull-down)\n"
              "J901-13 PA10 <- J4 5-6 <- U1 AUX -> U2 inverter -> ACT LED D4",
              270.0, 50.8, size=1.5)
    return root


def write_project(out):
    pro = {
        "board": {"design_settings": {}}, "boards": [],
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": PROJECT + ".kicad_pro", "version": 3},
        "net_settings": {"classes": [{"name": "Default", "clearance": 0.2, "track_width": 0.25,
                                      "via_diameter": 0.6, "via_drill": 0.3, "wire_width": 6,
                                      "bus_width": 12, "line_style": 0, "schematic_color": "rgba(0, 0, 0, 0.000)",
                                      "pcb_color": "rgba(0, 0, 0, 0.000)", "diff_pair_gap": 0.2,
                                      "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
                                      "microvia_diameter": 0.3, "microvia_drill": 0.1, "priority": 2147483647}],
                         "meta": {"version": 4}},
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[ROOT_UUID, "Root"]] + [[uid("sheetsym", k), k] for k, _, _ in SHEETS],
        "text_variables": {},
    }
    path = os.path.join(out, PROJECT + ".kicad_pro")
    if os.path.exists(path):
        old = json.load(open(path, encoding="utf-8"))
        old["sheets"] = pro["sheets"]
        pro = old
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(pro, fh, indent=2)
    with open(os.path.join(out, "sym-lib-table"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "P07_LoRa")(type "KiCad")'
                 '(uri "${KIPRJMOD}/Libraries/Symbols/P07_LoRa.kicad_sym")(options "")'
                 '(descr "Project 07 symbols: EBYTE E220-900T22D"))\n)\n')
    with open(os.path.join(out, "fp-lib-table"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "P07_LoRa")(type "KiCad")'
                 '(uri "${KIPRJMOD}/Libraries/Footprints/P07_LoRa.pretty")(options "")'
                 '(descr "Project 07 footprints: EBYTE E220-900T22D DIP + SMA"))\n)\n')


def main(root_dir):
    kp = os.path.join(root_dir, "01_KiCad_Project")
    K.CUSTOM_LIBS["P07_LoRa"] = os.path.join(kp, "Libraries", "Symbols", "P07_LoRa.kicad_sym")
    subs = [fn() for _, fn, _ in SHEETS]
    count = {}
    for s in subs:
        for n in s.nets - set(POWER):
            count[n] = count.get(n, 0) + 1
    for s in subs:
        s.hier = {n for n in s.nets if count.get(n, 0) > 1}
    root = build_root(subs)
    os.makedirs(os.path.join(kp, "Schematic"), exist_ok=True)
    for sh in subs + [root]:
        cm = ("Sheet %s" % sh.title.split(" - ")[-1], "Parent: ROOT (" + PROJECT + ".kicad_sch)") if sh.key != "root" else (
            "Sheet 00 ROOT - system architecture", "Hierarchical sheets 01-06")
        with open(os.path.join(kp, sh.filename), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(sh.render(cm))
        print("wrote %-48s %3d symbols %3d labels %2d hier nets" % (sh.filename, len(sh.parts), len(sh.labels), len(sh.hier)))
    write_project(kp)
    print("sheet-local nets:", sorted(n for n, c in count.items() if c == 1))


if __name__ == "__main__":
    main(sys.argv[1])
