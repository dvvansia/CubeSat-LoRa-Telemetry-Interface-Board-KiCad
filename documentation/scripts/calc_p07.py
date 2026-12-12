"""Project 07 engineering calculations (power, protection, decoupling, track, RF, LoRa airtime, duty cycle).

Writes Power_Budget/Power_Budget.xlsx (live Excel formulas, every input labelled SPEC / VERIFIED / ASSUME)
and prints the computed values used in the markdown reports.  python calc_p07.py
"""
import math
import os

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

HERE = os.path.dirname(os.path.abspath(__file__))

# ----------------------------------------------------------------------------- inputs
# (name, value, unit, label, source)
INPUTS = [
    ("I_TX_22dBm", 0.110, "A", "SPEC", "E220 manual 2025 p.8: 90-110 mA @22 dBm; ebyte.com: 110 mA"),
    ("I_TX_13dBm_design", 0.110, "A", "ASSUME", "No 13 dBm figure published; manual p.33: current does not fall in proportion -> use 22 dBm max"),
    ("I_RX", 0.0168, "A", "SPEC", "ebyte.com product page 16.8 mA (manual says ~8 mA; worse value used)"),
    ("I_SLEEP", 5e-6, "A", "SPEC", "ebyte.com 5 uA (manual ~3 uA)"),
    ("I_PWR_LED_5V", (5.0 - 2.2) / 1000, "A", "CALC", "(5.0 V - Vf 2.2 V) / 1 k, Kingbright APT2012SGC"),
    ("I_PWR_LED_3V3", (3.1 - 2.2) / 1000, "A", "CALC", "(3.1 V - 2.2 V) / 1 k"),
    ("I_LOGIC_3V3", 0.0034, "A", "CALC", "ACT LED 2.0 mA + 2 x M0/M1 pull-down 0.63 mA + inverter Icc (from OBC +3V3_MAIN, not the radio feed)"),
    ("DUTY", 0.01, "-", "SPEC", "Vfg. 91/2025 Tabelle 2 Band 48: Arbeitszyklus <= 1 % (Tobs = 1 h)"),
    ("V_BENCH", 5.0, "V", "ASSUME", "development bench supply setting"),
    ("V_LM1117_MIN", 3.168, "V", "SPEC", "TI LM1117I-3.3, VOUT min over -40..125 C, 0-800 mA"),
    ("V_LM1117_NOM", 3.3, "V", "SPEC", "TI LM1117I-3.3 nominal"),
    ("LM1117_RATED", 0.8, "A", "SPEC", "TI LM1117 800 mA"),
    ("LM1117_RTHJA", 61.6, "C/W", "VERIFIED", "P03 design report (SOT-223 DCY, from TI datasheet)"),
    ("PDU_VIN_MAX", 8.35, "V", "VERIFIED", "P03: 8.4 V 2S battery minus diode-OR/FET drop ~0.05 V (P03 report table)"),
    ("PDU_J4_J5_LOAD_NOW", 0.0, "A", "VERIFIED", "P06 uses PDU J3 5 V; P04/P05 powered from OBC SENS_3V3 (JP1 open) -> J4/J5 unused"),
    ("R_PTC_MAX", 0.45, "ohm", "SPEC", "Bourns MF-MSMF075/16X R1max (post-trip/after reflow) 0.45 ohm"),
    ("R_PTC_MIN", 0.11, "ohm", "SPEC", "Bourns MF-MSMF075/16X Rmin 0.11 ohm"),
    ("I_HOLD_23C", 0.75, "A", "SPEC", "MF-MSMF075/16X Ihold 23 C"),
    ("I_TRIP_23C", 1.50, "A", "SPEC", "MF-MSMF075/16X Itrip 23 C"),
    ("R_FET_MAX", 0.150, "ohm", "SPEC", "Diodes DMG2301L RDS(on) max 150 mohm @ VGS = -2.5 V"),
    ("HARNESS_LEN", 0.30, "m", "ASSUME", "JST XH 2-wire harness length one way"),
    ("R_WIRE_PER_M", 0.133, "ohm/m", "ASSUME", "26 AWG copper ~0.133 ohm/m (XH max wire AWG26-28)"),
    ("R_CONTACT", 0.010, "ohm", "ASSUME", "per crimp contact pair, JST XH (datasheet: 10 mohm max initial)"),
    ("TRACE_W", 0.5, "mm", "ASSUME", "power track width (design choice)"),
    ("TRACE_L", 0.060, "m", "ASSUME", "J1 to module power path length on PCB"),
    ("CU_T", 35e-6, "m", "ASSUME", "1 oz copper outer layer"),
    ("C_BULK", 47e-6, "F", "ASSUME", "bulk ceramic at +VRADIO (nominal)"),
    ("C_BULK_DERATE", 0.5, "-", "ASSUME", "X5R 1210 10 V DC-bias retention at 5 V (~50 %), to confirm with MPN curve"),
    ("T_RESP", 10e-6, "s", "ASSUME", "supply / harness response time to the TX load step"),
    ("L_HARNESS", 0.5e-6, "H", "ASSUME", "2 x 0.3 m loose pair ~ 0.5 uH"),
]
V = {n: v for n, v, *_ in INPUTS}

