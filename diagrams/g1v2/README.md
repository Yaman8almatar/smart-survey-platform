# Graduation 1 diagrams, standard v2, batch 2 (2026-12-12, D-388, D-389)

```
Unzip into the repository as diagrams/g1v2/ (by hand, before TASK-84). Code read: develop b4510da.
Standard: claude/DIAGRAM-STANDARD-G1.md v2, APPROVED by the supervisor on 12 Dec 2026.
Page fit: printed font = drawn size x min(1, 453.5 / width pt, 666 / height pt) >= 7.95 pt.
  python tools/check_pages.py uc cls seq act   ->  ALL PASS: 18 figures
  python tools/check_seq_rules.py seq          ->  RULES PASS: 7 diagrams
```

| Folder | Figures | Use in the report |
|---|---|---|
| uc | uc-overview (16 use cases, square), uc-respondent, uc-provider, uc-admin | 4.7.1 |
| cls | cls-overview: the high-level class diagram, also page 1 of the low level (relationships) | analysis chapter; design chapter page 1 |
| cls | cls-classes: page 2 of the low level, the 12 classes with their main attributes and operations (abridged) | design chapter page 2 |
| cls | cls-d1 to cls-d4: every attribute and operation, by area | Appendix B.1.1 |
| seq | head.iuml (style, layer colours, legend) and UC-04 send in six parts plus sd UC-04 May answer | 4.7.4; TASK-84 draws the rest |
| act | uc04-activity-answer | 4.7.5 |
| seminar-UC-04 | the seminar case: description, sequence part 1, activity | Seminar 2 |
| tools | check_pages.py, check_seq_rules.py | used by TASK-84 |

Tools that drew them: PlantUML 1.2025.8 (sequence, activity); a hand-placed SVG renderer for use case and class
figures (ucdraw.py, clsdraw.py, rendered with rsvg-convert at 300 dpi), whose check() reports lines through boxes,
overlapping labels, crossings and text that overflows its box. Mermaid was tried for the class diagrams on 12 Dec
and rejected: automatic layout crossed lines and overlapped labels, it has no association class, and it put the 12
classes in one row (D-389 (1)).
