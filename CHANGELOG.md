# Changelog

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