# ----------------------------------------------------------------------------- calculations
r = {}
I_board_tx5 = V["I_TX_13dBm_design"] + V["I_PWR_LED_5V"]
r["I_peak_5V"] = I_board_tx5
r["I_peak_3V3"] = V["I_TX_13dBm_design"] + V["I_PWR_LED_3V3"]
r["I_avg_5V"] = V["DUTY"] * V["I_TX_13dBm_design"] + (1 - V["DUTY"]) * V["I_RX"] + V["I_PWR_LED_5V"]
r["P_peak_5V"] = 5.0 * I_board_tx5
r["P_avg_5V"] = 5.0 * r["I_avg_5V"]
r["bench_limit_min"] = 1.3 * I_board_tx5                       # EBYTE ch.8: keep >30 % supply margin
r["R_harness"] = 2 * V["HARNESS_LEN"] * V["R_WIRE_PER_M"] + 2 * V["R_CONTACT"]
r["R_trace"] = 1.72e-8 * V["TRACE_L"] * 2 / (V["TRACE_W"] * 1e-3 * V["CU_T"])  # supply + return (return mostly plane: conservative)
r["drop_3V3_worst"] = r["I_peak_3V3"] * (V["R_PTC_MAX"] + V["R_FET_MAX"] + r["R_harness"] + r["R_trace"])
r["V_module_3V3_worst"] = V["V_LM1117_MIN"] - r["drop_3V3_worst"]
r["drop_5V_worst"] = r["I_peak_5V"] * (V["R_PTC_MAX"] + V["R_FET_MAX"] + r["R_harness"] + r["R_trace"])
r["V_module_5V_worst"] = 4.75 - r["drop_5V_worst"]
r["P_LM1117_radio"] = (V["PDU_VIN_MAX"] - V["V_LM1117_NOM"]) * r["I_peak_3V3"]
r["dT_LM1117"] = r["P_LM1117_radio"] * V["LM1117_RTHJA"]
r["PDU_3V3_util"] = (V["PDU_J4_J5_LOAD_NOW"] + r["I_peak_3V3"]) / V["LM1117_RATED"]
r["dV_bulk"] = V["I_TX_13dBm_design"] * V["T_RESP"] / (V["C_BULK"] * V["C_BULK_DERATE"])
r["f_res"] = 1 / (2 * math.pi * math.sqrt(V["L_HARNESS"] * V["C_BULK"] * V["C_BULK_DERATE"]))
r["Z0"] = math.sqrt(V["L_HARNESS"] / (V["C_BULK"] * V["C_BULK_DERATE"]))
r["Q_min_damping"] = r["Z0"] / (V["R_PTC_MIN"] + r["R_harness"])
# IPC-2221 external: I = 0.048 * dT^0.44 * A^0.725, A in mil^2
A_mil2 = (V["TRACE_W"] / 0.0254) * (V["CU_T"] * 1e6 / 25.4)
r["I_trace_10C"] = 0.048 * 10 ** 0.44 * A_mil2 ** 0.725
r["P_PTC_typ"] = r["I_peak_5V"] ** 2 * V["R_PTC_MIN"]
r["I_hold_85C"] = 0.37  # SPEC Bourns MF-MSMF thermal derating table, MF-MSMF075/16X at 85 C (0.50 A at 60 C)


# ----------------------------------------------------------------------------- LoRa time on air (Semtech AN1200.13 / LLCC68 DS formula)
def toa(pl, sf, bw, cr=1, npre=8, crc=1, ih=0, de=None):
    tsym = 2 ** sf / bw
    if de is None:
        de = 1 if tsym > 0.016 else 0
    n = 8 + max(math.ceil((8 * pl - 4 * sf + 28 + 16 * crc - 20 * ih) / (4 * (sf - 2 * de))) * (cr + 4), 0)
    return (npre + 4.25) * tsym + n * tsym


CANDIDATES = [("SF11/BW500 (EBYTE '2.4k@SF11')", 11, 500e3), ("SF9/BW125", 9, 125e3), ("SF10/BW250", 10, 250e3)]
FRAME = 68            # bytes, telemetry frame of the concept (13 B header/CRC + 55 B payload)
ACK = 16              # bytes, TC acknowledgement frame (header 11 + 3 B status + CRC 2)
air = {}
for name, sf, bw in CANDIDATES:
    air[name] = (toa(FRAME, sf, bw), toa(ACK, sf, bw), toa(200, sf, bw), sf * bw / 2 ** sf * 4 / 5)

