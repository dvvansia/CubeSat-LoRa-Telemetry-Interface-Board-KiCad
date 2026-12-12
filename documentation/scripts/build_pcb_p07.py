"""
Project 07 PCB builder (KiCad 9 pcbnew python).

    "C:/Program Files/KiCad/9.0/bin/python.exe" build_pcb_p07.py <project_root> [--no-route] [--passes N]

1. read 06_Exports/CubeSat_LoRa_Telemetry.net (kicadxml) - the verified schematic netlist
2. 2-layer board 90.17 x 95.89 mm, M3 holes at the Project 06 positions, J2 pads at the P06 J901 pad coordinates
3. place every footprint (PLACEMENT), assign nets + schematic paths, GND pour on both layers,
   rule area under the E220 module (no tracks / vias, copper pour allowed - EBYTE layout advice)
4. save the unrouted board, export Specctra DSN, route with Freerouting CLI, import SES, fill zones, save
Coordinates: mm from the top-left board corner, y down (same convention as the Project 06 evidence).
"""
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

import pcbnew

SYS_FP = r"C:/Program Files/KiCad/9.0/share/kicad/footprints"
FREEROUTING = os.environ.get("FREEROUTING_CLI", r"<workspace>/_Tools/Freerouting/freerouting-cli.exe")
NAME = "CubeSat_LoRa_Telemetry"
OX, OY = 100.0, 100.0
BW, BH = 90.17, 95.89
HOLES = {"H1": (4.00, 4.00), "H2": (86.17, 4.00), "H3": (4.00, 91.89), "H4": (86.17, 91.89)}   # P06 [VERIFIED]
J901_PAD1 = (64.43, 88.725)       # P06 J901 pad 1, rotation -90 [VERIFIED]
# U1 origin = pin 1. Module body x -2.88..18.12, y -34.5..+1.5 around it -> body top edge on the board edge
U1_ORIGIN = (37.38, 34.5)         # body x 34.50..55.50, y 0..36.0; SMA overhangs y 0..-12.5
KEEPOUT = (34.5, 0.0, 55.5, 32.8)  # rule area: whole module footprint except the strip around pins 1-7

# ref: (x, y, rot) ; "origin" placements use the footprint origin, others the courtyard centre
PLACEMENT = {
    # power input, top-left
    "J1": (8.5, 15.0, 270), "F1": (16.0, 11.0, 0), "D1": (16.0, 17.5, 180), "Q1": (23.0, 11.0, 0),
    "R1": (22.0, 17.0, 90), "Z1": (26.0, 17.0, 90), "C1": (29.5, 11.0, 90),
    "R7": (12.0, 25.0, 0), "D2": (16.5, 25.0, 180),
    "TP1": (11.0, 31.0, 0), "TP2": (18.0, 31.0, 0), "TP3": (25.0, 31.0, 0),
    # radio interface below the module pins
    "C3": (50.08, 39.0, 0), "C2": (54.0, 41.5, 90), "R2": (45.0, 40.5, 90), "R3": (42.5, 40.5, 90),
    # mode control, left-middle
    "R4": (37.4, 40.5, 90), "R5": (39.95, 40.5, 90), "JP1": (30.0, 46.0, 0), "JP2": (25.0, 46.0, 0),
    # logic supply + ACT LED, right-middle
    "D3": (64.0, 52.0, 0), "C5": (68.5, 52.0, 90), "U2": (64.0, 59.0, 0), "C6": (68.5, 59.0, 90),
    "R8": (59.5, 59.0, 90), "R6": (72.0, 59.0, 0), "D4": (76.5, 59.0, 180),
    # OBC link
    "J4": (52.0, 72.0, 0), "C4": (69.0, 84.0, 0),
    # service header + signal test points, right
    "J3": (82.5, 30.0, 0),
    "TP4": (66.0, 22.0, 0), "TP5": (66.0, 28.0, 0), "TP6": (66.0, 34.0, 0), "TP7": (72.0, 22.0, 0), "TP8": (72.0, 28.0, 0),
}
REF_AT = {"H1": (4.0, 9.5), "H2": (86.17, 9.5), "R4": (37.4, 44.0), "R5": (39.95, 44.0), "R3": (42.5, 44.0),
          "R2": (45.0, 44.0), "D4": (76.5, 61.5), "C2": (56.8, 41.5)}
