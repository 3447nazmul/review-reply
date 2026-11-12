# Triage rules

## Input formats
- **CSV**: flexible headers. Text column: `text` / `review` / `comment` /
  `review_text` (one is required). Reviewer: `reviewer` / `name` /
  `author`. Stars: `stars` / `rating`. Date: `date` / `review_date` /
  `posted`. Blank rows skipped; quoted commas and emoji handled by the
  `csv` module. Missing text column is a clear error, exit 2.
- **Markdown**: blocks separated by a line containing only `---`, each
  block `key: value` lines (`reviewer`, `stars`, `date`, `text`).
- **Dates**: `YYYY-MM-DD`, `DD/MM/YYYY`, `DD Mon YYYY`, `YYYY/MM/DD`.
  An unparseable date becomes "unknown" (no ageing) rather than an error.

## Categories
| Category | Rule |
| --- | --- |
| ANGRY | 1–2 stars. Or no stars + complaint words. |
| MIXED | 3 stars. Or 4–5 stars with complaint words. Or 1–2 stars with only praise words. |
| PRAISE | 4–5 stars, no complaint words. |
| QUESTION | 3–5 stars with a `?` or question words and no *strong* complaint words. |
| SPAM | Link/promo/earnings words. No draft. |

Strong complaint words (block QUESTION): rude, dirty, terrible, worst,
scam, disgusting, awful, horrible, refund, overcharged, broken,
unprofessional, ripped, never, angry, upset, disappointed, filthy,
overpriced, double-charged, charged twice, shocking. Weak ones
("late", "wait", "cold") do not block QUESTION: "I work late" is a
timetable, not a complaint.

## Flags (human decision)
- `LEGAL`: lawyer / sue / lawsuit / court / solicitor / attorney.
  No draft. Do not reply publicly until advised.
- `SAFETY`: injury / unsafe / hazard / poisoning / assault /
  discrimination / racist / sexist / harass / threat.
  No draft. Same rule as LEGAL.
- `HUMAN-DECISION: refund/money demand`: draft is allowed but must
  carry an `[OWNER: confirm the refund decision first]` placeholder
  and must never promise a refund.
- `HUMAN-DECISION: praise with a complaint inside`: 4–5 stars that
  still complain; classified MIXED so the complaint is not thanked away.
- `HUMAN-DECISION: no star rating`: classified from text alone.

## Fake-review signals (heuristics, never a verdict)
`very-short-extreme-rating`, `generic-single-word`,
`competitor-mention`, `duplicate-text-in-batch`,
`praise-text-on-1-star`. A signal means: report to Google if the owner
agrees, and keep the public reply short and neutral. The skill never
writes "this review is fake" and never accuses anyone in public.

## Queue order and SLA
Angry first, then questions, then mixed, then praise, spam last.
Inside a class, oldest first. An unanswered ANGRY review is OVERDUE
from 24 hours (age >= 1 day); any review 7+ days old is STALE.
The 24h rule follows BrightLocal 2026: 19% expect a same-day reply,
81% expect one within a week.
