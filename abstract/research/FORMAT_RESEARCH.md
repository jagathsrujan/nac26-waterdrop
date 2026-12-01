# Abstract format research — Boeing NAC 2026-27, zonal round (IIT Madras)

Web research done 2026-12-01 (WebSearch / WebFetch only). Every claim carries its source URL. Quotations are kept
under 15 words; everything else is a summary. "Not read" means the page could not be fetched (403 / 404 / TLS
error) and only the search-engine snippet was seen.

---

## 1. Summary

**Recommended 15-page structure.** Keep the heading order of the organisers' own template (team details → model
details → plane configuration → electronics and materials → dropping mechanism → team expertise → photographs),
and fill each heading with the content the 2026-27 rules ask for, laid out the way the AIAA DBF, SAE Aero Design
and IMechE UAS rubrics expect it.

| Pg | Section (template heading in brackets) | Main figures / tables |
|---|---|---|
| 1 | Cover: team details block [TEAM DETAILS], key-data box, contents | member table, hero render |
| 2 | 1 Executive summary + compliance matrix | rule → value → margin → section table |
| 3 | 2 Mission analysis and concept choice [PLANE CONFIGURATION] | score-vs-empty-mass curve, decision matrix |
| 4 | 3 Configuration and dimensions [MODEL DETAILS] | dimensioned 3-view + geometry table |
| 5–6 | 4 Aerodynamics, stability, performance (estimated flight speed) | constraint diagram, drag polar / L/D, Cm-α or static margin, speed table |
| 7 | 5 Structure and materials [CONSTRUCTION MATERIAL] | load case, spar check / FEA plot, material table with sources |
| 8 | 6 Propulsion and electronics [ELECTRONICS] | component table, static-thrust test vs T/W ≤ 1.5 |
| 9–11 | 7 Water system: reservoir, mounting, release, leakage prevention [DROPPING MECHANISM] | section view, mounting load path, release sequence, empty-time test, leak-test table |
| 12 | 8 Weight and balance, CG management | mass build-up table, CG envelope (empty / full / during release) |
| 13 | 9 Safe operation, risks and tests | risk table (FMEA-lite), pre-flight checklist, test plan + results |
| 14 | 10 Manufacturing and build photographs [PHOTOGRAPHS] | 4–6 captioned photos incl. team at work |
| 15 | 11 Team expertise and organisation [LEVEL OF TEAM EXPERTISE], nomenclature, references | roles table, timeline |

**Top 15 judge checks** (what a reviewer can verify in seconds; drawn from the NAC rules and the SAE / DBF /
IMechE / SAEINDIA rubrics below):

1. Official format followed: zonal template headings, A4, 1.5 spacing, ≤ 15 pages, team-details block complete.
2. A compliance matrix shows every rule (span ≤ 1 m, prop ≤ 13 in, T/W ≤ 1.5 empty, electric only, no gyro / FPV /
   programming, 2.4 GHz receiver-only, no metal prop, one release channel, sealed removable reservoir) with our value
   and margin.
3. A dimensioned 3-view with a summary-data table and the CG marked on it.
4. Wing area, span, MAC, aspect ratio, airfoil and wing loading stated, and the **estimated flight speed** given with
   stall speed and the method used.
5. A mass build-up table (empty mass is the score denominator) and the predicted score.
6. CG and static margin for the empty, full (1000 mL) and partly released states; reservoir centroid placed at the CG.
7. Reservoir: volume (with ullage), material, seal design, mass, how it is removed for weighing.
8. Mounting: load path and retention under manoeuvre and landing loads (load factor stated), quick removal.
9. Release: one transmitter channel, mechanism, fail-safe (closed) state, flow rate and time-to-empty compared with
   time over the zone at the flight speed.
10. Leakage prevention backed by a test (visible leakage before release scores zero).
11. Safe operation: failsafe settings, pre-flight checklist, battery handling, risk table, safety-pilot handover.
12. Every number traceable (calculation, test, datasheet or citation); estimates labelled as estimates; SI units.
13. Numbered figures with "action" captions, each referred to in the text; legible drawings.
14. The photos show the real aircraft being built (5–10 in the zip) and match the abstract design (same aircraft
    must fly; same-college designs must differ by ≥ 2.5 % in span, chord and fuselage length).
15. Evidence of readiness: tests done or planned, predicted vs measured where available, team experience.

---

