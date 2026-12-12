# Licensing

| Folder | Content | Licence | SPDX | Text |
|---|---|---|---|---|
| `hardware/` | KiCad schematic, PCB, project library, preliminary Gerbers/drill, STEP, netlist | CERN Open Hardware Licence v2 – Permissive | `CERN-OHL-P-2.0` | [hardware/LICENSE](hardware/LICENSE) |
| `documentation/scripts/` | Python / shell generators and checks | MIT | `MIT` | [documentation/scripts/LICENSE](documentation/scripts/LICENSE) |
| `documentation/`, `images/`, `README.md`, `BOM.csv`, `datasheets/README.md` | text, calculations, spreadsheet, reports, PDFs and images generated from this design | Creative Commons Attribution 4.0 International | `CC-BY-4.0` | [documentation/LICENSE](documentation/LICENSE) |

Copyright (c) 2026 Dhruv (github.com/dvvansia).

## Third-party material

- **Manufacturer datasheets, EBYTE's footprint library and 3D model, and regulator PDFs are not included.**
  `datasheets/README.md` lists where to get them.
- **KiCad standard libraries.** Most symbols and footprints come from the KiCad 9 libraries (CC-BY-SA 4.0 with an
  exception that allows their use in designs and outputs under any licence). The E220-900T22D symbol and footprint in
  `hardware/Libraries/` were drawn for this project from EBYTE's published dimensions.
- `documentation/scripts/kisexpr.py` and `p07_framework.py` are adapted from the author's own Project 06 generator.
- Part names, trademarks and logos belong to their owners; their mention does not imply endorsement.

## Disclaimer

Educational bench design. Not flight qualified, not RF tested, no ERP or conformity measurement made, not built.
The manufacturing files are PRELIMINARY and must not be ordered before the open items in the design report are closed.