# ----------------------------------------------------------------------------- RF / ERP
P_SET = 13.0      # dBm module setting
P_TOL = 1.0       # dB, EBYTE "error range +/-1 dBm"
ERP_LIMIT = 10 * math.log10(25)   # 13.98 dBm
erp_rows = []
for g in (0.0, 2.0, 2.15, 3.0, 5.0):
    for loss in (0.0, 0.5):
        erp = P_SET + P_TOL + g - 2.15 - loss
        erp_rows.append((g, loss, erp, 10 ** (erp / 10), erp <= ERP_LIMIT))
fspl = lambda d_km: 20 * math.log10(d_km) + 20 * math.log10(868.125) + 32.44
link_budget = 13 + 2.15 + 2.15 - (-126)
d_max = 10 ** ((link_budget - 10 - 20 * math.log10(868.125) - 32.44) / 20)

if __name__ == "__main__":
    for k, v in r.items():
        print("%-22s %.6g" % (k, v))
    for k, v in air.items():
        print("%-34s TM68 %.3f s  ACK16 %.3f s  200B %.3f s  Rb %.0f b/s" % (k, *v))
    for row in erp_rows:
        print("G %.2f dBi loss %.1f dB -> ERP %.2f dBm (%.1f mW) ok=%s" % row)
    print("ERP limit %.2f dBm, link budget %.1f dB, LOS range w/ 10 dB margin %.0f km" % (ERP_LIMIT, link_budget, d_max))

# ----------------------------------------------------------------------------- workbook (formulas)
wb = Workbook()
ws = wb.active
ws.title = "Inputs"
hdr = Font(bold=True)
fill = {"SPEC": "DDEBF7", "VERIFIED": "E2EFDA", "ASSUME": "FFF2CC", "CALC": "F2F2F2"}
ws.append(["Name", "Value", "Unit", "Label", "Source / justification"])
for c in ws[1]:
    c.font = hdr
row_of = {}
for i, (n, v, u, lab, src) in enumerate(INPUTS, start=2):
    ws.append([n, v, u, lab, src])
    row_of[n] = i
    ws.cell(i, 4).fill = PatternFill("solid", fgColor=fill[lab])
ws.column_dimensions["A"].width = 22
ws.column_dimensions["E"].width = 110
ref = lambda n: "Inputs!$B$%d" % row_of[n]

c = wb.create_sheet("Calculations")
c.append(["Quantity", "Formula result", "Unit", "Label", "How it is calculated"])
for cell in c[1]:
    cell.font = hdr
rows = [
    ("Peak board current, 5 V bench", "=%s+%s" % (ref("I_TX_13dBm_design"), ref("I_PWR_LED_5V")), "A", "radio TX (design) + PWR LED"),
    ("Peak board current, 3.3 V PDU", "=%s+%s" % (ref("I_TX_13dBm_design"), ref("I_PWR_LED_3V3")), "A", "radio TX (design) + PWR LED"),
    ("Average current at 1 % duty, 5 V", "=%s*%s+(1-%s)*%s+%s" % (ref("DUTY"), ref("I_TX_13dBm_design"), ref("DUTY"), ref("I_RX"), ref("I_PWR_LED_5V")), "A", "duty*TX + (1-duty)*RX + LED"),
    ("Peak power, 5 V", "=5*B2", "W", "5 V x peak"),
    ("Average power, 5 V", "=5*B4", "W", "5 V x average"),
    ("Bench current limit, minimum", "=1.3*B2", "A", "EBYTE ch. 8: >= 30 % supply margin"),
    ("Harness resistance (2 wires + 2 contacts)", "=2*%s*%s+2*%s" % (ref("HARNESS_LEN"), ref("R_WIRE_PER_M"), ref("R_CONTACT")), "ohm", ""),
    ("PCB power path resistance", "=1.72E-8*%s*2/(%s*1E-3*%s)" % (ref("TRACE_L"), ref("TRACE_W"), ref("CU_T")), "ohm", "rho*L/(w*t), supply + return"),
    ("Worst drop on 3.3 V feed", "=B3*(%s+%s+B8+B9)" % (ref("R_PTC_MAX"), ref("R_FET_MAX")), "V", "I x (PTC R1max + FET RDSon max + harness + PCB)"),
    ("Worst module voltage on PDU 3.3 V", "=%s-B10" % ref("V_LM1117_MIN"), "V", "must stay >= 3.0 V (Dhruv) and >= 3.3 V for guaranteed power (EBYTE)"),
    ("PDU U2 LM1117 extra dissipation", "=(%s-%s)*B3" % (ref("PDU_VIN_MAX"), ref("V_LM1117_NOM")), "W", "(VIN max - VOUT) x I"),
    ("PDU U2 temperature rise", "=B12*%s" % ref("LM1117_RTHJA"), "C", "P x RthJA"),
    ("PDU 3.3 V utilisation", "=(%s+B3)/%s" % (ref("PDU_J4_J5_LOAD_NOW"), ref("LM1117_RATED")), "-", "(existing + radio)/800 mA"),
    ("Bulk-cap droop during TX step", "=%s*%s/(%s*%s)" % (ref("I_TX_13dBm_design"), ref("T_RESP"), ref("C_BULK"), ref("C_BULK_DERATE")), "V", "I*dt/C_eff"),
    ("Harness/bulk resonance", "=1/(2*PI()*SQRT(%s*%s*%s))" % (ref("L_HARNESS"), ref("C_BULK"), ref("C_BULK_DERATE")), "Hz", ""),
    ("Characteristic impedance sqrt(L/C)", "=SQRT(%s/(%s*%s))" % (ref("L_HARNESS"), ref("C_BULK"), ref("C_BULK_DERATE")), "ohm", ""),
    ("Q (lowest series R)", "=B17/(%s+B8)" % ref("R_PTC_MIN"), "-", "< 1 = damped, no ringing"),
    ("IPC-2221 track capacity, 10 C rise", "=0.048*10^0.44*((%s/0.0254)*(%s*1E6/25.4))^0.725" % (ref("TRACE_W"), ref("CU_T")), "A", "external layer"),
    ("Duty-cycle budget per hour", "=3600*%s" % ref("DUTY"), "s", "Tobs 1 h"),
]
for q in rows:
    c.append([q[0], q[1], q[2], "CALC", q[3]])