## 2. Official NAC abstract format — what was found

### 2.1 Current edition (2026-27, Aerial Firefighting Challenge)

- The 2026-27 zonal problem statement (Skyfi Labs, logistics partner) asks for an abstract of A4 size, 1.5 line
  spacing, standard formatting, max 15 pages, documenting dimensions, wing area and estimated flight speed, and
  explaining the reservoir, mounting, release mechanism, leakage prevention, CG management and safe operation; plus a
  zip of 5–10 construction photos; submission at least 20 days before the event; shortlist 15 days before. The
  template is to be downloaded "from the respective IIT websites" — **no link is given**; the submission e-mail is a
  placeholder. IIT Madras date: "coming soon".
  <https://www.skyfilabs.com/competitions/boeing-national-aeromodelling-competition-2026-27>
- IIT Madras zonal listing on Unstop (official site named as shaastra.org): registration deadline **10 Dec 2026,
  12:00 AM IST**; Round 0 = abstract review, Round 1 = qualifier, Round 2 = main round; the attachment is the zonal PS
  PDF; **no abstract template link**. <https://unstop.com/competitions/boeing-aeromodelling-competition-iit-madras-1784543>
  (read through the `/amp` version). shaastra.org is a script-rendered page and showed no Boeing content to the
  fetcher.
- IIT Gandhinagar zonal listing (31 Oct – 1 Nov 2026): same abstract wording, no template, "rulebook available soon".
  <https://unstop.com/competitions/boeing-aeromodelling-competition-amalthea-2026-iit-gandhinagar-1750346>

**Conclusion: no 2026-27 abstract template is public yet.** Ask the IIT Madras organisers through the Unstop
"send queries to organisers" button and check shaastra.org; meanwhile write to the older official template below,
which has been stable for years.

### 2.2 The official template that is public (Boeing–IIT NAC 2019 final round, .docx)

Linked as "abstract format" from the 2018-19 and 2019-20 final-round pages:
<https://www.skyfilabs.com/boeing-competition-2019-final-problem-statement>,
<https://www.skyfilabs.com/boeing-iit-aeromodelling-competition-final-problem-statement-2020> →
file `http://assets.skyfilabs.com/downloads/TeamName_Abstract_Boeing-IIT_National_Aeromodelling_Competition_2019.docx`
(parsed from the .docx XML):

- **Header on every page:** "Boeing - IIT National Aeromodelling Competition 2019".
- **Title line:** "Abstract for Final Round" (the zonal version reads "Abstract for Zonal Round at ____").
- **TEAM DETAILS:** Team Name; Name of the flyer/flyers (if any); member table with columns NAME | PHONE No. |
  EMAIL ID | COLLEGE | BRANCH & YEAR (4 rows); "Finalist from: ____ Zone".
- **Guidelines block** (organiser text repeated in the template): ≤ 15 pages A4, 1.5 spacing, basic design
  (dimensions, wing areas, velocity) and suitability for the problem; 5–10 build photos; 20 days in advance.
- **Section headings, in order, each followed by an empty box (single-cell table):**
  1. MODEL DETAILS — describe the machine design with a diagram and with pictures taken during development.
  2. PLANE CONFIGURATION — explain the configuration and how it helps in the competition.
  3. DETAILS OF ALL ELECTRONICS AND CONSTRUCTION MATERIAL USED IN THE PLANE.
  4. EXPLAIN THE DROPPING MECHANISM USED IN YOUR MODEL.
  5. LEVEL OF TEAM EXPERTISE (mention any past experience).
  6. PHOTOGRAPHS OF THE MODEL AND THE TEAM WORKING ON IT.
- **Formatting in the file:** theme fonts Calibri (body, 11 pt default) / Cambria (headings); headings bold, 12–14 pt,
  all capitals; **US Letter** page (8.5 × 11 in) with 1 in top / bottom / left and ≈ 0.69 in right margins — the rule
  text says A4, so use A4. No declarations, no signature, no cover page beyond the team block. File-name pattern:
  `TeamName_Abstract_<competition>_<year>`.

### 2.3 The zonal version of the template (c. 2016)

