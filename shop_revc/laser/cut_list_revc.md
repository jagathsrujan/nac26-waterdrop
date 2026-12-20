# Rev C Shop-Approved Laser Cut List

Generated directly from native Rev C FreeCAD solids (`aircraft/freecad/shop_export.py`).
Format: **DXF R12, millimetres (`$INSUNITS = 4`)**.
- Layer `CUT` (red): through-cuts, **internal holes emitted BEFORE outer perimeter**.
- Layer `ENGRAVE` (blue): single-stroke part IDs + grain direction arrows (`-->` along sheet X axis).
- Layer `SHEET` (grey): sheet boundary — **DO NOT CUT**.

**Stock:** `1.5 mm` local medium balsa (`100 × 300 mm`, grain along 300 mm X axis) and `1.5 mm` birch ply (`300 × 300 mm`, crossed face-grain layers pre-rotated). **No lite-ply.**

## Summary

| Material | Thickness | Parts | Sheets | Sheet Size (mm) |
|---|---:|---:|---:|---|
| balsa medium | 1.5 mm | 190 | 44 | 300 × 100 |
| birch ply | 1.5 mm | 37 | 1 | 300 × 300 |

## Sheets

| Sheet File | Material | Parts |
|---|---|---|
| `RevC_balsa-medium_1.5mm_sheet01.dxf` | balsa medium | STAB-R-1, EF-1, A330-R |
| `RevC_balsa-medium_1.5mm_sheet02.dxf` | balsa medium | STAB-R-2, EF-3, A330-L |
| `RevC_balsa-medium_1.5mm_sheet03.dxf` | balsa medium | STAB-L-1, WR-R3, A385-R, A385-L |
| `RevC_balsa-medium_1.5mm_sheet04.dxf` | balsa medium | STAB-L-2, WR-L3, A437-R, A437-L |
| `RevC_balsa-medium_1.5mm_sheet05.dxf` | balsa medium | LO-ML, RI-M2U |
| `RevC_balsa-medium_1.5mm_sheet06.dxf` | balsa medium | FIN-1, FL-M2, FSP-L2-2 |
| `RevC_balsa-medium_1.5mm_sheet07.dxf` | balsa medium | FIN-2, FL-M3, BH-2b |
| `RevC_balsa-medium_1.5mm_sheet08.dxf` | balsa medium | W-TIPCAP-R, W-TIPCAP-L |
| `RevC_balsa-medium_1.5mm_sheet09.dxf` | balsa medium | RO-M3L, RO-NL, A220-L, A275-R, A275-L |
| `RevC_balsa-medium_1.5mm_sheet10.dxf` | balsa medium | LO-NL, FL-T1, S1a-2, A165-R, A165-L, A220-R |
| `RevC_balsa-medium_1.5mm_sheet11.dxf` | balsa medium | FL-N2, HN-R, TST-1, S1b-2 |
| `RevC_balsa-medium_1.5mm_sheet12.dxf` | balsa medium | LO-MU, ELEV-R-2, WF-R8, B2-R-2b |
| `RevC_balsa-medium_1.5mm_sheet13.dxf` | balsa medium | ELEV-L-2, W-C-1, S1c-2 |
| `RevC_balsa-medium_1.5mm_sheet14.dxf` | balsa medium | W-C-2, W-R055-R, S1d-2 |
| `RevC_balsa-medium_1.5mm_sheet15.dxf` | balsa medium | W-R055-L, W-R110-R-1, S2a-2 |
| `RevC_balsa-medium_1.5mm_sheet16.dxf` | balsa medium | W-R110-R-2, W-R110-L-1, S2b-2 |
| `RevC_balsa-medium_1.5mm_sheet17.dxf` | balsa medium | W-R110-L-2, W-R440-R, S2c-2 |
| `RevC_balsa-medium_1.5mm_sheet18.dxf` | balsa medium | W-R440-L, W-TIP-R, S2d-2 |
| `RevC_balsa-medium_1.5mm_sheet19.dxf` | balsa medium | W-TIP-L, ELEV-R-1, WR-R2 |
| `RevC_balsa-medium_1.5mm_sheet20.dxf` | balsa medium | ELEV-L-1, W-R165-R, TRAY-2a, B2-R-2a |
| `RevC_balsa-medium_1.5mm_sheet21.dxf` | balsa medium | BH-2a, HN-L, RO-NU, WR-L2, A112-R, A112-L |
| `RevC_balsa-medium_1.5mm_sheet22.dxf` | balsa medium | W-R165-L, W-R220-R, N2-2 |
| `RevC_balsa-medium_1.5mm_sheet23.dxf` | balsa medium | W-R220-L, W-R275-R, N2-3 |
| `RevC_balsa-medium_1.5mm_sheet24.dxf` | balsa medium | W-R275-L, W-R330-R, RI-N1 |
| `RevC_balsa-medium_1.5mm_sheet25.dxf` | balsa medium | W-R330-L, W-R385-R, LI-N1 |
| `RevC_balsa-medium_1.5mm_sheet26.dxf` | balsa medium | W-R385-L, TRAY-1, RUDDER-2, RO-M1U |
| `RevC_balsa-medium_1.5mm_sheet27.dxf` | balsa medium | RI-T1, LI-T1, N2-1, FSP-L2-1, AH-L |
| `RevC_balsa-medium_1.5mm_sheet28.dxf` | balsa medium | FL-M1, DECK, LO-TL, FSP-C-2 |
| `RevC_balsa-medium_1.5mm_sheet29.dxf` | balsa medium | RI-M1, LI-M1, FSP-L1-2, LI-M2U |
| `RevC_balsa-medium_1.5mm_sheet30.dxf` | balsa medium | B1-1a, B1-3b, RO-M1L |
| `RevC_balsa-medium_1.5mm_sheet31.dxf` | balsa medium | RI-M4, LI-M4, N1-1, FSP-R1-2 |
| `RevC_balsa-medium_1.5mm_sheet32.dxf` | balsa medium | B4-1a, B4-3b, N1-2, FSP-R1-1, AH-R |
| `RevC_balsa-medium_1.5mm_sheet33.dxf` | balsa medium | BH-3a, RI-N2, RO-TL, RO-M3U, FSP-R2-1 |
| `RevC_balsa-medium_1.5mm_sheet34.dxf` | balsa medium | LI-N2, RUDDER-1, LO-NU, FSP-C-1, B1-2b |
| `RevC_balsa-medium_1.5mm_sheet35.dxf` | balsa medium | BH-1a, BH-4b, N1-3, FSP-L1-1, B4-2b |
| `RevC_balsa-medium_1.5mm_sheet36.dxf` | balsa medium | FL-N1, B1-1b, B1-3a, B4-1b, B4-3a, RO-TU |
| `RevC_balsa-medium_1.5mm_sheet37.dxf` | balsa medium | B1-2a, B4-2a, BH-1b, LI-M5, LI-M3U, LO-TU |
| `RevC_balsa-medium_1.5mm_sheet38.dxf` | balsa medium | BH-4a, RI-M5, FL-M4, BH-3b, EF-2, FSP-R2-2, B1-2c |
| `RevC_balsa-medium_1.5mm_sheet39.dxf` | balsa medium | B2-R-1, B2-R-3, B2-L-1, B2-L-3, WF-R2, WF-L2 |
| `RevC_balsa-medium_1.5mm_sheet40.dxf` | balsa medium | HF, S1a-1, S1b-1, S1c-1, S1d-1, TST-2a |
| `RevC_balsa-medium_1.5mm_sheet41.dxf` | balsa medium | S2a-1, S2b-1, S2c-1, S2d-1, WF-R3, WF-L3, WF-R4 |
| `RevC_balsa-medium_1.5mm_sheet42.dxf` | balsa medium | WF-L4, WF-R5, WF-L5, WF-R6, WF-L6, WF-R7, WF-L7, RI-M3U, B2-L-2b |
| `RevC_balsa-medium_1.5mm_sheet43.dxf` | balsa medium | WF-L8, WR-R1, WR-L1, WF-R1, WF-L1, WF-R9, WF-L9, B4-2c |
| `RevC_balsa-medium_1.5mm_sheet44.dxf` | balsa medium | TRAY-2b, WF-R1D, WF-L1D, B2-L-2a, TST-2b |
| `RevC_birch-ply_1.5mm_sheet01.dxf` | birch ply | FS-1, FS-2, FS-3, RO-MP, LI-M2G, FW-1, FW-2, SK3, RI-M3G, SK2, SK1, RI-M2G, PAD-S1, TR1R-1, TR1R-2, TR1L-1, TR1L-2, TR2R-1, TR2R-2, TR2L-1, TR2L-2, PAD-S2, SD-R-1, SD-R-2, SD-L-1, SD-L-2, S1BR-1, S1BR-2, S1BL-1, S1BL-2, S2BR-1, S2BR-2, S2BL-1, S2BL-2, HORN-E, HORN-R, FLAPSTOP |

