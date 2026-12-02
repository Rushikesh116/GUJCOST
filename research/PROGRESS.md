# PROGRESS — SHRAVAN v2 research (started 2026-11-18)

## Phase 0 — setup (DONE)
- Proposal text extracted to notes/proposal_text.txt; lead review in notes/F-proposal-review.md (15 issues incl. pod self-righting flaw, BOM sum 45,750).

## Phase 1 — workstreams (subagents, sonnet) — DONE (A,B,C,D,E notes written)
- A competition intel -> notes/A-competition.md
- B locomotion/mechanics/motors -> notes/B-locomotion.md
- C perception + cheapest 3D mapping + victim sensing -> notes/C-perception.md
- D tiny-AI autonomy -> notes/D-tinyai.md
- E novelty/prior art/paper -> notes/E-novelty.md

## Phase 2 — synthesis (TODO)
- bom.py -> bom.csv (3 variants), checks.py (pod righting, time budget)
- report.md -> report.html (pandoc), sources.md, open report.html

## Resume notes
If relaunched: read this file, check which notes/*.md exist and are complete, re-run only missing workstreams, then synthesise.

## Phase 2 progress
- bom.py (v2 Rs 42,995 / 14.0%; lite Rs 34,085; pro Rs 63,740; proposal sum 45,750 verified) -> bom.csv, bom_tables.md DONE
- checks.py -> checks_out.md DONE (pod v1 bistable; time budget 292 s; torque/rpm)
- NEXT: report_part1.md + report_part2.md -> build.py (pandoc) -> report.md/report.html/sources.md
- report_part1.md + report_part2.md written; build.py -> report.md, report.html (TOC, inline SVG, 10 tables), sources.md (198 URLs) DONE 2026-11-18
## STATUS: COMPLETE. To rebuild after edits: python3 -I bom.py && python3 -I checks.py && python3 -I build.py