Scribd copy "Abstract Format_Boeing - IIT National Aeromodelling Competition", 5 pages
(<https://www.scribd.com/document/317850135/Abstract-Format-Boeing-IIT-National-Aeromodelling-Competition>, read
through Scribd's embed view; text partly garbled): header and footer with the competition name; title "Abstract for
Zonal Round at ____"; team details (team name, flyer, member grid); the same guidelines; then MODEL DETAILS and PLANE
CONFIGURATION with the same instructions as 2.2. A team abstract built on it (2.4 below) shows the zonal template also
carried headings for innovations, materials, electronics, transmitter details, past experience and scanned ID cards.

### 2.4 Rules history that shaped the format

| Edition | Abstract rule | Source |
|---|---|---|
| 2018-19 zonal | ≤ 15 pages A4, 1.5 spacing, "standard format" from IIT sites, 5–10 photos, 20 days ahead | <https://iitk.ac.in/dord/boeing/beia/Problem%20Statement.pdf>, <https://www.skyfilabs.com/boeing-competition-2019> |
| 2022-23 zonal | **≤ 6 pages**, A4, 1.5 spacing; format per zonal websites | <https://www.skyfilabs.com/boeing-iit-aeromodelling-competition-2022-2023>, <https://scholasticworld.blogspot.com/2022/11/boeing-iit-national-aeromodelling.html> |
| 2023-24 zonal | back to ≤ 15 pages (Techfest PDF, now 404; snippet only) | <https://techfest.org/media/ProblemStatements/Boeing_Aeromodelling_2023-24.pdf> |
| 2024-25 zonal | ≤ 15 pages; IIT Madras took abstracts through Unstop (deadline 10 Jan 2025) | <https://www.skyfilabs.com/boeing-iit-aeromodelling-competition-2024-2025>, <https://unstop.com/competitions/boeing-aeromodelling-competition-shaastra-2025-iit-madras-1310670/amp> |
| 2025-26 zonal | ≤ 15 pages; IITGN rulebook (now 404; snippet only) | <https://www.skyfilabs.com/boeing-iit-aeromodelling-competition-2025-2026>, `https://amalthea.iitgn.ac.in/public/Boeing Aeromodelling Competition Rulebook.pdf` |
| 2026-27 zonal | ≤ 15 pages + the six named water-system topics | <https://www.skyfilabs.com/competitions/boeing-national-aeromodelling-competition-2026-27> |

No published scoring rubric for the NAC abstract was found. The only stated purpose is shortlisting: "Only teams with
approved abstracts qualify" (IIT Madras 2024-25 Unstop page). What past participants say about the abstract is not
public (no blog, Medium, LinkedIn or GitHub write-up was found in several searches).

---

## 3. Past NAC problem statements and abstracts analysed

No winning NAC abstract is published. The only readable team abstract is one Scribd upload; the rest are problem
statements (useful to see what the abstract was meant to answer) and one college notice.

| Source | Year | Theme | Structure | Notable figures / calcs | Copy | Avoid |
|---|---|---|---|---|---|---|
| Team abstract, IIT Kanpur zone (Scribd 252658879, 7 pp.) <https://www.scribd.com/document/252658879/Boeing-National-Aeromodelling-Competition-Iit-Kanpur-Abstract> | Scribd title says 2025; upload ID and "Tech ID" field suggest an early edition (c. 2014-15) | endurance "sailplane" | Team details + member table → Model details → Plane configuration → Innovations → Applications → Material → Electronics → Transmitter details (make, 2.4 GHz, channels) → Past experience → scanned college ID cards | spec list only: 80 cm span, 915 kV motor, 2200 mAh LiPo, 30 A ESC, balsa; **no wing area, mass, speed, CG or calculation** | template heading order; a transmitter/radio details line (organisers check 2.4 GHz) | spec lists without reasons; no numbers for area / mass / speed; a microcontroller on board (programming is banned now); ID-card scans wasting pages; garbled text |
| Official template, final round (.docx) — see 2.2 | 2019 | multi-drop golf balls | 6 headings + team block | none (empty boxes) | exact headings and team table | US Letter page size (rule says A4) |
| Official zonal format (Scribd 317850135) — see 2.3 | c. 2016 | — | team block + Model details + Plane configuration | none | "Abstract for Zonal Round at ____" title line | — |
| Zonal PS (IIT Kanpur PDF) <https://iitk.ac.in/dord/boeing/beia/Problem%20Statement.pdf> | 2018-19 | glide qualifier (10 × glide time) + golf-ball drop, score (N in zone)² × 100; T/W ≤ 0.75, span ≤ 1.2 m | abstract ≤ 15 pp. | — | "explain how the design suits the problem" has been the stated purpose since then | — |
| Final PS 2019 / 2020 (Skyfi) — links above | 2018-19, 2019-20 | two separate drops; 30 m zone; 5 min | abstract ≤ 15 pp. with template | — | — | — |
| Remote edition <https://aeroclub-drona.github.io/PlutoX/> | 2020-21 | unpowered glider + launcher, video-based | — | — | — | — |
| Zonal PS <https://www.skyfilabs.com/boeing-iit-aeromodelling-competition-2022-2023> | 2022-23 | payload fraction (golf balls), score = payload × 100 / empty mass; T/W ≤ 1 | abstract ≤ 6 pp. | — | the same score form as 2026-27: mass ratio drives everything | — |
| Zonal PS <https://www.skyfilabs.com/boeing-iit-aeromodelling-competition-2024-2025> | 2024-25 | payload fraction, empty ≤ 1 kg, T/W ≤ 1.2 | ≤ 15 pp. | — | — | — |
| Final PS <https://www.skyfilabs.com/boeing-iit-aeromodelling-competition-final-problem-statement> | 2024-25 | **desert water drop**: 2 × 500 mL sealed bottles, score ∝ Σ(W × accuracy × no-spill) / empty mass | ≤ 15 pp., e-mailed | — | closest precedent: judges already weigh spillage; show leak-proofing | — |
| Zonal PS <https://www.skyfilabs.com/boeing-iit-aeromodelling-competition-2025-2026> | 2025-26 | payload fraction, empty ≤ 800 g, T/W ≤ 1.5, span ≤ 1 m | ≤ 15 pp. | — | same airframe limits as 2026-27 | — |
| DJSCE notice <https://www.djsce.ac.in/docs/National%20Boeing%20Aeromodelling%20Competition.pdf> | 2025-26 | IITGN zonal, 2nd place | one-page notice | build photo of a covered wing panel | — | — |
| News: 10th edition <https://www.boeing.co.in/news/2025/boeing-announces-winners-of-national-aeromodelling-competition>; 11th edition <https://idrw.org/three-teams-win-big-at-boeings-national-aeromodeling-contest/>; 9th <https://nitte.edu.in/news-details.php?id=1007> | 2024–2026 | finals: 2026 "collaborative humanitarian airlift" at IIT Delhi | — | none on designs | judges stress design, stability, payload integration, safety | — |

**Reading of the NAC evidence.** The template is a light, heading-driven form with empty boxes; the one public team
abstract filled it with a specification list and no engineering numbers. Anything that adds traceable calculations,
a dimensioned drawing, a weight-and-balance table and test evidence will stand out, provided it stays inside the
template's headings and 15 pages.

---

## 4. International report rules and rubrics relevant to a short abstract

### 4.1 SAE Aero Design (2022 rules, v2022.0)

Source: <https://cdn.heyzine.com/flip-book/pdf/2000910f7d673d84efac4f2b0c8dea50a099e45b.pdf> (2026 rules exist at
<https://ceias.nau.edu/capstone/projects/ME/2026/F25toSp26_Aero26/images/2026_SAE_AeroDesign_Rules_2025-09-05_Final.pdf>
— not read, TLS error). Note: the **2022 Advanced class mission was itself wildfire-firefighting / water resupply**.

