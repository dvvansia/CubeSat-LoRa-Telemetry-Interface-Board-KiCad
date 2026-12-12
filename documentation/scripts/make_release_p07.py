"""
Assemble 07_GitHub_Release/ from the working folders (local only; pushing is a separate, approved step).
Vendor datasheets, EBYTE's library/3D model and regulator PDFs are NOT copied: datasheets/README.md lists links.
Keeps an existing .git folder. Usage:  python make_release_p07.py
"""
import os
import re
import shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
REL = os.path.join(ROOT, "07_GitHub_Release")
K = os.path.join(ROOT, "01_KiCad_Project")
D = os.path.join(ROOT, "05_Documentation")
E = os.path.join(ROOT, "06_Exports")
C = os.path.join(ROOT, "03_Engineering_Calculations")


def cp(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def cptree(src, dst, skip=()):
    for base, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in skip and d != "__pycache__"]
        for f in files:
            if f in skip or f.endswith((".kicad_prl", ".lck")) or f == "fp-info-cache":
                continue
            s = os.path.join(base, f)
            cp(s, os.path.join(dst, os.path.relpath(s, src)))


for sub in ("hardware", "documentation", "datasheets", "images"):
    shutil.rmtree(os.path.join(REL, sub), ignore_errors=True)
os.makedirs(REL, exist_ok=True)

H = os.path.join(REL, "hardware")
for f in ("CubeSat_LoRa_Telemetry.kicad_pro", "CubeSat_LoRa_Telemetry.kicad_sch", "CubeSat_LoRa_Telemetry.kicad_pcb",
          "sym-lib-table", "fp-lib-table"):
    cp(os.path.join(K, f), os.path.join(H, f))
for sub in ("Schematic", "Libraries", "Manufacturing"):
    cptree(os.path.join(K, sub), os.path.join(H, sub))
cp(os.path.join(E, "CubeSat_LoRa_Telemetry.step"), os.path.join(H, "CubeSat_LoRa_Telemetry.step"))
cp(os.path.join(E, "CubeSat_LoRa_Telemetry.net"), os.path.join(H, "CubeSat_LoRa_Telemetry.net"))

DOC = os.path.join(REL, "documentation")
for src in (os.path.join(D, "Final_Report", "P07_Engineering_Calculations_and_Design_Report.md"),
            os.path.join(ROOT, "00_Project", "Engineering_Decision_Log.md"),
            os.path.join(ROOT, "00_Project", "Project_Progress.md"),
            os.path.join(D, "Component_Selection.md"),
            os.path.join(D, "Architecture", "Power_Architecture.md"),
            os.path.join(D, "Architecture", "Mode_Control.md"),
            os.path.join(D, "Architecture", "P07_Initial_Audit_and_Architecture.md"),
            os.path.join(D, "Interface_Control_Document", "Regulatory_Operating_Constraints.md"),
            os.path.join(C, "UART_Interface", "UART_Interface.md"),
            os.path.join(C, "RF_Analysis", "RF_Link_Budget.md"),
            os.path.join(C, "Power_Budget", "Power_Budget.xlsx"),
            os.path.join(D, "Schematics", "CubeSat_LoRa_Telemetry_Schematic.pdf"),
            os.path.join(D, "Schematics", "ERC_report.rpt"),
            os.path.join(D, "PCB_Layout", "DRC_report.rpt"),
            os.path.join(D, "PCB_Layout", "CubeSat_LoRa_Telemetry_PCB_layers.pdf"),
            os.path.join(D, "PCB_Layout", "Freerouting", "freerouting.log")):
    cp(src, os.path.join(DOC, os.path.basename(src)))
cptree(os.path.join(D, "Interface_Control_Document", "evidence"), os.path.join(DOC, "evidence"))
S = os.path.join(DOC, "scripts")
cptree(os.path.join(ROOT, "00_Project", "scripts"), S)
cp(os.path.join(C, "calc_p07.py"), os.path.join(S, "calc_p07.py"))