## Strip & Sheet Stock (Cut by Hand to Length)

| Part | Material | Section (mm) | Length / Span (mm) |
|---|---|---|---:|
| Keel-R | balsa medium | 262.7 x 5.0 | 3.0 |
| Longeron-R1 | balsa medium | 6.0 x 6.0 | 74.7 |
| Longeron-R2 | balsa medium | 6.0 x 6.0 | 139.0 |
| Capstrip-R | balsa medium | 236.0 x 12.1 | 6.0 |
| Ledge-R1 | balsa medium | 134.0 x 19.2 | 3.0 |
| Ledge-R2 | balsa medium | 24.7 x 3.0 | 3.0 |
| Keel-L | balsa medium | 262.7 x 5.0 | 3.0 |
| Longeron-L1 | balsa medium | 6.0 x 6.0 | 68.2 |
| Longeron-L2 | balsa medium | 6.0 x 6.0 | 165.0 |
| Capstrip-L | balsa medium | 236.0 x 12.1 | 6.0 |
| Ledge-L1 | balsa medium | 134.0 x 19.2 | 3.0 |
| Ledge-L2 | balsa medium | 24.7 x 3.0 | 3.0 |
| LE | balsa medium | 6.0 x 16.3 | 987.0 |
| DBOX-TOP | balsa medium | 74.0 x 21.7 | 987.0 |
| DBOX-BOT | balsa medium | 74.0 x 5.5 | 987.0 |
| CAP-B-TOP | balsa medium | 6.0 x 3.0 | 987.0 |
| CAP-B-BOT | balsa medium | 6.0 x 3.0 | 987.0 |
| TE-C | balsa medium | 25.0 x 5.2 | 223.0 |
| TE-O-R | balsa medium | 25.0 x 5.2 | 55.0 |
| TE-O-L | balsa medium | 25.0 x 5.2 | 55.0 |
| CS-TF-R | balsa medium | 125.0 x 16.3 | 56.0 |
| CS-TF-L | balsa medium | 125.0 x 16.3 | 56.0 |
| CS-BF-R | balsa medium | 125.0 x 9.2 | 56.0 |
| CS-BF-L | balsa medium | 125.0 x 9.2 | 56.0 |
| CS-TA-R | balsa medium | 47.0 x 11.4 | 56.0 |
| CS-TA-L | balsa medium | 47.0 x 11.4 | 56.0 |
| CS-BA-R | balsa medium | 47.0 x 3.1 | 56.0 |
| CS-BA-L | balsa medium | 47.0 x 3.1 | 56.0 |
| CAPS-R110-TF-R | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R110-TF-L | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R110-TA-R | balsa medium | 47.0 x 11.4 | 6.0 |
| CAPS-R110-TA-L | balsa medium | 47.0 x 11.4 | 6.0 |
| CAPS-R110-BF-R | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R110-BF-L | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R110-BA-R | balsa medium | 47.0 x 3.1 | 6.0 |
| CAPS-R110-BA-L | balsa medium | 47.0 x 3.1 | 6.0 |
| CAPS-R165-TF-R | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R165-TF-L | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R165-BF-R | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R165-BF-L | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R220-TF-R | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R220-TF-L | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R220-BF-R | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R220-BF-L | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R275-TF-R | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R275-TF-L | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R275-BF-R | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R275-BF-L | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R330-TF-R | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R330-TF-L | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R330-BF-R | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R330-BF-L | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R385-TF-R | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R385-TF-L | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R385-BF-R | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R385-BF-L | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R440-TF-R | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R440-TF-L | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-R440-TA-R | balsa medium | 47.0 x 11.4 | 6.0 |
| CAPS-R440-TA-L | balsa medium | 47.0 x 11.4 | 6.0 |
| CAPS-R440-BF-R | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R440-BF-L | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-R440-BA-R | balsa medium | 47.0 x 3.1 | 6.0 |
| CAPS-R440-BA-L | balsa medium | 47.0 x 3.1 | 6.0 |
| CAPS-TIP-TF-R | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-TIP-TF-L | balsa medium | 125.0 x 16.3 | 6.0 |
| CAPS-TIP-TA-R | balsa medium | 47.0 x 11.4 | 6.0 |
| CAPS-TIP-TA-L | balsa medium | 47.0 x 11.4 | 6.0 |
| CAPS-TIP-BF-R | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-TIP-BF-L | balsa medium | 125.0 x 9.2 | 6.0 |
| CAPS-TIP-BA-R | balsa medium | 47.0 x 3.1 | 6.0 |
| CAPS-TIP-BA-L | balsa medium | 47.0 x 3.1 | 6.0 |
| AIL-LE-R | balsa medium | 3.0 x 15.1 | 325.0 |
| AIL-LE-L | balsa medium | 3.0 x 15.1 | 325.0 |
| AIL-TE-R | balsa medium | 25.0 x 5.2 | 325.0 |
| AIL-TE-L | balsa medium | 25.0 x 5.2 | 325.0 |
