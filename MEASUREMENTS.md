# review-reply sample v0.1.0 — measurements

Re-verified 2026-11-17: UENI 2026 (primary source) and BrightLocal
2026 re-confirmed; no figures changed. Tests 34/34 green.

Built 2026-11-12, directly by the Chief (direct-only builds rule).
Sample-first; **not pushed yet** — push only after the user's
test-report confirmation AND after he creates the repo (name:
`review-reply`).

## Test runs (fixture-based, no network)

`python3 -m unittest discover -s tests` — **34 passed, 0 failed**,
three consecutive runs: 0.073s / 0.073s / 0.072s.

## Demo runs (samples/gbp-reviews.md, as-of 2026-11-12)

- `triage` — 10 reviews queued: ANGRY x5, QUESTION x1, MIXED x1,
  PRAISE x2, SPAM x1. First in queue: the 10-day-old 1-star review
  (Sarah Mitchell). CSV and Markdown inputs give identical categories.
  Exit 1 (overdue + flags present, by design).
- `draft` — 10 rows, 10 PASS: 8 drafts, all PASS; 2 no-draft
  (LEGAL review #6, SPAM review #9). Draft lengths: ANGRY 368
  (band 300-800), QUESTION 267 (200-600), MIXED 305 (200-600),
  PRAISE 162 (60-300). Exit 1 (flags present, by design).
- `check` on the written drafts JSON — exit 0.
- `report` — total 10; overdue (angry, 24h+) 5; oldest unanswered
  10 days; recurring themes: cleaning x2; flagged ids 6, 3, 4, 9.
- Input files never modified (tested).

## Fix round (first run: 34 tests, 2 failures)

1. QUESTION blocked by a weak complaint word: "I work late" contains
   "late", so a 3-star question classified MIXED. Fix: STRONG_COMPLAINT_WORDS
   — only strong words (rude, terrible, refund...) block QUESTION.
2. Owner-confirmed test draft was 291 chars, below the 300-char ANGRY
   band. The checker was right; the test draft was lengthened (test bug,
   not a script bug).

## Bugs found and fixed before the test run

3. Drafts quoted the competitor's name ("go to SmileWorks instead").
   Fix: competitor sentences are never quoted; fallback detail uses a
   service noun from the review ("your experience with our service").
4. Detail read badly mid-sentence ("about The receptionist was rude...").
   Fix: `_embed_detail` lowercases the first letter, strips question
   openers and a leading verb; ANGRY template changed to "telling us:".
5. The report listed the competitor as a recurring theme. Fix: reviews
   with a competitor-mention signal are excluded from themes; generic
   fillers skipped. Themes now: cleaning x2 only.
6. Fixtures said the 2026-11-11 angry reviews were not overdue; they
   are (age 1 day >= 24h). Fixture corrected: overdue_24h 3 -> 5.

## Honest limits

- Fake-review signals are heuristics, never a verdict. A short angry
  review from a real first-time customer looks like a fake one.
- The fix-verb list is a net, not a proof: a paraphrased fix
  ("all sorted now") can evade it. The owner is the final check.
- Injury claims phrased without injury words are not auto-flagged.
- The checker judges form (length, overlap, forbidden phrases), not
  tone, warmth or truth.
- GBP reviews only in v0.1.0; no Yelp/Facebook, no posting, no audit.
