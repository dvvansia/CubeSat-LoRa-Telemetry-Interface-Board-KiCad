"""Independent connectivity check of the Project 07 schematic.

Reads the netlist exported by kicad-cli (06_Exports/CubeSat_LoRa_Telemetry.net) and compares every pin with the map
below, written by hand from the sources (not from gen_p07.py):
  * E220-900T22D pins: EBYTE user manual EN 2025, T22D pin table (p.13)
  * J2 pin n carries the same signal as Project 06 J901 pin n: P06 netlist (evidence/P06_OBC_netlist.xml)
  * SOT-23 / SOT-23-5 / SMA pinouts: Diodes DMG2301L, BAT54C, TI SN74LVC1G04 DBV, Littelfuse SMAJ (pad 1 cathode)
Also checks: every symbol pin exists as a pad of its footprint and vice versa; no pin is left unchecked.
Usage: python verify_nets_p07.py <project_root>
"""
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kisexpr as K  # noqa: E402

NC = None
EXPECT = {
    # E220-900T22D: 1 M0, 2 M1, 3 RXD in, 4 TXD out, 5 AUX, 6 VCC, 7 GND, 8-10 fixing (unconnected)
    "U1.1": "RADIO_M0", "U1.2": "RADIO_M1", "U1.3": "U1_RXD", "U1.4": "U1_TXD", "U1.5": "RADIO_AUX",
    "U1.6": "+VRADIO", "U1.7": "GND", "U1.8": NC, "U1.9": NC, "U1.10": NC,
    "R2.1": "U1_TXD", "R2.2": "RADIO_TXD", "R3.1": "RADIO_RXD", "R3.2": "U1_RXD",
    "C2.1": "+VRADIO", "C2.2": "GND", "C3.1": "+VRADIO", "C3.2": "GND",
    # power input: J1 JST XH (1 supply, 2 GND as PDU J4), F1, D1 SMA (1 = K), Q1 DMG2301L (1 G, 2 S, 3 D)
    "J1.1": "VIN_RAW", "J1.2": "GND", "F1.1": "VIN_RAW", "F1.2": "VIN_FUSED", "D1.1": "VIN_FUSED", "D1.2": "GND",
    "Q1.3": "VIN_FUSED", "Q1.2": "+VRADIO", "Q1.1": "Q1_GATE", "R1.1": "Q1_GATE", "R1.2": "GND",
    "Z1.1": "+VRADIO", "Z1.2": "Q1_GATE",          # zener K on source, A on gate
    "C1.1": "+VRADIO", "C1.2": "GND", "R7.1": "+VRADIO", "R7.2": "LED_PWR_A", "D2.2": "LED_PWR_A", "D2.1": "GND",
    "TP1.1": "VIN_RAW", "TP2.1": "+VRADIO", "TP3.1": "GND",
    # J2 = P06 J901 pin for pin
    "J2.1": "+3V3_OBC", "J2.2": "+3V3_OBC", "J2.3": "GND", "J2.4": "GND", "J2.5": "OBC_UART_TX", "J2.6": "OBC_UART_RX",
    "J2.7": NC, "J2.8": NC, "J2.9": NC, "J2.10": NC, "J2.11": "OBC_GPIO1", "J2.12": "OBC_GPIO2", "J2.13": "OBC_GPIO3",
    "J2.14": "GND", "J2.15": "GND", "J2.16": "GND", "J2.17": NC, "J2.18": NC, "J2.19": "GND", "J2.20": "GND",
    "C4.1": "+3V3_OBC", "C4.2": "GND",
    # J4 links: 1-2 OBC TX -> radio RXD, 3-4 OBC RX <- radio TXD, 5-6 GPIO3 <- AUX
    "J4.1": "OBC_UART_TX", "J4.2": "RADIO_RXD", "J4.3": "OBC_UART_RX", "J4.4": "RADIO_TXD",
    "J4.5": "OBC_GPIO3", "J4.6": "RADIO_AUX",
    # mode control
    "JP1.1": "OBC_GPIO1", "JP1.2": "RADIO_M0", "JP1.3": "LOGIC_3V3", "R4.1": "RADIO_M0", "R4.2": "GND",
    "JP2.1": "OBC_GPIO2", "JP2.2": "RADIO_M1", "JP2.3": "LOGIC_3V3", "R5.1": "RADIO_M1", "R5.2": "GND",
    # BAT54C: 1 A1, 2 A2, 3 common K
    "D3.1": "+3V3_OBC", "D3.2": "3V3_EXT", "D3.3": "LOGIC_3V3", "C5.1": "LOGIC_3V3", "C5.2": "GND",
    # SN74LVC1G04 DBV: 1 NC, 2 A, 3 GND, 4 Y, 5 VCC
    "U2.1": NC, "U2.2": "RADIO_AUX", "U2.3": "GND", "U2.4": "ACT_DRV", "U2.5": "LOGIC_3V3",
    "C6.1": "LOGIC_3V3", "C6.2": "GND", "R8.1": "LOGIC_3V3", "R8.2": "RADIO_AUX",
    "R6.1": "ACT_DRV", "R6.2": "LED_ACT_A", "D4.2": "LED_ACT_A", "D4.1": "GND",
    # service header
    "J3.1": "GND", "J3.2": "RADIO_TXD", "J3.3": "RADIO_RXD", "J3.4": "RADIO_AUX", "J3.5": "RADIO_M0", "J3.6": "RADIO_M1",
    "J3.7": "3V3_EXT",
    "TP4.1": "RADIO_TXD", "TP5.1": "RADIO_RXD", "TP6.1": "RADIO_AUX", "TP7.1": "RADIO_M0", "TP8.1": "RADIO_M1",
}
FORBIDDEN = {"+5V_EXP"}   # must not exist on P07