IMG = os.path.join(REL, "images")
for f in ("PCB_3D_top.png", "PCB_F_Cu.png", "PCB_B_Cu.png"):
    cp(os.path.join(D, "PCB_Layout", f), os.path.join(IMG, f))

cp(os.path.join(E, "CubeSat_LoRa_Telemetry_BOM.csv"), os.path.join(REL, "BOM.csv"))
cp(os.path.join(D, "GitHub_README.md"), os.path.join(REL, "README.md"))

# datasheet links from the schematic generator + documents read for the regulatory part
src = open(os.path.join(ROOT, "00_Project", "scripts", "gen_p07.py"), encoding="utf-8").read()
ds = re.findall(r'^\s+"([A-Za-z0-9_]+)": "(https?://[^"]+)",', src.split("DS = {", 1)[1].split("\n}", 1)[0], re.M)
os.makedirs(os.path.join(REL, "datasheets"), exist_ok=True)
with open(os.path.join(REL, "datasheets", "README.md"), "w", encoding="utf-8") as fh:
    fh.write("# Datasheets and reference documents\n\nManufacturer and regulator documents are not redistributed here. "
             "Get them from the sources below.\n\n| Key | Link |\n|---|---|\n")
    for k, u in ds:
        fh.write("| %s | <%s> |\n" % (k, u))
    fh.write("| E220 user manual (EN, 2025), Altium library, STEP | EBYTE product page above (Downloads) |\n"
             "| BNetzA Vfg. 91/2025 (SRD general assignment) | Bundesnetzagentur, Amtsblatt / Frequenzen > Allgemeinzuteilungen |\n"
             "| Commission Implementing Decision (EU) 2022/180 and (EU) 2025/105 | <https://eur-lex.europa.eu> |\n")

LIC = os.path.join(D, "licenses")
cp(os.path.join(LIC, "LICENSE_root.md"), os.path.join(REL, "LICENSE.md"))
cp(os.path.join(LIC, "CERN-OHL-P-2.0.txt"), os.path.join(H, "LICENSE"))
cp(os.path.join(LIC, "NOTICE_hardware.txt"), os.path.join(H, "NOTICE"))
cp(os.path.join(LIC, "MIT.txt"), os.path.join(S, "LICENSE"))
cp(os.path.join(LIC, "CC-BY-4.0.txt"), os.path.join(DOC, "LICENSE"))
cp(os.path.join(LIC, "CC-BY-4.0.txt"), os.path.join(IMG, "LICENSE"))

with open(os.path.join(REL, ".gitignore"), "w", encoding="utf-8") as fh:
    fh.write("*-backups/\n*.kicad_prl\nfp-info-cache\n*.lck\n_autosave-*\n__pycache__/\n")

# strip local machine paths and the PC name from text files
PAT = re.compile(r"[A-Za-z]:(\\\\|\\|/)Electronics_Engineering(\\\\|\\|/)")
for base, _, fs in os.walk(REL):
    if ".git" in base.split(os.sep):
        continue
    for f in fs:
        if f.endswith((".md", ".log", ".net", ".py", ".sh", ".txt", ".csv", ".rpt", ".xml", ".kicad_pro")):
            fp = os.path.join(base, f)
            t = open(fp, encoding="utf-8", errors="surrogateescape").read()
            t2 = PAT.sub("<workspace>/", t).replace("<home>", "<home>").replace("C:\\Users\\HP", "<home>")
            if t2 != t:
                open(fp, "w", encoding="utf-8", errors="surrogateescape").write(t2)

n = 0
for base, _, fs in os.walk(REL):
    if ".git" in base.split(os.sep):
        continue
    for f in fs:
        n += 1
        if f.lower().endswith((".pdf", ".step", ".rar", ".pcblib", ".html")) and "datasheets" in base:
            raise SystemExit("vendor file in release: " + os.path.join(base, f))
print("release files:", n)