c.column_dimensions["A"].width = 40
c.column_dimensions["B"].width = 18
c.column_dimensions["E"].width = 70

m = wb.create_sheet("Modes")
m.append(["Mode (M1,M0)", "Radio current A", "Source", "Board current 5 V (A)", "Power 5 V (W)", "Board current 3.3 V (A)", "Power 3.3 V (W)"])
for cell in m[1]:
    cell.font = hdr
modes = [("Mode 0 transmit (13 dBm, design)", ref("I_TX_13dBm_design"), "ASSUME (22 dBm max used)"),
         ("Mode 0 receive / idle", ref("I_RX"), "SPEC 16.8 mA"),
         ("Mode 3 sleep / config idle", ref("I_SLEEP"), "SPEC 5 uA"),
         ("Startup (16 ms, AUX low)", ref("I_RX"), "ASSUME ~ RX current; not published")]
for i, (nm, rr, src) in enumerate(modes, start=2):
    m.append([nm, "=" + rr, src, "=B%d+%s" % (i, ref("I_PWR_LED_5V")), "=5*D%d" % i,
              "=B%d+%s" % (i, ref("I_PWR_LED_3V3")), "=3.3*F%d" % i])
m.column_dimensions["A"].width = 36

d = wb.create_sheet("DutyCycle")
d.append(["Air-rate candidate", "SF", "BW Hz", "ToA 68 B TM frame (s)", "ToA 16 B ACK (s)", "Max TM frames/h (80 % of 36 s)", "Min TM period (s)"])
for cell in d[1]:
    cell.font = hdr
for i, (name, sf, bw) in enumerate(CANDIDATES, start=2):
    t_tm, t_ack, _, _ = air[name]
    d.append([name, sf, bw, round(t_tm, 4), round(t_ack, 4), "=FLOOR(0.8*3600*%s/D%d,1)" % (ref("DUTY"), i), "=3600/F%d" % i])
d.append([])
d.append(["Rule: spacecraft-side TX (TM + TC acknowledgements) <= 1 % in any rolling 1 h window; firmware allocates 80 % (28.8 s) to TM and 20 % (7.2 s) to ACK/beacons."])
d.append(["Ground-station TC uplink is a separate transmitter: its own <= 1 % per hour, enforced by the ground software."])
d.column_dimensions["A"].width = 34

e = wb.create_sheet("ERP")
e.append(["Antenna gain dBi", "Cable+connector loss dB", "Module setting dBm", "Tolerance dB", "ERP dBm (worst)", "ERP mW", "Limit 25 mW ERP met?"])
for cell in e[1]:
    cell.font = hdr
for i, (g, loss, *_rest) in enumerate(erp_rows, start=2):
    e.append([g, loss, P_SET, P_TOL, "=C%d+D%d+A%d-2.15-B%d" % (i, i, i, i), "=10^(E%d/10)" % i, '=IF(F%d<=25,"yes","NO")' % i])
e.append([])
e.append(["ERP must finally be computed from the MEASURED conducted output (spectrum analyser + attenuator), the antenna datasheet gain and measured cable loss."])
out = os.path.join(HERE, "Power_Budget", "Power_Budget.xlsx")
wb.save(out)
if __name__ == "__main__":
    print("wrote", out)
