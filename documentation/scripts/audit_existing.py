"""Project 07 compatibility audit: READ-ONLY evidence extraction from Projects 03-06.

Run with KiCad's python (needs pcbnew):
  "C:/Program Files/KiCad/9.0/bin/python.exe" 00_Project/scripts/audit_existing.py

It never writes into Projects 03-06. Netlists are exported by kicad-cli into this project's
05_Documentation/Interface_Control_Document/evidence/ folder, together with text dumps.
"""
import os, re, subprocess, sys
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
WS = os.path.dirname(ROOT)
EV = os.path.join(ROOT, '05_Documentation', 'Interface_Control_Document', 'evidence')
CLI = r'C:\Program Files\KiCad\9.0\bin\kicad-cli.exe'
os.makedirs(EV, exist_ok=True)

PROJECTS = {
    'P03_PDU': ('CubeSat_PDU_KiCad/00_Project/CubeSat_PDU.kicad_sch', ['J1', 'J2', 'J3', 'J4', 'J5', 'U1', 'U2', 'F1', 'Q1', 'D3']),
    'P04_MAG': ('CubeSat_Magnetometer_Interface/00_Project/CubeSat_Magnetometer.kicad_sch', ['J1', 'J2', 'JP1']),
    'P05_MULTI': ('CubeSat_Multi_Sensor_Board/00_Project/CubeSat_Multi_Sensor.kicad_sch', ['J1', 'J2', 'JP1']),
    'P06_OBC': ('CubeSat_OBC_Data_Handling_Board/01_KiCad_Project/CubeSat_OBC.kicad_sch', ['J101', 'J901', 'JP901', 'F101', 'Q101', 'D101']),
}
TRACE_OBC = ['EXP_UART', 'EXP_GPIO', '+5V_EXP', '+5V_IN']


def load(xml):
    t = ET.parse(xml).getroot()
    comps = {}
    for c in t.find('components'):
        f = {x.get('name'): x.text for x in c.findall('fields/field')}
        comps[c.get('ref')] = (c.findtext('value'), c.findtext('footprint'), f.get('MPN', ''), f.get('Manufacturer', ''))
    nets = {n.get('name'): [(d.get('ref'), d.get('pin'), d.get('pinfunction')) for d in n.findall('node')] for n in t.find('nets')}
    return comps, nets


out = []
for tag, (sch, refs) in PROJECTS.items():
    xml = os.path.join(EV, tag + '_netlist.xml')
    subprocess.run([CLI, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', xml, os.path.join(WS, sch)], check=True,
                   capture_output=True)
    comps, nets = load(xml)
    out.append('=' * 70 + f'\n{tag}: {sch}  ({len(comps)} components, {len(nets)} nets)')
    for r in refs:
        v, fp, mpn, man = comps[r]
        out.append(f'\n{r}  value={v}  footprint={fp}  MPN={mpn}  mfr={man}')
        pins = sorted([(p, n) for n, nodes in nets.items() for (rr, p, _) in nodes if rr == r], key=lambda x: (len(x[0]), x[0]))
        for p, n in pins:
            out.append(f'   pin {p:>3}: {n}')
    if tag == 'P06_OBC':
        out.append('\nP06 J901 signal trace to MCU (through series parts):')
        for name, nodes in nets.items():
            if any(k in name for k in TRACE_OBC):
                out.append(f'  NET {name}: ' + ', '.join(f'{r}.{p}({f or comps[r][0]})' for r, p, f in nodes))

# P06 PCB geometry (outline, mounting holes, J901 placement)
import pcbnew
b = pcbnew.LoadBoard(os.path.join(WS, 'CubeSat_OBC_Data_Handling_Board/01_KiCad_Project/CubeSat_OBC.kicad_pcb'))
bb = b.GetBoardEdgesBoundingBox()
ox, oy = bb.GetX(), bb.GetY()
mm = pcbnew.ToMM
out.append('=' * 70 + f'\nP06 PCB: outline {mm(bb.GetWidth()):.2f} x {mm(bb.GetHeight()):.2f} mm, origin ({mm(ox):.2f},{mm(oy):.2f})')
for fp in b.GetFootprints():
    r = fp.GetReference()
    if r.startswith('H9') or r in ('J901', 'J101'):
        p = fp.GetPosition()
        out.append(f'  {r} {fp.GetFPIDAsString()} side={"top" if fp.GetLayer()==pcbnew.F_Cu else "bottom"} '
                   f'pos rel. outline=({mm(p.x-ox):.3f},{mm(p.y-oy):.3f}) rot={fp.GetOrientationDegrees()}')
        if r == 'J901':
            for pad in sorted(fp.Pads(), key=lambda q: int(q.GetNumber())):
                q = pad.GetPosition()
                out.append(f'     pad {pad.GetNumber():>2} ({mm(q.x-ox):.3f},{mm(q.y-oy):.3f}) net={pad.GetNetname()}')

# EBYTE Altium library (official), E220-400T22D footprint (manual section 3.3 covers 400/900T22D)
lib = os.path.join(ROOT, '02_Datasheets', 'EBYTE_E220_PcbLib', 'E220_PcbLib.PcbLib')
out.append('=' * 70 + '\nEBYTE PcbLib footprints: ' + ', '.join(pcbnew.FootprintEnumerate(lib)))
fp = pcbnew.FootprintLoad(lib, 'PE220-400T22D')
for pad in sorted(fp.Pads(), key=lambda q: int(q.GetNumber())):
    q, s, d = pad.GetPosition(), pad.GetSize(), pad.GetDrillSize()
    out.append(f'  pad {pad.GetNumber():>2} pos=({mm(q.x):.3f},{mm(q.y):.3f}) size={mm(s.x):.2f}x{mm(s.y):.2f} drill={mm(d.x):.2f}')

txt = '\n'.join(out) + '\n'
open(os.path.join(EV, 'audit_evidence.txt'), 'w', encoding='utf8').write(txt)
print(txt)
