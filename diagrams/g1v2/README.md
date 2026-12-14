# Graduation 1 diagrams, standard v2 (batch 2 2026-12-12, D-388, D-389; sequence update 2026-12-13, D-394)

```
Batch 2 was unzipped as diagrams/g1v2/ before TASK-84; TASK-84 drew the sequence diagrams (PR #130); the update
  of 13 Dec (TASK-84B) sets every activation bar, writes full paths and splits three overviews. Code read: b4510da.
Standard: claude/DIAGRAM-STANDARD-G1.md v2, APPROVED by the supervisor on 12 Dec 2026.
Page fit: printed font = drawn size x min(1, 453.5 / width pt, 666 / height pt) >= 7.95 pt.
  python tools/check_pages.py uc cls seq act   ->  ALL PASS: 99 figures
  python tools/check_seq_rules.py seq          ->  RULES PASS: 88 diagrams
  python tools/check_activations.py seq        ->  ACTIVATIONS PASS: 88 diagrams
Activation bars (standard S6, D-267 (1)): written by tools/set_activations.py, checked by check_activations.py.
Layout: `!pragma teoz true` in every sequence file where the figure fits with it (84 of 88; teoz draws a bar on
  through a ref box); the four others use the default layout.
```

| Folder | Figures | Use in the report |
|---|---|---|
| uc | uc-overview (16 use cases, square), uc-respondent, uc-provider, uc-admin | 4.7.1 |
| cls | cls-overview: the high-level class diagram, also page 1 of the low level (relationships) | analysis chapter; design chapter page 1 |
| cls | cls-classes: page 2 of the low level, the 12 classes with their main attributes and operations (abridged) | design chapter page 2 |
| cls | cls-d1 to cls-d4: every attribute and operation, by area | Appendix B.1.1 |
| seq | head.iuml (style, layer colours, legend), 88 design-level sequence diagrams, INDEX.md (frame, lifelines, code read) | 4.7.4 and Appendix B |
| act | uc04-activity-answer | 4.7.5 |
| seminar-UC-04 | the seminar case: description, sequence part 1, activity | Seminar 2 |
| tools | check_pages.py, check_seq_rules.py, check_activations.py, set_activations.py | page fit, standard rules, bars |

Tools that drew them: PlantUML 1.2025.8 (sequence, activity); a hand-placed SVG renderer for use case and class
figures (ucdraw.py, clsdraw.py, rendered with rsvg-convert at 300 dpi), whose check() reports lines through boxes,
overlapping labels, crossings and text that overflows its box. Mermaid was tried for the class diagrams on 12 Dec
and rejected: automatic layout crossed lines and overlapped labels, it has no association class, and it put the 12
classes in one row (D-389 (1)).