- Report purpose (§4): tell the story of why the aircraft is the best design; cover configuration selection, wing
  planform and airfoil, drag incl. 3-D effects, stability and control, static and dynamic thrust, performance
  prediction.
- Format (§4.3): ≤ 30 pages incl. compliance certificate, 2D drawing and data sheet (judges score only the first 30);
  cover page with team name / number / school / members; faculty-signed certificate of compliance; double-spaced,
  tables and charts exempt (single-spaced reports: only the first 15 pages scored); 12 pt font; margins 1 in left,
  0.5 in other sides; page numbers; Table of Contents, Figures, Tables, References and Acronyms; single column.
- Points: design report 40, 2D drawing 5, tech data sheet 5 (total 50; the points table is partly garbled in the
  text extraction); oral presentation 50.
- 2D drawing (§4.4): one ANSI B sheet; team number / name / school; aeronautical 3-view (side lower-left nose left,
  top above, front lower-right); a separate view of the loaded cargo bay; overall length, width, height with
  tolerances; summary table (span, empty weight, battery capacity, motor make / model / kV, propeller make /
  diameter / pitch, each servo's model and torque by position); **weight and balance**: marked datum, table of
  items with arm, force and moment (at least motor, battery, payload, electronics), MAC, static margin for empty and
  loaded CG, empty CG and loaded CG.
- Empty-CG rule (§2): aircraft must fly at the empty CG on the drawing; CG symbol painted on the fuselage; checked at
  inspection. Servo sizing must be shown by analysis or test.
- Conformance (§6): length, span, height and empty CG are measured against the drawing; each unreported change costs
  a penalty point; changes need an Engineering Change Request.
- Payload prediction curve: one linear payload-vs-density-altitude line with its equation; the report section that
  derives it must be named on the graph.
- Originality: all reused text and images cited; reports checked against earlier years.

### 4.2 AIAA Design/Build/Fly (2019-20 rules)

Source: <https://my3.my.umbc.edu/groups/umbcaiaa/files/11286> (2026-27 rules at
<https://aiaa.org/wp-content/uploads/2026/10/DBF-2027-Rules-Final.pdf> — not read, aiaa.org returns 403; search
snippets say total report score = 0.15 × proposal + 0.85 × design report, not verified).

