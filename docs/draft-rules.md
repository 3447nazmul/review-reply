# Draft rules

## What a draft is
A starting text for the owner to approve, edit and post. The owner is
the final check. A draft is never posted by this skill.

## Shape per category
- **ANGRY**: thank the reviewer, quote the specific thing they said,
  apologise for the *experience* (never admit fault), put an
  `[OWNER: confirm what was done]` placeholder where a fix is claimed,
  invite direct contact. 300–800 chars.
- **QUESTION**: thank, restate the question in the owner's words, put
  an `[OWNER: answer with the real hours/price/link]` placeholder.
  Never invent opening hours, prices or links. 200–600 chars.
- **MIXED**: thank for the honesty, name the good part and the bad
  part, invite direct contact. 200–600 chars.
- **PRAISE**: short, warm, name the specific thing praised. 60–300 chars.
- **SPAM / LEGAL / SAFETY**: no draft at all.

Length bands are grounded in UENI 2026: replies to one-star reviews
averaged 606 characters, to five-star reviews 167.

## Hard rules (enforced by `check_draft`, not just guidance)
1. **Specific detail required.** Every draft must share a 3-word phrase
   or a distinctive (5+ letter) word with the review. A generic draft
   ("Thank you for your feedback") fails. BrightLocal 2026: templated
   replies put off 50% of consumers.
2. **No invention.** A draft containing a fix/compensation verb
   (fixed, resolved, refunded, replaced, discounted, "on the house"...)
   fails unless it carries `[OWNER-CONFIRMED]`. The generator itself
   never writes such a sentence: it only emits `[OWNER: ...]`.
3. **No liability.** "Our fault", "we are liable", "negligent" and
   similar phrases fail every draft.
4. **No invented specifics.** Prices, times and phone-like numbers
   fail unless `[OWNER-CONFIRMED]`.
5. **No competitor names.** The quoted detail never comes from a
   sentence naming a rival ("go to X instead"). The fallback detail
   uses a service noun from the review instead.
6. **No AI tells.** Em/en dashes in a draft fail the check.
   (Full humanizer pass guidance lives in SKILL.md.)

## Residual gaps, stated honestly
- A paraphrased fix ("all sorted now") can evade the verb list; the
  owner is the final check. The list is a net, not a proof.
- Injury claims phrased without injury words are not auto-flagged
  (e.g. "wrong tooth" + "pain" without "lawyer" is caught only if a
  legal word appears). The owner reads every ANGRY review.
- The checker cannot judge tone, warmth or truth. It checks form.
