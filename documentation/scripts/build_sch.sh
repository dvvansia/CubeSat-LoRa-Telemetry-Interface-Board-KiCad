#!/usr/bin/env bash
# Regenerate library + schematic and run every schematic check. Usage: bash build_sch.sh
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
PRJ="$HERE/../.."
KCLI="/c/Program Files/KiCad/9.0/bin/kicad-cli.exe"
SCH="$PRJ/01_KiCad_Project/CubeSat_LoRa_Telemetry.kicad_sch"
python "$HERE/gen_lib_p07.py" "$PRJ"
python "$HERE/gen_p07.py" "$PRJ"
"$KCLI" sch erc --severity-all -o "$PRJ/05_Documentation/Schematics/ERC_report.rpt" "$SCH"
"$KCLI" sch export netlist --format kicadxml -o "$PRJ/06_Exports/CubeSat_LoRa_Telemetry.net" "$SCH" >/dev/null
python "$HERE/verify_nets_p07.py" "$PRJ"
"$KCLI" sch export pdf -o "$PRJ/06_Exports/CubeSat_LoRa_Telemetry_Schematic.pdf" "$SCH" >/dev/null
cp "$PRJ/06_Exports/CubeSat_LoRa_Telemetry_Schematic.pdf" "$PRJ/05_Documentation/Schematics/"