- **Proposal (the closest analogue to a 15-page abstract):** ≤ 5 pages, 1.5 line spacing, 10 pt Arial recommended,
  8.5 × 11 in, university name on page 1. Rubric (100): Executive summary 10 (objective, approach, main points);
  Management summary 40 (organisation, roles, schedule, budget); Conceptual design approach 20 (mission → sub-system
  requirements, sizing results, concept sketch, sensitivity study); Manufacturing plan 15; Test planning 15
  (component, ground and flight tests).
- **Design report:** ≤ 60 pages (10 points lost per extra page), 1.5 spacing, 10 pt Arial, plus a stand-alone 1-page
  3-view. Rubric (100): Executive summary 5 (max 1 page, else 0); Management summary 5; Conceptual design 15 (mission
  requirements → sub-system requirements, scoring sensitivity, concepts considered, weighted selection);
  Preliminary design 20 (method, sizing trades, performance prediction with uncertainties, lift / drag / stability
  estimates, mission performance); Detail design 15 + 15 for drawings (dimensions, structure, systems integration,
  **weight and balance table empty and for each payload configuration**, flight and mission performance; drawing
  package = dimensioned 3-view, structural arrangement, systems layout, payload accommodation); Manufacturing plan 5;
  Testing plan 5 (objectives, schedule, data, checklists); Performance results 10 (measured vs predicted, explain
  differences); Bibliography 5 (numbered, AIAA style).
- Judging notes in the rules: content out of sequence counts as missing; reports are scored relative to each other,
  so merely having each section is not full credit; aircraft must remain the one documented in the report.
- Example structure (UW 2012-13 DBF report, 46 pp.): Exec summary → Management → Conceptual (requirements, mission
  objectives, configuration selection tables) → Preliminary (sizing, tail sizing, mission models) → Detail
  (dimensional parameters, structure, systems, weight and balance per mission, drawing package) → Manufacturing →
  Testing → Performance results; nomenclature list at the front.
  <https://www.aa.washington.edu/files/research/dbf/2013DBF_University_of_Washington.pdf>

### 4.3 Air Cargo Challenge (Europe, ACC 2024 handbook v1.3)

Source: <https://aeroud.uniud.it/fileadmin/documenti/pdf/regolamento_2024.pdf>

- Preliminary report: 1 A4 page + 8 pictures; progress, organisation, open problems; **must state the stability
  formula and the target static margin**.
- Technical report: ≤ 30 A4 pages (attachments excluded), Calibri 12; minimum chapters: Introduction, Project
  management (budget, schedule), Aerodynamic design, Structural design, Payload prediction, Outlook, Drawings.
- Drawings: four A3 sheets (outside the page count): (1) 3-view in first-angle projection with 12 named dimensions
  plus CG position (used to check the aircraft at inspection) and a table of areas / volumes / airfoil; (2) isometric;
  (3) cargo bay with location and dimensions plus receiver and logger positions; (4) free. Millimetres and degrees;
  title block bottom-right with logo, team name / number, description. Corrected drawing set if the aircraft changes.
- Poster must give span, length, wing area, empty mass, max payload, airfoil (5-point penalty per missing item).
- Jury points: technical report ≈ 250, drawings ≈ 50 (values from a partly garbled extraction).