def short(n):
    return n.split("/")[-1]


def main(root):
    net = ET.parse(os.path.join(root, "06_Exports", "CubeSat_LoRa_Telemetry.net")).getroot()
    actual = {}
    for n in net.iter("net"):
        name = short(n.get("name"))
        nodes = list(n.iter("node"))
        for nd in nodes:
            key = "%s.%s" % (nd.get("ref"), nd.get("pin"))
            unconnected = name.startswith("unconnected-") or (len(nodes) == 1 and name.startswith("Net-("))
            actual[key] = NC if unconnected else name
    bad = 0
    for k, v in sorted(EXPECT.items()):
        a = actual.get(k, "MISSING")
        if a != v:
            bad += 1
            print("MISMATCH %-7s expected %-12s got %s" % (k, v, a))
    extra = sorted(set(actual) - set(EXPECT))
    for k in extra:
        bad += 1
        print("UNCHECKED pin %s on %s" % (k, actual[k]))
    for k, v in actual.items():
        if v in FORBIDDEN:
            bad += 1
            print("FORBIDDEN net", v, "on", k)
    # footprint pad sets
    fpdir = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
    proj = os.path.join(root, "01_KiCad_Project", "Libraries", "Footprints")
    pins_by_ref = {}
    for k in actual:
        r, p = k.split(".")
        pins_by_ref.setdefault(r, set()).add(p)
    for comp in net.iter("comp"):
        ref = comp.get("ref")
        fp = comp.findtext("footprint") or ""
        lib, name = fp.split(":")
        base = os.path.join(proj if lib == "P07_LoRa" else fpdir, lib + ".pretty", name + ".kicad_mod")
        tree = K.parse(open(base, encoding="utf-8").read())
        pads = {str(p[1]) for p in K.find(tree, "pad") if str(p[1]) != ""}
        if ref.startswith("H"):
            continue
        if pads != pins_by_ref.get(ref, set()):
            bad += 1
            print("PAD/PIN MISMATCH", ref, fp, sorted(pads), sorted(pins_by_ref.get(ref, set())))
    nets = {v for v in actual.values() if v}
    print("pins checked: %d, nets: %d, problems: %d" % (len(EXPECT), len(nets), bad))
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
