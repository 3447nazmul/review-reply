# review-reply — adversarial review notes (written before the build)

Reviewer stance: try to kill this skill. Every objection below must be
answered in the built files, or the build does not ship.

## 1. The Agensi problem — the lane is not empty
The dossier's "near-empty lane" claim is wrong on Agensi: two
review-reply skills are live there today (review-reputation-agent and
the FREE customer-review-reply-generator). A GitHub-only lane check is
not enough; the marketplace where this skill would be listed already
has the product.
- Answer: the skill must not claim an empty lane anywhere. Its
  README + SKILL.md must say what is different and prove it in the
  demo: (a) GBP local-service focus vs marketplace products,
  (b) triage queue with 24h SLA, (c) stdlib scripts + fixture tests
  with measured runs, (d) code-enforced no-invention rule,
  (e) fake-review signals. If the demo cannot show (b)–(d) clearly,
  the build has failed its own differentiation test.

## 2. "Drafts only" is a weakness, not just a boundary
Both Agensi competitors also draft only. A buyer comparing three
draft-only tools picks on draft quality — which this skill cannot
prove with a script alone. The script's job is triage + guardrails,
not writing; the writing quality lives in SKILL.md guidance + the
humanizer pass. Risk: the script looks like a thin wrapper.
- Answer: the script must do work a prompt cannot do reliably:
  deterministic triage, priority ordering, SLA ageing, length
  guardrails, template detection, liability/invention scanning,
  fake-signal scoring, theme counting. Every one of those gets a
  fixture test. The draft text itself is template-guided, never
  generated prose pretending to be the owner's voice — the owner
  fills the two bracketed slots.

## 3. The no-invention rule is easy to claim, hard to enforce
A draft saying "we fixed the leak" when nobody fixed it is the
single most dangerous output. Keyword scanning ("we fixed", "refund",
"discount", "on the house") catches the obvious cases and misses
paraphrases ("sorted", "taken care of", "resolved").
- Answer: two layers. (1) The generator NEVER writes a fix/refund/
  compensation sentence itself — it only emits a `[OWNER: confirm
  what was done]` placeholder when the review demands one. (2) The
  checker scans drafts for a fix-verb list (fixed, resolved, sorted,
  repaired, refunded, replaced, compensated, discounted, free, on the
  house, taken care of) and fails any draft containing one without
  its paired `[OWNER-CONFIRMED]` marker. Document the residual gap
  honestly: paraphrase evasion is still possible; the owner is the
  final check. Never claim the scan is complete.

## 4. Fake-review signals are heuristics, not verdicts
A one-review account + 1 star + no detail could be a real angry
first-time customer. Calling it "fake" would be defamatory and wrong.
- Answer: output is `fake-signals: [list]` with a score, never a
  verdict of "fake". SKILL.md must say: signals trigger a "report to
  Google, do not accuse in public" path. The public reply for a
  suspected-fake review is short, neutral, and invites offline
  contact — it never says "this review is fake". The FTC rule and
  Google's 240M blocked reviews are context, not a licence to accuse.

## 5. Liability language
Anything resembling "sorry, it was our fault" in a legal-threat
review can be used against the business. The skill must not write
apologies that admit fault where a legal threat exists.
- Answer: reviews flagged LEGAL or SAFETY get NO draft at all — only
  a flag + a "do not reply publicly, seek advice first" note. The
  checker also rejects liability phrases ("our fault", "we are
  liable", "we broke the law", "negligent") in every draft.

## 6. Star-rating-only triage misleads
A 5-star review can contain a complaint ("great dentist, but the
wait was 40 minutes"); a 1-star review can be praise for a
competitor posted on the wrong profile. Pure star triage is wrong.
- Answer: triage uses stars AND text. Text signals override stars:
  complaint words in a 5-star review → MIXED with a question flag;
  praise words in a 1-star review → MIXED + fake-signal check.
  Tests must cover both cases.

## 7. Length guardrails must come from the data, not taste
UENI: 1-star replies average 606 chars, 5-star 167. A 1,000-char
reply to a thank-you is as wrong as a 50-char reply to a complaint.
- Answer: guardrails per class — ANGRY 300–800 chars, QUESTION
  200–600, MIXED 200–600, PRAISE 60–300. The checker fails drafts
  outside the band. Cite UENI in the docs with the numbers.

## 8. CSV parsing is where this breaks in real use
GBP CSV exports vary (columns, quoting, date formats, emoji, blank
rows). A parser that only accepts one perfect format fails on the
first real export.
- Answer: accept CSV with flexible headers (reviewer/name, stars/
  rating, date, text/review/comment), sniff the dialect, skip blank
  rows, accept ISO + common date formats (YYYY-MM-DD, DD/MM/YYYY,
  "12 Nov 2026"), tolerate missing reviewer/date. Also accept the
  Markdown list format. Tests cover: quoted commas, emoji, missing
  columns (fail with a clear error), blank lines, both date formats.

## 9. What "human, specific" means must be testable
"Drafts a human, specific reply" is untestable fluff unless the
checker enforces it.
- Answer: the template detector requires each draft to contain at
  least one specific detail token from the review (a quoted phrase
  of 3+ words, a named service, or a named staff member/place the
  reviewer mentioned). A draft with zero overlap fails. Tests cover
  a generic draft being rejected and a specific draft passing.

## 10. Scope creep to watch
Do NOT add: GBP audit, posting automation, review-request
campaigns, sentiment dashboards, multi-location rollups, Yelp/
Facebook support. v0.1.0 is GBP reviews, triage + draft + flags +
weekly report. Anything else is a second skill.

## Build checklist (gates before ZIP)
- [x] 34 fixture tests, all green (3 consecutive runs), no network in tests
- [x] Demo on the sample batch: every review triaged, queue order
  is angry-first then oldest-first, every draft passes the checker
- [x] A deliberately generic draft is REJECTED by the checker
- [x] A deliberately inventing draft ("we fixed it") is REJECTED
- [x] A legal-threat review gets NO draft, only a flag
- [x] Input files never modified (tested)
- [x] MEASUREMENTS.md records every number with its run