### 4.4 IMechE UAS Challenge (2015 rules, Issue 2)

Source: <https://epc.ac.uk/uploads/2014/07/UAS-Challenge-2015-Competition-Rules-Issue-2.pdf>; later points split
<https://students.hud.ac.uk/opportunities/teams/teamhawk/> (concept paper 20, PDR 50, CDR 100, FRR 30).

- **Preliminary Design Review — body about 15 pages** (the best size analogue): technical solution and rationale;
  project management (organisation, plan); cost summary; safety section (certification approach, risks,
  mitigations). Key features: requirements; overall layout and description; per-system requirements, functional
  description and schematic (airframe, propulsion, controls, payload delivery, flight termination); preliminary
  weights report; preliminary safety case.
- CDR (~40 pages): structural loads analysis, performance analysis, weights report, **requirements verification and
  validation matrix**, bill of materials, qualification test plan, updated safety case.
- Panel looks for: systems-engineering approach to the requirements; structured design process with derived
  sub-system requirements; innovation; adherence to rules; depth of analysis; safety and airworthiness; project
  management; overall quality.

### 4.5 Indian contests

- **SAEINDIA Aerothon 2025** <https://saeindia.org/jbframework/uploads/2025/03/AEROTHON-2025-Rulebook-1.pdf>:
  report ≤ 30 pages main + 10 appendix, cover page counted; **Arial 12 minimum, A4 portrait, margins 1 in left and
  0.5 in others**, page numbers; A3 plan sheet with 3-view, length / width / height / CG dimensioned in metric,
  summary data, weight-and-balance table from a marked datum, forward / aft / empty CG limits. Report rubric (75
  marks): technical content 30 (concept process 2, benchmark 2, weight estimate 3, thrust estimate and propulsion
  selection 3, sizing 5, performance 3, material selection 3, subsystems 3, CG and stability 3, …), computational
  analysis 15, flight safety 5, innovation 10. At inspection: dimensions vs drawing (5), take-off weight vs report (7).
  Writing guide copied from SAE: write for the grader, allocate pages first, one figure per page, 9 pt minimum in
  figures, red-team review, one final editor, start a month ahead.
- **Boeing Bronze Propeller (Wichita State)** — a Boeing-sponsored contest that scores the abstract:
  <https://wichita.edu/academics/engineering/aerospace/involvement/bronze-propeller-competition.php>. Abstract (12 pt,
  1 in margins) judged on design uniqueness, value of the mission to people, technical information quality and
  professionalism / build quality; score multiplier 0.75–1.25.
- Technoxian / Aero India student contests: no public report rules were found.

### 4.6 Writing guides used by judges

