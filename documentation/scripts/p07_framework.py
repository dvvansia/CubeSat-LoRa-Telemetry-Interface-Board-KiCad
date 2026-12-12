"""Schematic-writing framework for Project 07 (KiCad 9 S-expression output).

Adapted copy of the generic part of the Project 06 generator (CubeSat_OBC_Data_Handling_Board/05_Documentation/
scripts/gen_obc.py: Part / Sheet classes, pin-stub wiring, label merging). Project 06 itself is not modified.
Every pin end point is computed from the library pin data; each pin gets a short wire stub ending on a net label,
a hierarchical label, a power symbol or a no-connect flag.
"""
import json
import math
import os
import sys
import uuid as _uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kisexpr as K  # noqa: E402

PROJECT = "CubeSat_LoRa_Telemetry"
DATE = "2026-12-11"
REV = "0.1"
COMPANY = "Educational bench design - NOT flight qualified, NOT RF tested"
NS = _uuid.UUID("9a4d2c61-7e15-4b83-b0f2-3c8e1a5d7f20")
POWER = {"+VRADIO": ("power", "VCC"), "+3V3_OBC": ("power", "+3V3"), "LOGIC_3V3": ("power", "+3V3"),
         "GND": ("power", "GND")}
SRC = {}   # net -> key of the sheet that drives it (hierarchical label shapes)

def uid(*parts):
    return str(_uuid.uuid5(NS, "/".join(str(p) for p in parts)))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def f(v):
    return K.fmt(float(v))


def eff(justify=None, hide=False, size=1.27, bold=False):
    s = "(effects (font (size %s %s)%s)" % (f(size), f(size), " (bold yes)" if bold else "")
    if justify:
        s += " (justify %s)" % justify
    if hide:
        s += " (hide yes)"
    return s + ")"


def rnd(p):
    return (round(p[0], 4), round(p[1], 4))


ROOT_UUID = uid("root")

class Part:
    def __init__(self, sheet, lib_id, ref, value, x, y, rot, mirror, flat, fields):
        self.sheet, self.lib_id, self.ref, self.value = sheet, lib_id, ref, value
        self.x, self.y, self.rot, self.mirror = x, y, rot, mirror
        self.flat, self.fields = flat, fields
        self.pin_data = K.pins(flat)
        self.dnp = False

    def p(self, num):
        px, py, _, _, _ = self.pin_data[str(num)]
        if self.mirror:
            px = -px
        dx, dy = K.xform(px, py, self.rot)
        return rnd((self.x + dx, self.y + dy))

    def outward(self, num):
        """Unit vector (schematic coords) pointing away from the body at this pin."""
        _, _, ang, _, _ = self.pin_data[str(num)]
        vx, vy = -math.cos(math.radians(ang)), -math.sin(math.radians(ang))
        if self.mirror:
            vx = -vx
        dx, dy = K.xform(vx, vy, self.rot)
        return (round(dx), round(dy))


