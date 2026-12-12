"""Project library of Project 07 (CubeSat LoRa Telemetry Interface Board).

Writes (relative to 01_KiCad_Project):
  Libraries/Symbols/P07_LoRa.kicad_sym
      E220-900T22D   EBYTE LoRa UART module, DIP version with SMA-K.
                     Pins from the EBYTE E220 user manual EN 2025, T22D pin table (p.13):
                     1 M0 in, 2 M1 in, 3 RXD in, 4 TXD out, 5 AUX out, 6 VCC, 7 GND, 8-10 fixing holes.
  Libraries/Footprints/P07_LoRa.pretty/EBYTE_E220-900T22D.kicad_mod
      Origin = pin 1. Pins 1-7 on a 2.54 mm row along +X. Module body 21.0 x 36.0 mm (manual p.13):
      X -2.88 .. 18.12, Y -34.5 .. +1.5 (pin row 1.5 mm from the body edge).
      Fixing pads 8-10 on Y = -31.5 (3.0 mm from the SMA-end edge). Their X position differs by 0.27 mm between the
      manual drawing (10: 0.62, 9: 3.16, 8: 5.70) and EBYTE's Altium library PE220-400T22D (0.35 / 2.89 / 5.43):
      the midpoint is used (0.485 / 3.025 / 5.565) with a 1.3 mm drill that covers both (decision ED-12).
      SMA-K connector: centre X = 12.72, body protrudes from Y -34.5 to -47.0 (6.2 mm wide) - courtyard includes it.
      Pins 1-7: 1.0 mm drill (Samtec SSW .025" square tail, recommended hole 1.02 mm), pad 1.6 x 2.0 mm.
Usage: python gen_lib_p07.py <project_root>
"""
import os
import sys
import uuid

NS = uuid.UUID("4c1e7f52-3b9a-4f0e-a1d2-0e7b9c5d2a17")
LIB = "P07_LoRa"


def u(*p):
    return str(uuid.uuid5(NS, "/".join(map(str, p))))


def font(sz=1.27):
    return "(effects (font (size %s %s)))" % (sz, sz)


def prop(name, val, x, y, hide=False, just=None):
    e = "(effects (font (size 1.27 1.27))%s%s)" % (" (justify %s)" % just if just else "", " (hide yes)" if hide else "")
    return '\t\t(property "%s" "%s" (at %s %s 0) %s)\n' % (name, val, x, y, e)


def pin(etype, x, y, ang, name, num, length=2.54):
    return ('\t\t\t(pin %s line (at %s %s %s) (length %s) (name "%s" %s) (number "%s" %s))\n'
            % (etype, x, y, ang, length, name, font(), num, font()))


def build_symbols():
    out = "(kicad_symbol_lib\n\t(version 20241209)\n\t(generator \"p07_gen_lib\")\n\t(generator_version \"9.0\")\n"
    name = "E220-900T22D"
    s = '\t(symbol "%s" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n' % name
    s += prop("Reference", "U", -12.7, 13.97, just="left")
    s += prop("Value", name, -12.7, -13.97, just="left")
    s += prop("Footprint", LIB + ":EBYTE_E220-900T22D", 0, 0, hide=True)
    s += prop("Datasheet", "https://www.cdebyte.com/products/E220-900T22D", 0, 0, hide=True)
    s += prop("Description", "EBYTE E220-900T22D LoRa UART module (LLCC68), 850-930 MHz, 22 dBm max, SMA-K, "
              "2.3/2.6-5.5 V supply, 3.3 V logic, DIP 2.54 mm", 0, 0, hide=True)
    s += prop("ki_keywords", "LoRa UART module EBYTE E220 LLCC68 868MHz", 0, 0, hide=True)
    s += prop("ki_fp_filters", "EBYTE*E220*", 0, 0, hide=True)
    s += '\t\t(symbol "%s_0_1"\n' % name
    s += "\t\t\t(rectangle (start -10.16 11.43) (end 10.16 -11.43) (stroke (width 0.254) (type default)) (fill (type background)))\n"
    s += '\t\t\t(text "ANT: SMA-K" (at 5.08 8.89 0) (effects (font (size 1 1))))\n'
    s += "\t\t)\n"
    s += '\t\t(symbol "%s_1_1"\n' % name
    s += pin("input", -12.7, 5.08, 0, "M0", "1")
    s += pin("input", -12.7, 2.54, 0, "M1", "2")
    s += pin("input", -12.7, 0, 0, "RXD", "3")
    s += pin("output", -12.7, -2.54, 0, "TXD", "4")
    s += pin("output", -12.7, -5.08, 0, "AUX", "5")
    s += pin("power_in", 0, 13.97, 270, "VCC", "6")
    s += pin("power_in", 0, -13.97, 90, "GND", "7")
    s += pin("passive", 12.7, -2.54, 180, "FIX8", "8")
    s += pin("passive", 12.7, -5.08, 180, "FIX9", "9")
    s += pin("passive", 12.7, -7.62, 180, "FIX10", "10")
    s += "\t\t)\n\t\t(embedded_fonts no)\n\t)\n"
    return out + s + ")\n"


def line(x1, y1, x2, y2, layer, w, tag):
    return '\t(fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width %s) (type solid)) (layer "%s") (uuid "%s"))\n' % (
        x1, y1, x2, y2, w, layer, u(tag, x1, y1, x2, y2, layer))


def poly(pts, layer, w, tag):
    return "".join(line(*pts[i], *pts[(i + 1) % len(pts)], layer, w, tag) for i in range(len(pts)))