- Virginia Tech AOE capstone module P7 (adapted from SAE's "Final Design Report Guidelines"):
  <https://aoe.vt.edu/content/dam/aoe_vt_edu/people/faculty/praj/avd-project-management-topics/P7%20-%20Writting%20Effective%20Design%20Reports.pdf>
  — write in proposal style (Problem → Result → Approach → Justification); use a **compliance matrix**; executive
  summary is a complete miniature, written last; **action captions** that state the message; every assertion backed
  by a number; no vague adjectives ("significant", "excellent"); define symbols at first use; cite as [n]; allocate
  pages before writing; build each page around a figure; red-team edit against the rubric; one editor for one voice;
  active voice, present tense for results. Sample rubric: exec summary 15 %, understanding of the problem 20 %,
  solution and substantiation 45 %, management 10 %, organisation (TOC, captions, grammar, references) 10 %.
- SDSU "How to win at DBF" <https://marien.sdsu.edu/how_to_win.pdf> — the report alone can win or lose; keep weight
  and balance current from day one; write sections as the work happens; a systems-engineering check-off list of the
  rules; review earlier winning reports.

---

## 5. Common mistakes and typical judge feedback

Public NAC judge feedback was not found; the list below comes from the rubric wording and the guides above.

1. **Over length or wrong spacing.** SAE scores only the first 30 pages (15 if single-spaced); DBF deducts 10 points
   per extra page. Keep the NAC abstract at 15 pages including cover and references.
2. **Content not where the grader looks.** DBF treats out-of-sequence content as missing; keep the template headings
   and the six named 2026-27 topics as visible headings.
3. **Claims without numbers** ("lightweight", "efficient", "leak-proof") — the VT guide's main complaint.
4. **Numbers that do not match the aircraft.** SAE and Aerothon measure the aircraft against the drawing and the
   report; NAC requires the abstract aircraft to be the one that flies.
5. **No weight-and-balance table, or CG given for one state only.** DBF wants empty and every payload configuration;
   for us also the partly released state.
6. **Drawings without dimensions, datum or CG**, or too small to read.
7. **Specification lists without reasons** (the public NAC abstract) and textbook theory copied in (plagiarism
   rules in SAE / Aerothon).
8. **Captions that only name the figure** ("Fig. 3 Drag polar").
9. **Mentioning banned items** — microcontroller-timed release, gyro, FPV — or a release needing two channels.
10. **Photos that are renders or do not show the build / the team** (template asks for team-at-work photos; workspace
    rule: real aircraft only).
11. **Executive summary longer than a page** or missing the key numbers (DBF scores an over-long summary 0).
12. **Mixed units, undefined symbols, no references.**
13. **No test evidence** — rubric items for testing and predicted-vs-measured exist in DBF, IMechE and Aerothon.
14. **Late or wrongly named submission** — 20 days before the event; name files clearly.

---

## 6. Recommended section outline (≤ 15 A4 pages, 1.5 spacing)

Principle: template headings as the skeleton; DBF / SAE content inside; every page built around one figure or table;
every number from `KEY_NUMBERS.md` / generated tables, estimates labelled.

**Page 1 — Cover / TEAM DETAILS (template block).** Title "Abstract for Zonal Round at IIT Madras — Boeing National
Aeromodelling Competition 2026-27"; team name, Unstop registration / team ID, flyer name(s), member table (Name,
Phone, E-mail, College, Branch & Year); zone. Add a key-data box (span, wing area, empty mass, design speed, predicted
score) and a one-line contents list. Hero render allowed here (renders are not construction photos).

**Page 2 — 1 Executive summary + compliance matrix.** ½ page: problem, chosen concept, why it scores well, key
numbers. ½ page: compliance matrix — each NAC rule → our value → margin → section (span, prop, T/W, motor type, radio,
receiver mode, no gyro / FPV / programming, metal prop, one channel, reservoir sealed / removable / internal, mass
limits if any, 2.5 % same-college rule).

**Page 3 — 2 Mission analysis and configuration choice [PLANE CONFIGURATION].** Score = water mass × 100 / empty
mass → plot of score vs empty mass with the sensitivity (points per gram saved); requirements decomposition (1 kg of
water, T/W ≤ 1.5 of *empty* weight → loaded T/W ≈ 1.5 × m_empty / (m_empty + 1000), hand-launch or ROG decision);
short weighted decision matrix of the concepts considered.

**Page 4 — 3 Configuration and dimensions [MODEL DETAILS].** Dimensioned 3-view (mm, datum, CG symbol, reservoir
outline) and a geometry table: span, root / tip chord, MAC, wing area, aspect ratio, airfoil, tail areas and volume
coefficients, fuselage length, prop.

**Pages 5–6 — 4 Aerodynamics, stability and performance.** Wing loading and CL at cruise; stall speed; **estimated
flight speed** (cruise and release speed) with method (AVL / hand calc); drag polar or L/D; neutral point and static
margin; constraint or thrust-required vs available chart; climb rate and endurance; time over the release zone at
the flight speed. CFD picture if one is used.

**Page 7 — 5 Structure and materials [CONSTRUCTION MATERIAL USED].** Material table (balsa 1.5 mm, birch ply 1.5 mm,
adhesives) with densities and strengths cited to FPL-GTR-190 or datasheets; design load case (load factor ×
loaded mass, landing case with full reservoir); spar and mount checks or FEA plot with margin.

**Page 8 — 6 Propulsion and electronics [DETAILS OF ALL ELECTRONICS].** Table: motor (make, kV), ESC, battery
(cells, mAh, C), propeller (≤ 13 in, non-metal), servos (model, torque, position), receiver (2.4 GHz, receiver mode),
transmitter (make, channels, release channel). Static thrust (measured or datasheet, labelled) vs 1.5 × empty
weight; current and endurance.