def dir_angle(d):
    """schematic direction vector -> label angle (0 right, 90 up, 180 left, 270 down)."""
    return {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[d]


class Sheet:
    def __init__(self, key, filename, title, paper="A3", page="1"):
        self.key, self.filename, self.title, self.paper, self.page = key, filename, title, paper, page
        self.parts, self.wires, self.labels, self.texts, self.rects, self.sheets, self.ncs = [], [], [], [], [], [], []
        self.libs = {}
        self.pwr_count = 0
        self.path = "/" + ROOT_UUID if key == "root" else None
        self.uuid = ROOT_UUID if key == "root" else uid("sheetfile", key)
        self.nets = set()
        self.hier = set()
        self.used_pts = {}
        self.pwr_pins = []

    # ---------------------------------------------------------------- placement
    def part(self, lib, name, ref, value, x, y, rot=0, mirror=False, fp=None, fields=None,
             ref_at=None, val_at=None, dnp=False, hide_value=False):
        flat = K.flat_symbol(lib, name)
        lib_id = lib + ":" + name
        self.libs[lib_id] = flat
        props = {p[1]: p[2] for p in K.find(flat, "property")}
        flds = {"Reference": ref, "Value": value,
                "Footprint": fp if fp is not None else props.get("Footprint", ""),
                "Datasheet": props.get("Datasheet", ""), "Description": props.get("Description", "")}
        if fields:
            flds.update(fields)
        pt = Part(self, lib_id, ref, value, x, y, rot, mirror, flat, flds)
        pt.dnp = dnp
        pt.hide_value = hide_value
        if ref_at is None or val_at is None:
            xs = [pt.p(n)[0] for n in pt.pin_data] or [x]
            ys = [pt.p(n)[1] for n in pt.pin_data] or [y]
            two = len(pt.pin_data) <= 2 and not ref.startswith("#")
            if two and max(ys) - min(ys) > max(xs) - min(xs) and sum(xs) / len(xs) > x + 0.5:
                ref_at = ref_at or (x - 3.81, y - 1.27)            # pins exit right: fields on the left
                val_at = val_at or (x - 3.81, y + 1.27)
                pt.just = "right"
            elif two and max(ys) - min(ys) > max(xs) - min(xs):    # vertical 2-pin part
                ref_at = ref_at or (x + 2.54, y - 1.27)
                val_at = val_at or (x + 2.54, y + 1.27)
                pt.just = "left"
            elif two:                                               # horizontal 2-pin part
                ref_at = ref_at or (x, y - 3.81)
                val_at = val_at or (x, y + 3.81)
                pt.just = None
            else:
                dirs = {pt.outward(n) for n in pt.pin_data}
                top, bot = (0, -1) in dirs, (0, 1) in dirs
                if not top:                       # both fields above the body
                    ref_at = ref_at or (min(xs) + 2.54, min(ys) - 6.35)
                    val_at = val_at or (min(xs) + 2.54, min(ys) - 3.81)
                elif not bot:                     # both fields below the body
                    ref_at = ref_at or (min(xs) + 2.54, max(ys) + 3.81)
                    val_at = val_at or (min(xs) + 2.54, max(ys) + 6.35)
                else:                             # pins on all sides: use the free corners
                    ref_at = ref_at or (min(xs), min(ys) - 1.27)
                    val_at = val_at or (min(xs), max(ys) + 2.54)
                    pt.just = "right"
                    pt.ref_at, pt.val_at = ref_at, val_at
                    self.parts.append(pt)
                    return pt
                pt.just = "left"
        else:
            pt.just = "left"
        pt.ref_at, pt.val_at = ref_at, val_at
        self.parts.append(pt)
        return pt

    def power(self, net, x, y, d):
        """Place a power symbol whose graphic points in direction d at (x, y)."""
        lib, name = POWER[net]
        self.pwr_count += 1
        ref = "#PWR%s%02d" % (self.page, self.pwr_count)
        a = dir_angle(d)
        base = 270 if name == "GND" else 90
        rot = (a - base) % 360
        tx, ty = x + d[0] * (4.4 if name == "GND" else 3.2), y + d[1] * (4.4 if name == "GND" else 3.2)
        pt = self.part(lib, name, ref, net, x, y, rot=rot, ref_at=(x, y), val_at=(tx, ty))
        pt.just = None
        return pt

    def pwr_flag(self, net, x, y):
        """PWR_FLAG on a stub going up from (x, y) and the net attached there."""
        self.pwr_count += 1
        ref = "#FLG%s%02d" % (self.page, self.pwr_count)
        pt = self.part("power", "PWR_FLAG", ref, "PWR_FLAG", x, y, ref_at=(x, y - 1.9), val_at=(x, y - 4.2))
        pt.just = None
        return pt

    # ---------------------------------------------------------------- connections
    def conn(self, pt, num, net, length=2.54):
        a = pt.p(num)
        if self.used_pts.get(a) == net:          # stacked pins (same net, same point): wire once
            return
        self.used_pts[a] = net
        if net == "NC":
            self.ncs.append(a)
            return
        d = pt.outward(num)
        if net in POWER:
            if d[1] == 0:                         # horizontal pin: stub, then an upright symbol
                b = rnd((a[0] + d[0] * max(length, 7.62), a[1]))
                self.wire(a, b)
                self.power(net, b[0], b[1], (0, 1) if POWER[net][1] == "GND" else (0, -1))
            else:
                self.pwr_pins.append((self.power(net, a[0], a[1], d), net, a, d))
            self.nets.add(net)
            return
        if net is None:                           # wired explicitly by the sheet builder
            return
        b = rnd((a[0] + d[0] * length, a[1] + d[1] * length))
        self.wire(a, b)
        self.label(net, b, dir_angle(d))

    def connect(self, pt, nets):
        missing = set(pt.pin_data) - set(str(k) for k in nets)
        assert not missing, "%s: pins without a net %s" % (pt.ref, sorted(missing))
        nets = {str(k): v for k, v in nets.items()}
        P = {n: pt.p(n) for n in nets}
        D = {n: pt.outward(n) for n in nets}
        is_lab = lambda v: v not in POWER and v not in (None, "NC")
        # --- horizontal rail pins: grouped per (side, net), one bus and one symbol per group
        groups = {}
        for n, v in nets.items():
            if v in POWER and D[n][1] == 0:
                groups.setdefault((D[n], P[n][0], v), []).append(n)
        side_len = {}
        for (d, tx, v), ns in groups.items():
            ys = [P[n][1] for n in ns]
            need = 7.62
            for n2, v2 in nets.items():
                if is_lab(v2) and D[n2] == d and abs(P[n2][0] - tx) < 0.01 and \
                        min(ys) - 5.1 < P[n2][1] < max(ys) + 5.1:
                    need = max(need, 2.54 + 1.5 + 1.15 * len(str(v2)) + 2.54)
            side_len[(d, tx)] = max(side_len.get((d, tx), 0), math.ceil(need / 2.54) * 2.54)
        done = set()
        for (d, tx, v), ns in groups.items():
            L = side_len[(d, tx)] + (5.08 if POWER[v][1] == "GND" and len([g for g in groups if g[:2] == (d, tx)]) > 1 else 0)
            ends = []
            for n in sorted(ns, key=lambda n: P[n][1]):
                a = P[n]
                if self.used_pts.get(a) == v:
                    continue
                self.used_pts[a] = v
                e = rnd((a[0] + d[0] * L, a[1]))
                self.wire(a, e)
                ends.append(e)
            for e1, e2 in zip(ends, ends[1:]):
                self.wire(e1, e2)
            if ends:
                gnd = POWER[v][1] == "GND"
                e = ends[-1] if gnd else ends[0]
                self.power(v, e[0], e[1], (0, 1) if gnd else (0, -1))
                self.nets.add(v)
            done.update(ns)
        for num, net in nets.items():
            if num in done:
                continue
            length = 2.54
            if is_lab(net) and D[num][0] == 0:
                for n2, net2 in nets.items():          # label next to a rail symbol on the same side
                    b = P[n2]
                    if net2 in POWER and D[n2] == D[num] and b != P[num] and \
                            abs(b[0] - P[num][0]) + abs(b[1] - P[num][1]) < 2.6:
                        length = 10.16
            self.conn(pt, num, net, length)

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            if a != b:
                self.wires.append((rnd(a), rnd(b)))

    def label(self, name, p, rot):
        self.labels.append((name, p[0], p[1], rot))
        self.nets.add(name)

    def text(self, s, x, y, size=1.27, bold=False):
        self.texts.append((s, x, y, size, bold))

    def rect(self, x1, y1, x2, y2, title=None):
        self.rects.append((x1, y1, x2, y2))
        if title:
            self.text(title, x1 + 1.27, y1 + 1.27, size=1.5, bold=True)

    # ---------------------------------------------------------------- output
    def junctions(self):
        cnt = {}
        for a, b in self.wires:
            for p in (a, b):
                cnt[p] = cnt.get(p, 0) + 1
        return sorted(p for p, c in cnt.items() if c >= 3)

    def merge_facing_labels(self):
        """Two labels of the same local net that face each other along one axis -> one wire
        plus a single label at its midpoint (avoids text collisions between series parts)."""
        vec = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}
        obst = set()
        for a, b in self.wires:
            obst.add(a)
            obst.add(b)
        for pt in self.parts:
            for n in pt.pin_data:
                obst.add(pt.p(n))
        for (nm, x, y, r) in self.labels:
            obst.add(rnd((x, y)))
        by = {}
        for i, lab in enumerate(self.labels):
            by.setdefault(lab[0], []).append(i)
        drop = set()
        pairs = []
        for name, idx in by.items():
            pairs += [(name, (i, j)) for k, i in enumerate(idx) for j in idx[k + 1:]]
        for name, idx in pairs:
            if drop & set(idx):
                continue
            (_, ax, ay, ar), (_, bx, by_, br) = self.labels[idx[0]], self.labels[idx[1]]
            dx, dy = bx - ax, by_ - ay
            if abs(dx) > 1e-6 and abs(dy) > 1e-6:
                continue
            dist = abs(dx) + abs(dy)
            if dist < 1e-6 or dist > 30:
                continue
            u = (round(dx / dist), round(dy / dist))
            if vec[ar] != u or vec[br] != (-u[0], -u[1]):
                continue
            a, b = rnd((ax, ay)), rnd((bx, by_))
            blocked = False
            for o in obst:
                if o in (a, b):
                    continue
                if u[0] == 0 and abs(o[0] - ax) < 1e-6 and min(ay, by_) < o[1] < max(ay, by_):
                    blocked = True
                if u[1] == 0 and abs(o[1] - ay) < 1e-6 and min(ax, bx) < o[0] < max(ax, bx):
                    blocked = True
            if blocked:
                continue
            self.wires.append((a, b))
            if u[0] == 0:
                m = rnd((ax, round((ay + by_) / 2 / 1.27) * 1.27))
            else:
                m = rnd((round((ax + bx) / 2 / 1.27) * 1.27, ay))
            if m in (a, b):
                m = a
            drop.update(idx)
            self.wires[-1:] = [(a, m), (m, b)] if m not in (a, b) else [(a, b)]
            self.labels.append((name, m[0], m[1], 0))
        self.labels = [l for i, l in enumerate(self.labels) if i not in drop]

    def chain_power(self):
        """Neighbouring pins on one row that go to the same rail symbol -> one wire, one symbol."""
        obst = set()
        for a, b in self.wires:
            obst.update((a, b))
        for pt in self.parts:
            if not pt.ref.startswith("#"):
                obst.update(pt.p(n) for n in pt.pin_data)
        for (nm, x, y, r) in self.labels:
            obst.add(rnd((x, y)))
        rows = {}
        for item in self.pwr_pins:
            pt, net, a, d = item
            rows.setdefault((net, a[1], d), []).append(item)
        drop = set()
        for key, items in rows.items():
            items.sort(key=lambda it: it[2][0])
            keep = items[0]
            for it in items[1:]:
                a, b = keep[2], it[2]
                if b[0] - a[0] > 15.3 or any(o[1] == a[1] and a[0] < o[0] < b[0] for o in obst):
                    keep = it
                    continue
                self.wires.append((a, b))
                drop.add(id(it[0]))
                keep = it
        self.parts = [p for p in self.parts if id(p) not in drop]

    def stagger_labels(self):
        """A local label sits above its wire; directly under a hierarchical label (2.54 mm row pitch)
        the texts touch, so push the local label 10.16 mm further out."""
        vec = {0: (1, 0), 180: (-1, 0)}
        hier_pts = {(round(x, 2), round(y, 2), r) for (n, x, y, r) in self.labels if n in self.hier}
        out = []
        for (n, x, y, r) in self.labels:
            if n not in self.hier and r in vec and (round(x, 2), round(y - 2.54, 2), r) in hier_pts:
                e = rnd((x + vec[r][0] * 10.16, y))
                self.wire((x, y), e)
                out.append((n, e[0], e[1], r))
            else:
                out.append((n, x, y, r))
        self.labels = out

    def render(self, comments=()):
        self.merge_facing_labels()
        self.chain_power()
        self.stagger_labels()
        o = ["(kicad_sch", '\t(version 20250114)\n\t(generator "eeschema")\n\t(generator_version "9.0")',
             "\t(uuid %s)" % q(self.uuid), '\t(paper "%s")' % self.paper]
        tb = '\t(title_block\n\t\t(title %s)\n\t\t(date "%s")\n\t\t(rev "%s")\n\t\t(company %s)' % (
            q(self.title), DATE, REV, q(COMPANY))
        for i, c in enumerate(comments, 1):
            tb += "\n\t\t(comment %d %s)" % (i, q(c))
        o.append(tb + "\n\t)")
        o.append("\t(lib_symbols")
        for lid, flat in sorted(self.libs.items()):
            fl = K.deepcopy(flat)
            fl[1] = lid
            o.append(K.dump(fl, 2))
        o.append("\t)")
        for j in self.junctions():
            o.append("\t(junction (at %s %s) (diameter 0) (color 0 0 0 0) (uuid %s))" % (f(j[0]), f(j[1]), q(uid(self.key, "j", j))))
        for (x, y) in self.ncs:
            o.append("\t(no_connect (at %s %s) (uuid %s))" % (f(x), f(y), q(uid(self.key, "nc", x, y))))
        for i, (a, b) in enumerate(self.wires):
            o.append("\t(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid %s))" % (
                f(a[0]), f(a[1]), f(b[0]), f(b[1]), q(uid(self.key, "w", i, a, b))))
        for i, (x1, y1, x2, y2) in enumerate(self.rects):
            o.append("\t(rectangle (start %s %s) (end %s %s) (stroke (width 0.254) (type dash) (color 0 72 132 1)) (fill (type none)) (uuid %s))" % (
                f(x1), f(y1), f(x2), f(y2), q(uid(self.key, "r", i))))
        for i, (s, x, y, size, bold) in enumerate(self.texts):
            o.append("\t(text %s (exclude_from_sim no) (at %s %s 0) %s (uuid %s))" % (
                q(s), f(x), f(y), eff("left top", size=size, bold=bold), q(uid(self.key, "t", i))))
        for i, (name, x, y, rot) in enumerate(self.labels):
            if name in self.hier:
                shape = self.shape(name)
                just = "left" if rot in (0, 90) else "right"
                o.append("\t(hierarchical_label %s (shape %s) (at %s %s %d) (fields_autoplaced yes) %s (uuid %s))" % (
                    q(name), shape, f(x), f(y), rot, eff(just), q(uid(self.key, "h", i, name))))
            else:
                just = "left bottom" if rot in (0, 90) else "right bottom"
                o.append("\t(label %s (at %s %s %d) (fields_autoplaced yes) %s (uuid %s))" % (
                    q(name), f(x), f(y), rot, eff(just), q(uid(self.key, "l", i, name))))
        for pt in self.parts:
            o.append(self.render_part(pt))
        for sh in self.sheets:
            o.append(sh)
        if self.key == "root":
            o.append('\t(sheet_instances\n\t\t(path "/" (page "1"))\n\t)')
        o.append("\t(embedded_fonts no)")
        o.append(")")
        return "\n".join(o) + "\n"

    def shape(self, net):
        if net not in SRC:
            return "passive"
        return "output" if SRC[net] == self.key else "input"

    def render_part(self, pt):
        u = uid(self.key, "sym", pt.ref)
        is_pwr = pt.ref.startswith("#")
        # nothing to buy (test pads, solder jumpers, mounting holes: MPN "-"): keep out of the BOM,
        # matching the library footprints' "exclude from BOM" attribute
        no_bom = is_pwr or pt.fields.get("Manufacturer") == "-"
        s = "\t(symbol (lib_id %s) (at %s %s %d)%s (unit 1) (exclude_from_sim no) (in_bom %s) (on_board %s) (dnp %s) (uuid %s)\n" % (
            q(pt.lib_id), f(pt.x), f(pt.y), pt.rot, " (mirror y)" if pt.mirror else "",
            "no" if no_bom else "yes", "no" if is_pwr else "yes", "yes" if pt.dnp else "no", q(u))
        rx, ry = pt.ref_at
        vx, vy = pt.val_at
        j = pt.just
        fa = pt.rot if pt.rot in (90, 270) else 0      # keep field text horizontal on rotated symbols
        if fa and j in ("left", "right"):              # KiCad applies the symbol transform to the justification
            j = {"left": "right", "right": "left"}[j]
        for k, v in pt.fields.items():
            if k == "Reference":
                s += "\t\t(property \"Reference\" %s (at %s %s %d) %s)\n" % (q(v), f(rx), f(ry), fa, eff(j, hide=is_pwr))
            elif k == "Value":
                s += "\t\t(property \"Value\" %s (at %s %s %d) %s)\n" % (q(v), f(vx), f(vy), fa, eff(j, hide=pt.hide_value))
            else:
                s += "\t\t(property %s %s (at %s %s %d) %s)\n" % (q(k), q(v), f(vx), f(vy + 2.54), fa, eff(j, hide=True))
        for n in pt.pin_data:
            s += "\t\t(pin %s (uuid %s))\n" % (q(n), q(uid(self.key, "pin", pt.ref, n)))
        s += "\t\t(instances (project %s (path %s (reference %s) (unit 1))))\n\t)" % (q(PROJECT), q(self.path), q(pt.ref))
        return s