# geometry (mm), see module docstring
BODY = (-2.88, -34.5, 18.12, 1.5)
SMA_X, SMA_W, SMA_END = 12.72, 6.2, -47.0
PINS = [(str(i + 1), i * 2.54, 0.0) for i in range(7)]
FIX_MANUAL = {"10": 0.62, "9": 3.16, "8": 5.70}
FIX_LIB = {"10": 0.35, "9": 2.89, "8": 5.43}
FIX_Y = -31.5
FIX = [(n, round((FIX_MANUAL[n] + FIX_LIB[n]) / 2, 3), FIX_Y) for n in ("8", "9", "10")]


def footprint():
    name = "EBYTE_E220-900T22D"
    s = ('(footprint "%s"\n\t(version 20241229)\n\t(generator "p07_gen_lib")\n\t(generator_version "9.0")\n'
         '\t(layer "F.Cu")\n'
         '\t(descr "EBYTE E220-900T22D LoRa module, DIP 7+3 pins 2.54 mm, 21 x 36 mm, SMA-K overhang 12.5 mm. '
         'Pins 1-7 per manual p.13; fixing pads 8-10 midway between manual drawing and EBYTE PcbLib (0.27 mm apart), '
         '1.3 mm drill. Fit in Samtec SSW-107-01-G-S + SSW-103-01-G-S sockets. No tracks/vias under the module (EBYTE).")\n'
         '\t(tags "EBYTE E220 LoRa module DIP SMA")\n'
         '\t(property "Reference" "REF**" (at 7.62 3.5 0) (layer "F.SilkS") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))\n'
         '\t(property "Value" "%s" (at 7.62 -17 0) (layer "F.Fab") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))\n'
         '\t(attr through_hole)\n') % (name, u("ref"), name, u("val"))
    for num, x, y in PINS:
        shape = "rect" if num == "1" else "oval"
        zc = " (zone_connect 2)" if num == "7" else ""      # GND pin: solid to the pours (both layers)
        s += ('\t(pad "%s" thru_hole %s (at %.3f %.3f) (size 1.6 2.0) (drill 1.0) (layers "*.Cu" "*.Mask") '
              '(remove_unused_layers no)%s (uuid "%s"))\n') % (num, shape, x, y, zc, u("pad", num))
    for num, x, y in FIX:
        s += ('\t(pad "%s" thru_hole circle (at %.3f %.3f) (size 2.0 2.0) (drill 1.3) (layers "*.Cu" "*.Mask") '
              '(remove_unused_layers no) (uuid "%s"))\n') % (num, x, y, u("pad", num))
    x1, y1, x2, y2 = BODY
    sx1, sx2 = SMA_X - SMA_W / 2, SMA_X + SMA_W / 2
    # fab: body + SMA
    s += poly([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], "F.Fab", 0.1, "fab")
    s += poly([(sx1, y1), (sx1, SMA_END), (sx2, SMA_END), (sx2, y1)][:4], "F.Fab", 0.1, "fabsma")
    # silk: body outline 0.11 mm outside, pin-1 marker
    o = 0.11
    # sides + pin-row edge only: the SMA-end edge sits on the board edge (no silk there)
    s += line(x1 - o, y1 + 0.5, x1 - o, y2 + o, "F.SilkS", 0.12, "silkl")
    s += line(x2 + o, y1 + 0.5, x2 + o, y2 + o, "F.SilkS", 0.12, "silkr")
    s += line(x1 - o, y2 + o, x2 + o, y2 + o, "F.SilkS", 0.12, "silkb")
    s += line(-1.2, 2.4, 1.2, 2.4, "F.SilkS", 0.12, "pin1")
    # courtyard: body + SMA, 0.25 mm margin
    m = 0.25
    s += poly([(x1 - m, y2 + m), (x2 + m, y2 + m), (x2 + m, y1 - m), (sx2 + m, y1 - m), (sx2 + m, SMA_END - m),
               (sx1 - m, SMA_END - m), (sx1 - m, y1 - m), (x1 - m, y1 - m)], "F.CrtYd", 0.05, "crt")
    s += '\t(fp_text user "ANT SMA-K" (at %.2f %.2f 0) (layer "F.Fab") (uuid "%s") (effects (font (size 0.8 0.8) (thickness 0.12))))\n' % (
        SMA_X, (y1 + SMA_END) / 2, u("ant"))
    s += '\t(fp_text user "NO TRACKS/VIAS UNDER MODULE" (at 7.62 -12 0) (layer "F.Fab") (uuid "%s") (effects (font (size 0.8 0.8) (thickness 0.12))))\n' % u("ko")
    s += '\t(fp_text user "${REFERENCE}" (at 7.62 -20 0) (layer "F.Fab") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))\n' % u("fabref")
    return name, s + "\t(embedded_fonts no)\n)\n"


def main(root):
    lib = os.path.join(root, "01_KiCad_Project", "Libraries")
    os.makedirs(os.path.join(lib, "Symbols"), exist_ok=True)
    pretty = os.path.join(lib, "Footprints", LIB + ".pretty")
    os.makedirs(pretty, exist_ok=True)
    with open(os.path.join(lib, "Symbols", LIB + ".kicad_sym"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(build_symbols())
    name, txt = footprint()
    with open(os.path.join(pretty, name + ".kicad_mod"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(txt)
    # self-check against both EBYTE sources
    for n, x, y in FIX:
        dm, dl = abs(x - FIX_MANUAL[n]), abs(x - FIX_LIB[n])
        assert dm <= 0.14 and dl <= 0.14 and (1.3 - 0.635 * 1.414) / 2 >= max(dm, dl) - 0.01, n
        print("pad %-2s x=%.3f  |manual %.3f| |PcbLib %.3f|" % (n, x, dm, dl))
    print("library written:", LIB)


if __name__ == "__main__":
    main(sys.argv[1])
