# Changelog

## 0.1.0 — data re-verified 2026-11-17 (no code change)

- UENI 2026 re-confirmed from the primary source (ueni.com, 229,882
  reviews, 18 months to 14 Aug 2026: 9.8% of one-star reviews
  replied, 19.5 days average, 606 vs 167 characters). BrightLocal
  Local Consumer Review Survey 2026 re-confirmed as the current
  edition (89% expect a reply, 50% put off by templates). No figures
  changed.
- Tests re-run 2026-11-17: 34/34 green. No version bump.

## 0.1.0 — 2026-11-12
- First sample. Triage (ANGRY / QUESTION / MIXED / PRAISE / SPAM) with
  text-based overrides, fake-review signals (heuristics, never a verdict),
  LEGAL / SAFETY / refund human-decision flags, 24h SLA ageing.
- Draft builder with specific-detail quoting, length bands grounded in
  UENI 2026 (606-char angry replies, 167-char praise replies), and
  [OWNER: ...] placeholders instead of invented fixes or answers.
- Checker: length bands, specific-detail overlap, no-invention scan,
  liability scan, invented price/time/phone scan, dash tell.
- 34 fixture tests, all passing, no network. Stdlib only.
