# review-reply — Review-Reply & Reputation Triage

Take a batch of unanswered Google Business Profile reviews, triage them
into a reply queue (angry first, 24h SLA), and draft a human, specific
reply per review in the business's voice. It drafts only; the owner
reads, approves and posts. It never posts, never invents what the
business did, never admits liability, and never calls a review fake.

## What it does

1. **Triage** every review: ANGRY / QUESTION / MIXED / PRAISE / SPAM.
   Stars set the base; the text overrides them (a 5-star review with a
   complaint inside is MIXED, not PRAISE; a 1-star review that only
   praises is MIXED with a fake-review signal).
2. **Queue** angry first, then questions, then mixed, then praise, spam
   last; oldest first inside a class. An unanswered ANGRY review is
   OVERDUE from 24 hours; any review 7+ days old is STALE.
3. **Flag** what needs a human: legal threats, safety claims, refund
   demands, praise-with-a-complaint, missing star ratings. LEGAL and
   SAFETY reviews get **no draft** — do not reply publicly until advised.
4. **Draft** one reply per draftable review: it quotes something
   specific the reviewer actually said, keeps UENI-grounded length
   bands (angry 300–800 chars, praise 60–300), and puts an
   `[OWNER: ...]` placeholder wherever a fix, refund or answer must be
   confirmed. It never writes "we fixed it" itself.
5. **Check** every draft: specific-detail overlap, length band,
   no-invention scan, liability scan, invented price/time/phone scan.
   A draft that fails is not a draft to post.

Fake-review signals are heuristics (`very-short-extreme-rating`,
`generic-single-word`, `competitor-mention`, `duplicate-text-in-batch`,
`praise-text-on-1-star`), never a verdict. A signal means: report to
Google if the owner agrees, keep the public reply short and neutral.

## Commands

```bash
python3 scripts/review_reply.py triage samples/gbp-reviews.md --as-of 2026-11-12
python3 scripts/review_reply.py draft samples/gbp-reviews.md --business "Riverside Dental Studio" --as-of 2026-11-12
python3 scripts/review_reply.py draft samples/gbp-reviews.csv --business "Riverside Dental Studio" --json
python3 scripts/review_reply.py check samples/gbp-reviews.md --drafts drafts.json
python3 scripts/review_reply.py report samples/gbp-reviews.md --as-of 2026-11-12
```

Input: a CSV export (flexible headers: `text`/`review`/`comment`,
`reviewer`/`name`, `stars`/`rating`, `date`) or a Markdown block file
(blocks separated by `---`, `reviewer:` / `stars:` / `date:` / `text:`).
Dates: `YYYY-MM-DD`, `DD/MM/YYYY`, `DD Mon YYYY`.

Exit codes: 0 = clean (no overdue, no flags, all drafts pass),
1 = needs attention (any overdue / flag / failed draft),
2 = usage error.

## How triage is decided

- **Stars first, text second.** 1–2 stars is ANGRY, 3 is MIXED, 4–5 is
  PRAISE — unless the text disagrees. Complaint words in a 4–5 star
  review make it MIXED; praise-only words in a 1–2 star review make it
  MIXED with a fake signal. No usable stars means classify from text.
- **Questions.** A `?` or question words with 3+ stars and no *strong*
  complaint words make it QUESTION. "I work late" contains "late" but
  is not a complaint: only strong words (rude, terrible, refund, scam...)
  block QUESTION. See `docs/triage-rules.md`.
- **Spam.** Links, promo and earnings words mean SPAM, no draft.
- **Legal / safety.** Lawyer, sue, lawsuit, court, injury, unsafe,
  discrimination and similar words mean no draft and a
  "do not reply publicly until advised" flag.

## How drafts are decided

- **Specific detail required.** Each draft quotes the review's most
  specific sentence (trimmed to ~12 words), never a sentence naming a
  competitor. The checker requires a shared 3-word phrase or a
  distinctive word with the review, or the draft fails.
- **Length bands**, from UENI 2026 (one-star replies averaged 606
  characters, five-star 167): ANGRY 300–800, QUESTION 200–600,
  MIXED 200–600, PRAISE 60–300.
- **Placeholders, not inventions.** A fix, refund or answer the owner
  never confirmed appears only as `[OWNER: ...]`. A draft asserting
  one fails the checker. `[OWNER-CONFIRMED]` is the only way a
  fix-verb passes, and only the owner writes it.
- **Liability and invented specifics** (prices, times, phone numbers)
  fail the checker the same way.

## Why this exists

Nine out of ten one-star reviews never get a reply (UENI 2026,
n=229,882), and the ones that do wait 19.5 days on average. Meanwhile
89% of consumers expect a reply and 50% are put off by templated ones
(BrightLocal 2026). The gap is not effort: owners who answer complaints
write 3.6x more than they write to happy customers. The gap is a
routine: answer the angry ones first, answer them today, and answer
each one like a person who read it. That routine is what this skill is.

It is not a GBP audit, not a posting tool, not legal advice, and it
does not work on Yelp or Facebook reviews in v0.1.0. It will not make
a bad business look good: if the reviews keep saying the same thing,
the report's recurring-themes line says so, and that is a job for the
owner, not for a draft.

## Humanizer pass

Every draft gets the team's humanizer pass before it is shown to the
owner: no em/en dashes, no "Thank you for your feedback" openers
without a specific detail, no three-part lists, no inflated words.
The checker enforces the mechanical half (detail overlap, dashes);
the owner enforces the human half.
