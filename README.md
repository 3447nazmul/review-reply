# review-reply

**Answer the angry reviews first — with replies that read like a person who read them.**

Nine out of ten one-star Google reviews never get a reply at all
(UENI 2026, n=229,882). The ones that do wait 19.5 days on average.
Meanwhile 89% of consumers expect a reply, and 50% are put off by
templated ones (BrightLocal 2026). The problem is not effort: owners
who answer complaints write 3.6x more than they write to happy
customers. The problem is a routine.

`review-reply` is that routine. Give it a batch of Google Business
Profile reviews and it triages them into a reply queue (angry first,
24h SLA), flags the ones a human must decide (legal threats, safety
claims, refund demands), spots fake-review signals, and drafts one
human, specific reply per review. It drafts only. The owner reads,
approves and posts.

## Why this one

- **The queue is the product.** Most reply tools start drafting. This
  one starts by ordering: the oldest angry review is #1, because that
  is the review every future customer reads first.
- **Specific or it fails.** Every draft must quote something the
  reviewer actually said. A generic draft is rejected by the checker,
  not just frowned at. Templated replies put off 50% of consumers.
- **It never invents the fix.** A draft never says "we fixed it",
  "we refunded you" or "we are open until 9pm" unless the owner
  confirmed it. Unconfirmed fixes appear only as `[OWNER: ...]`
  placeholders, and a draft asserting one fails the check.
- **Legal and safety reviews get no draft.** A review mentioning a
  lawyer or an injury is flagged "do not reply publicly until advised".
  No tool should write that reply for you.
- **Tested, local, free.** Python standard library only, 34 fixture
  tests, no network, no API key, no data leaves your machine.

## Quick start

```bash
python3 scripts/review_reply.py triage samples/gbp-reviews.md --as-of 2026-11-12
python3 scripts/review_reply.py draft samples/gbp-reviews.md --business "Riverside Dental Studio" --as-of 2026-11-12
python3 scripts/review_reply.py report samples/gbp-reviews.md --as-of 2026-11-12
```

Exit codes: 0 = clean, 1 = needs attention (overdue / flags / failed
draft), 2 = usage error. Input: CSV export or Markdown blocks.

## Demo

`samples/gbp-reviews.md` — 10 invented reviews for a fictional dental
studio: 5 ANGRY (one legal, one refund demand, one competitor plug
posted twice), 1 QUESTION, 1 MIXED, 2 PRAISE, 1 SPAM. Triage puts the
10-day-old 1-star review first, flags 3 reviews for a human, drafts 8
replies, and all 8 pass the checker. Overdue (angry, 24h+): 5.

## What it is not

Not a GBP audit, not a posting tool, not a Yelp/Facebook tool in
v0.1.0, not legal advice. Fake-review signals are heuristics, never a
verdict: a short angry review from a first-time customer can look
exactly like a fake one, so the skill says "signal", never "fake".
It cannot judge tone or truth; it checks form. The owner is the final
check on every reply.

## Lane, honestly

GitHub's lane is thin (41 repos; the exact-function ones are 0★ with
no adoption). Agensi is not empty: `review-reputation-agent` and the
free `customer-review-reply-generator` already list there. The free one
is marketplace product reviews (Amazon/eBay/Shopify), not Google
Business Profile local services. This skill's difference is the triage
queue with a 24h SLA, the tested stdlib scripts, the code-enforced
no-invention rule and the fake-review signals — all of it demonstrated
in the sample run, not claimed on the listing page.

## License

MIT.
