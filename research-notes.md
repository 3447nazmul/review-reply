# review-reply — research notes (re-verified live 2026-11-12)

Source dossier: `~/workspace/dev-agent-team/deep-research/market-research-skill-ideas-next-10-2026-11-11.md`
Rank 2 — Review-Reply & Reputation Triage (`review-reply`). This file
re-verifies every demand and lane claim live, today, before building.

## Demand — VERIFIED on primary sources

### UENI review-response study (primary page read 2026-11-12)
https://ueni.com/blog/google-review-response-study/ — published 2026-08-19.
Dataset: 229,882 Google reviews of small businesses, 18 months to
2026-08-14, from Google Business Profiles connected to the UENI platform.
- Only **9.8% of one-star reviews ever got a public reply**.
- Five-star reviews got a reply **29.3%** of the time (3x as often).
- Two-, three- and four-star reviews: **10.2%–13.9%** reply rates.
- When a one-star review was answered it took **19.5 days on average**
  (n=1,507 replies). Even five-star thank-yous took 18.4 days.
- Replies to one-star reviews averaged **606 characters vs 167** for
  five-star (3.6x) — owners who answer complaints answer them properly;
  the barrier is dread/routine, not effort.
- Caveat (on the page itself): "no reply" means no *public* reply; the
  dataset is one platform's businesses on one review site, not a random
  sample of all SMBs. Stated in the skill's evidence doc, never hidden.

### BrightLocal Local Consumer Review Survey 2026 (primary page read 2026-11-12)
https://www.brightlocal.com/research/local-consumer-review-survey/ —
published 2026-02-11, panel of 1,002 US adults.
- **89%** of consumers expect business owners to respond to reviews.
- **42%** unlikely to use a business that ignores reviews entirely.
- **80%** more likely to use a business that responds to ALL reviews
  (vs 45% that replies only to positives, 47% only to negatives).
- **50% put off by templated / generic replies** — VERIFIED on the
  primary page this run (the 2026-11-11 dossier listed it as NOT
  re-verified; the live page states it twice, L334 and L343).
- **19% expect a same-day reply** (up from 6% in 2025); **32% by the
  next day** (up from 18%); **81% within a week**.
- **97%** read reviews; 47% won't use a business with fewer than 20
  reviews; 74% only care about reviews from the last 3 months.
- Fake reviews: FTC fake-review rule (2024); Google blocked **240M**
  fake/policy-breaking reviews in 2024; 97% of consumers think
  businesses should face punishment for fake reviews.
- Caveat: stated preference, not observed behaviour; no fieldwork date
  disclosed by BrightLocal.

### NOT headlined
- Womply "35% more revenue" (2019, 200,000+ SMBs): correlation, not
  causation. Quoted only with that label, never as a promise.
- Wang & Chaudhry (Journal of Marketing Research, 2018): management
  responses to negative reviews shifted later reviewers positively;
  responses to positive reviews had a negative externality. Noted in
  evidence doc, not a headline claim.

## Lane — VERIFIED live (GitHub API 2026-11-12)

Search `review reply skill claude` (code search API): **41 repos total**
— exact same count as the dossier. Top result is an App Store
policy-compliance checker (106★, devsemih/appstore-review-skill) — not
a reply tool. Exact-function repos, all with no adoption:
- `reputemap/review-skills` — **0★**, pushed 2026-08-02. Google review
  management, but routes through a **paid hosted ReputeMap MCP server**
  (credits + Bearer <redacted>), not local-free.
- `shreydatalab/review-responder` — **0★**, pushed 2026-06-21. Drafts
  on-brand replies with guardrails + audit-log receipt; single-purpose,
  no adoption.
- `super3hahaha/review-reply` — **0★**. Google Play review replies,
  Chinese-language skill. Same name, different platform + language.
- `buildwithreef/claude-skills` — **0★**. A 12-skill SMB bundle with
  review replies as one item among twelve, not a dedicated triage tool.
- `Ootto-AI/claude-support-skills` — **2★**. Customer-support draft
  replies, not review triage.
- `heliodcf/gmb-skill` — **12★**, pushed 2026-04-09. GBP specialist,
  16 modules; review management is one module among 16, not the product.

Local inventory: no review/reputation skill installed (`li-reply` is
LinkedIn replies; `review-animations` is animation review — different).

## Agensi — NOT EMPTY (correction to the dossier)

The 2026-11-11 dossier said "no review-reply skill on the fetched
browse page" — that fetch was one paginated page, not exhaustive.
Live site search 2026-11-12 finds TWO:
- `review-reputation-agent` — "Scale Your Reputation Management":
  Google Business / Yelp replies, sentiment analysis, risk assessment,
  policy guardrails, review-request templates. Closest overlap.
- `customer-review-reply-generator` — **FREE ($0)**: three tones per
  review, de-escalation paths for 1–2 stars, private follow-up scripts.
  BUT it is marketplace/product reviews (Amazon, eBay, Shopify), not
  Google Business Profile local-service reviews.

Differentiation for this build (must be real, in the files):
1. **Google Business Profile local services** (dental, cleaning,
   trades — the team's actual lead niches), not marketplace products.
2. **Triage queue first**: angry-first, oldest-first, 24h SLA flag —
   the queue is the product; drafting is step two.
3. **Tested, local, stdlib**: Python stdlib scripts with fixture
   tests and measured runs — the Agensi listings show no tests.
4. **No-invention rule enforced by code**: a draft that asserts a fix,
   refund or discount the owner never confirmed is rejected by the
   checker; placeholders force owner confirmation.
5. **Fake-review signals + human-decision flags** as first-class
   output (legal threat, safety claim, refund demand, discrimination
   allegation, spam, single-review account).
6. **Humanizer pass** on every draft: specific detail from the review
   required, template detector rejects copy-paste replies (BrightLocal:
   50% put off by templated replies — the skill must not produce them).

## Feasibility
High. SKILL.md + stdlib scripts (triage rules, draft builder,
length guardrails keyed to UENI's observed 606/167-char pattern,
fake-signal heuristics) + the team's existing `humanizer` pass for
drafts. No API key, no Google Business Profile login — drafting only;
the owner posts. Input: CSV export or pasted Markdown list.

## Boundary (from the dossier, kept)
Draft-only, Google Business Profile reviews. Not a GBP audit, not a
posting tool, not legal advice. Never invents what the business did.
Never admits legal liability. Never incentivises reviews (Google
policy + FTC fake-review rule). A draft is a draft until the owner
approves and posts it.