**Pages 9–11 — 7 Water system [EXPLAIN THE DROPPING MECHANISM].** One sub-heading per rule word:
7.1 Reservoir (volume incl. ullage, material, wall, mass, filling); 7.2 Mounting (location at CG, load path, retention
at n g, quick release for weighing, inspection access); 7.3 Release mechanism (one channel, servo and valve / door
kinematics, fail-safe closed, flow rate and time-to-empty vs time over zone, sequence figure); 7.4 Leakage
prevention (seal details, gasket / tape, vent design, leak test: fill, tilt, shake, dry-paper check, table of
results or the plan if not yet run).

**Page 12 — 8 Weight and balance, CG management.** Mass build-up table (item, mass, arm from datum, moment) with
estimate / weighed column; CG and static margin empty, full, 50 % released, empty after release; CG envelope plot;
ballast policy (none planned) and how CG is set and checked.

**Page 13 — 9 Safe operation, risks and tests.** Risk table (hazard, cause, effect, mitigation): leak, valve stuck,
servo brown-out, CG shift on release, structural failure, battery; failsafe settings (throttle cut, valve closed);
pre-flight checklist; range check; test plan and results (thrust, leak, release ground test, glide, empty and
loaded flights) with predicted vs measured where available.

**Page 14 — 10 Manufacturing and photographs [PHOTOGRAPHS OF THE MODEL AND THE TEAM].** Build sequence (jigs,
lamination of 1.5 mm stock), 4–6 photos of the real build with dated captions, at least one of the team working;
note that the full 5–10 photo set is in the zip.

**Page 15 — 11 Team expertise and organisation [LEVEL OF TEAM EXPERTISE]; nomenclature; references.** Roles,
past experience, timeline (short Gantt); compact nomenclature; numbered references (AIAA style).

---

## 7. Formatting recommendations ("standard formatting", A4, 1.5 spacing)

- **Base:** use the IIT Madras template if it appears; otherwise rebuild the 2019 template on A4. Keep its header
  text (competition name + year) and its upper-case section titles; number our sub-sections under them.
- **Page:** A4 portrait, margins 25 mm all round (template used 1 in; SAEINDIA 1 in left / 0.5 in others is the
  tightest accepted precedent). Page number "n / 15" in the footer; team name in the header.
- **Font:** body Calibri 11 pt (template default) or Times New Roman / Arial 12 pt; one family throughout; headings
  bold 14 / 12 pt; captions 10 pt; no text in figures below 9 pt (SAEINDIA / SAE guide).
- **Spacing:** 1.5 lines for all body text (rule). Tables, captions and drawings may be single-spaced (SAE exempts
  them from its spacing rule; a judgement call for NAC, so keep it modest). Justified or left-aligned, 6 pt after
  paragraphs.
- **Numbering:** sections 1, 1.1; figures "Figure n" and tables "Table n" in one sequence each; caption **below**
  figures and **above** tables; each caption states the message ("Reservoir centroid within 3 mm of the CG keeps
  static margin above x % while emptying"); every figure cited in the text before it appears.
- **Equations:** numbered (1), (2) at the right; symbols defined at first use; compact nomenclature table at the end.
- **Units:** SI throughout — mm, g (score uses grams), N, m/s, m²; angles in degrees; state "estimate" next to any
  value not measured.
- **Drawings:** 3-view with stated projection (first-angle per ACC, or third-angle per SAE), dimensions in mm,
  datum, CG symbol, summary-data table; one full A4 page.
- **References:** numbered [n] in order of citation, AIAA reference style
  (<https://www.aiaa.org/publications/journals/reference-style-and-format>, named in the DBF rules; not fetched);
  cite Wood Handbook FPL-GTR-190, component datasheets, the problem statement.
- **Files:** PDF with embedded fonts, compressed images (DBF and ACC cap at 20 MB; keep well below);
  name like `TeamName_Abstract_NAC2026-27_IITM.pdf` (template pattern) and `TeamName_BuildPhotos.zip` with 5–10
  JPEGs named by date and step.
- **Do not include:** ID-card scans unless the template asks for them (the rules require a bona fide certificate
  and ID card; bring them to the event), copied textbook theory, renders presented as build photos.

---

## 8. Open items

1. Get the 2026-27 IIT Madras abstract template (Unstop query / shaastra.org) and the zonal date; registration on
   Unstop closes 10 Dec 2026. Re-map Section 6 onto its headings if they differ.
2. Confirm whether the 15 pages include the cover and references (assumed yes).
3. Confirm the submission channel (e-mail address is a placeholder in the PS; 2024-25 IIT Madras used Unstop).