POWER_NETS = ["+VRADIO", "/POWER_INPUT_PROTECTION/VIN_RAW", "/POWER_INPUT_PROTECTION/VIN_FUSED"]


def mm(v):
    return pcbnew.FromMM(v)


def V(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def read_netlist(path):
    t = ET.parse(path).getroot()
    comps = {}
    for c in t.iter("comp"):
        sp = c.find("sheetpath")
        props = {p.get("name"): p.get("value", "") for p in c.findall("property")}
        comps[c.get("ref")] = dict(fp=c.findtext("footprint"), value=c.findtext("value"),
                                   path=sp.get("tstamps") + c.findtext("tstamps"), sheet=sp.get("names"), props=props)
    nets, pad_net = {}, {}
    for n in t.iter("net"):
        name = n.get("name")
        nodes = [(x.get("ref"), x.get("pin")) for x in n.iter("node")]
        nets[name] = nodes
        for k in nodes:
            pad_net[k] = name
    return comps, nets, pad_net


def setup_board(board):
    board.SetCopperLayerCount(2)
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    ds.m_TrackMinWidth = mm(0.2)
    ds.m_MinClearance = mm(0.2)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_ViasMinAnnularWidth = mm(0.13)
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_CopperEdgeClearance = mm(0.5)
    ds.m_HoleClearance = mm(0.25)
    ds.m_HoleToHoleMin = mm(0.25)
    ds.m_SilkClearance = mm(0.0)
    ds.SetBoardThickness(mm(1.6))
    ns = ds.m_NetSettings
    nc = ns.GetDefaultNetclass()
    nc.SetClearance(mm(0.25))
    nc.SetTrackWidth(mm(0.25))
    nc.SetViaDiameter(mm(0.7))
    nc.SetViaDrill(mm(0.35))
    pw = pcbnew.NETCLASS("Power")
    pw.SetClearance(mm(0.25))
    pw.SetTrackWidth(mm(0.5))
    pw.SetViaDiameter(mm(0.9))
    pw.SetViaDrill(mm(0.45))
    ns.SetNetclass("Power", pw)
    for n in POWER_NETS:
        ns.SetNetclassPatternAssignment(n, "Power")


def seg(board, a, b, layer, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(*a))
    s.SetEnd(V(*b))
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    board.Add(s)


def outline(board):
    pts = [(0, 0), (BW, 0), (BW, BH), (0, BH)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        seg(board, a, b, pcbnew.Edge_Cuts)


def load_fp(root, lib_id):
    lib, name = lib_id.split(":")
    path = (os.path.join(root, "01_KiCad_Project", "Libraries", "Footprints", lib + ".pretty") if lib == "P07_LoRa"
            else os.path.join(SYS_FP, lib + ".pretty"))
    m = pcbnew.FootprintLoad(path, name)
    if m is None:
        raise RuntimeError("cannot load " + lib_id)
    m.SetFPID(pcbnew.LIB_ID(lib, name))
    return m


def place_all(board, root, comps, nets, pad_net):
    netinfo = {}
    for name in sorted(nets):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni
    fps = {}
    for ref, c in sorted(comps.items()):
        m = load_fp(root, c["fp"])
        m.SetReference(ref)
        m.SetValue(c["value"])
        m.SetPath(pcbnew.KIID_PATH(c["path"]))
        m.SetSheetname(c["sheet"].strip("/"))
        m.SetSheetfile(c["props"].get("Sheetfile", ""))
        board.Add(m)
        if ref in HOLES:
            m.SetPosition(V(*HOLES[ref]))
        elif ref == "J2":
            m.SetOrientationDegrees(-90)
            m.SetPosition(V(*J901_PAD1))
        elif ref == "U1":
            m.SetPosition(V(*U1_ORIGIN))
        else:
            x, y, rot = PLACEMENT[ref]
            m.SetOrientationDegrees(rot)
            m.SetPosition(V(x, y))
            cy = m.GetCourtyard(pcbnew.F_CrtYd)
            if not cy.IsEmpty():
                c0 = cy.BBox().Centre()
                m.Move(pcbnew.VECTOR2I(V(x, y).x - c0.x, V(x, y).y - c0.y))
        for p in m.Pads():
            k = (ref, p.GetNumber())
            if k in pad_net:
                p.SetNet(netinfo[pad_net[k]])
        fps[ref] = m
        rf = m.Reference()
        if ref[0] in "RCDQZFT" or ref.startswith("JP"):
            rf.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
            rf.SetTextThickness(mm(0.12))
        if ref in REF_AT:
            rf.SetTextAngleDegrees(0)
            rf.SetPosition(V(*REF_AT[ref]))
    return fps, netinfo


def add_gnd(board, netinfo, layer):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(netinfo["GND"])
    ol = z.Outline()
    ol.NewOutline()
    for (x, y) in ((0.3, 0.3), (BW - 0.3, 0.3), (BW - 0.3, BH - 0.3), (0.3, BH - 0.3)):
        ol.Append(mm(OX + x), mm(OY + y))
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)   # SMD solid, THT thermal
    z.SetThermalReliefGap(mm(0.4))
    z.SetThermalReliefSpokeWidth(mm(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName("GND_" + board.GetLayerName(layer))
    z.SetAssignedPriority(0)
    board.Add(z)


def add_stitching(board, netinfo, fps, pitch=6.0, clear=1.6):
    """GND vias on a grid wherever no pad, courtyard or the module rule area is near (ties F/B pours together)."""
    boxes = []
    for m in fps.values():
        cy = m.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if not cy.IsEmpty() else m.GetBoundingBox(False, False)
        boxes.append((pcbnew.ToMM(bb.GetLeft()) - OX - clear, pcbnew.ToMM(bb.GetTop()) - OY - clear,
                      pcbnew.ToMM(bb.GetRight()) - OX + clear, pcbnew.ToMM(bb.GetBottom()) - OY + clear))
    for t in board.GetDrawings():
        if isinstance(t, pcbnew.PCB_TEXT):
            bb = t.GetBoundingBox()
            boxes.append((pcbnew.ToMM(bb.GetLeft()) - OX - 0.8, pcbnew.ToMM(bb.GetTop()) - OY - 0.8,
                          pcbnew.ToMM(bb.GetRight()) - OX + 0.8, pcbnew.ToMM(bb.GetBottom()) - OY + 0.8))
    x1, y1, x2, y2 = KEEPOUT
    boxes.append((x1 - 1, y1 - 1, x2 + 1, y2 + 1))
    n = 0
    y = 3.0
    while y < BH - 2.5:
        x = 3.0
        while x < BW - 2.5:
            if not any(a <= x <= c and b <= y <= d for a, b, c, d in boxes):
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(V(x, y))
                v.SetWidth(mm(0.7))
                v.SetDrill(mm(0.35))
                v.SetNet(netinfo["GND"])
                v.SetLocked(True)
                board.Add(v)
                n += 1
            x += pitch
        y += pitch
    print("GND stitching vias:", n)


def add_keepout(board):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetDoNotAllowCopperPour(False)
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu)
    ls.AddLayer(pcbnew.B_Cu)
    z.SetLayerSet(ls)
    ol = z.Outline()
    ol.NewOutline()
    x1, y1, x2, y2 = KEEPOUT
    for (x, y) in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        ol.Append(mm(OX + x), mm(OY + y))
    z.SetZoneName("E220_NO_TRACKS_VIAS")
    board.Add(z)


def silk(board):
    def txt(s, x, y, size=1.0, layer=pcbnew.F_SilkS):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetPosition(V(x, y))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(0.15 if size >= 1 else 0.12))
        board.Add(t)
    txt("P07 LoRa TELEMETRY IF rev0.1", 20.0, 84.0, 1.2)
    txt("NOT FLIGHT QUALIFIED - NOT RF TESTED", 20.0, 86.5, 0.9)
    txt("868.125 MHz / 13 dBm / <=25 mW ERP / 1% DC", 45.0, 64.0, 0.9)
    txt("3.0-5.5V IN", 8.5, 7.0, 0.9)
    txt("J4: 1-2 TX  3-4 RX  5-6 AUX", 52.0, 77.5, 0.8)
    txt("JP1 M0  JP2 M1: open=LOW 1-2=OBC 2-3=HIGH", 27.0, 52.5, 0.8)
    txt("J2 = P06 J901 (pin 1 = square)", 52.0, 94.3, 0.8)
    txt("ANT ^", 58.6, 2.5, 0.9)


def courtyard_overlaps(fps):
    items = [(r, m.GetCourtyard(pcbnew.F_CrtYd).BBox()) for r, m in fps.items()
             if not m.GetCourtyard(pcbnew.F_CrtYd).IsEmpty()]
    return [(a, b) for i, (a, ba) in enumerate(items) for (b, bb) in items[i + 1:] if ba.Intersects(bb)]


def check_fixed(fps):
    """Mechanical cross-checks against the Project 06 evidence."""
    p06 = {1: (64.43, 88.725), 2: (64.43, 91.265), 3: (61.89, 88.725), 20: (41.57, 91.265)}
    for n, (x, y) in p06.items():
        pad = [p for p in fps["J2"].Pads() if p.GetNumber() == str(n)][0]
        px, py = pcbnew.ToMM(pad.GetPosition().x) - OX, pcbnew.ToMM(pad.GetPosition().y) - OY
        assert abs(px - x) < 0.005 and abs(py - y) < 0.005, ("J2 pad", n, px, py)
    for r, (x, y) in HOLES.items():
        px, py = pcbnew.ToMM(fps[r].GetPosition().x) - OX, pcbnew.ToMM(fps[r].GetPosition().y) - OY
        assert abs(px - x) < 0.005 and abs(py - y) < 0.005, (r, px, py)
    print("J2 pads 1/2/3/20 and H1-H4 match the Project 06 coordinates")


def build(root):
    kp = os.path.join(root, "01_KiCad_Project")
    comps, nets, pad_net = read_netlist(os.path.join(root, "06_Exports", NAME + ".net"))
    path = os.path.join(kp, NAME + "_unrouted.kicad_pcb")
    board = pcbnew.NewBoard(path)
    setup_board(board)
    outline(board)
    fps, netinfo = place_all(board, root, comps, nets, pad_net)
    check_fixed(fps)
    ov = courtyard_overlaps(fps)
    print("courtyard bbox overlaps:", ov)
    add_gnd(board, netinfo, pcbnew.F_Cu)
    add_gnd(board, netinfo, pcbnew.B_Cu)
    add_keepout(board)
    silk(board)
    add_stitching(board, netinfo, fps)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(path)
    print("saved", path)
    return path


def route(root, passes):
    kp = os.path.join(root, "01_KiCad_Project")
    src = os.path.join(kp, NAME + "_unrouted.kicad_pcb")
    out = os.path.join(kp, NAME + ".kicad_pcb")
    work = os.path.join(root, "05_Documentation", "PCB_Layout", "Freerouting")
    os.makedirs(work, exist_ok=True)
    dsn, ses = os.path.join(work, NAME + ".dsn"), os.path.join(work, NAME + ".ses")
    board = pcbnew.LoadBoard(src)
    if not pcbnew.ExportSpecctraDSN(board, dsn):
        raise RuntimeError("DSN export failed")
    if os.path.exists(ses):
        os.remove(ses)
    t0 = time.time()
    with open(os.path.join(work, "freerouting.log"), "w", encoding="utf-8") as log:
        subprocess.run([FREEROUTING, "-de", dsn, "-do", ses, "-mp", str(passes)], stdout=log,
                       stderr=subprocess.STDOUT, check=False)
    print("freerouting %.0f s" % (time.time() - t0))
    if not os.path.exists(ses) or not pcbnew.ImportSpecctraSES(board, ses):
        raise RuntimeError("SES import failed, see freerouting.log")
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(out)
    merge_project(kp)
    # keep the intermediate unrouted board out of the KiCad project folder
    for ext in ("kicad_pcb", "kicad_pro", "kicad_prl"):
        f = os.path.join(kp, NAME + "_unrouted." + ext)
        if os.path.exists(f):
            os.replace(f, os.path.join(work, NAME + "_unrouted." + ext))
    print("saved", out)


def merge_project(kp):
    """pcbnew stored the board rules / net classes in the unrouted board's .kicad_pro: copy them into the main
    project file (the schematic sheet list written by gen_p07.py is kept)."""
    import json
    src = json.load(open(os.path.join(kp, NAME + "_unrouted.kicad_pro"), encoding="utf-8"))
    dst_path = os.path.join(kp, NAME + ".kicad_pro")
    dst = json.load(open(dst_path, encoding="utf-8"))
    for k in ("board", "net_settings"):
        dst[k] = src[k]
    json.dump(dst, open(dst_path, "w", encoding="utf-8"), indent=2)


if __name__ == "__main__":
    r = sys.argv[1]
    build(r)
    if "--no-route" not in sys.argv:
        n = int(sys.argv[sys.argv.index("--passes") + 1]) if "--passes" in sys.argv else 20
        route(r, n)
