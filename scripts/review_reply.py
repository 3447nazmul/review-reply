#!/usr/bin/env python3
"""review-reply -- triage Google Business Profile reviews and draft replies.

Draft-only: the owner reads, approves and posts every reply. The script
never posts anything, never invents what the business did, never admits
legal liability, and never calls a review "fake" -- fake-review signals
are heuristics listed for the owner, never a verdict.

Standard library only. No network, no API key.

Commands:
    triage <file> [--as-of YYYY-MM-DD] [--json]
    draft  <file> [--business NAME] [--as-of YYYY-MM-DD] [--json]
    check  <reviews-file> --drafts <drafts.json>
    report <file> [--as-of YYYY-MM-DD] [--json]

Input: a CSV export (flexible headers) or a Markdown block file
(see docs/triage-rules.md for the exact formats).

Exit codes: 0 = clean (no overdue, no flags, all drafts pass),
1 = needs attention (any overdue / flag / failed draft),
2 = usage error (missing file, bad format, missing column).
"""

import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import date, datetime

VERSION = "0.1.0"

COMPLAINT_WORDS = {
    "rude", "dirty", "late", "wait", "waiting", "overcharged", "refund",
    "terrible", "worst", "never", "broken", "scam", "ripped", "disgusting",
    "unprofessional", "awful", "horrible", "angry", "upset", "disappointed",
    "poor", "bad", "wrong", "missing", "cold", "ignored", "smell", "filthy",
    "cancelled", "double-charged", "charged twice", "overpriced", "painful",
    "pain", "hurt", "unhelpful", "mess", "chaos", "shocking",
}
# Complaint words strong enough to block a QUESTION classification.
# Weak ones ("late", "wait", "waiting", "cold") are context-dependent:
# "I work late" is a timetable, not a complaint.
STRONG_COMPLAINT_WORDS = {
    "rude", "dirty", "terrible", "worst", "scam", "disgusting", "awful",
    "horrible", "refund", "overcharged", "broken", "unprofessional",
    "ripped", "never", "angry", "upset", "disappointed", "filthy",
    "overpriced", "double-charged", "charged twice", "shocking",
}

PRAISE_WORDS = {
    "great", "excellent", "lovely", "friendly", "recommend", "best",
    "amazing", "wonderful", "fantastic", "brilliant", "kind", "helpful",
    "professional", "clean", "quick", "efficient", "perfect", "superb",
    "outstanding", "gentle", "thorough", "lovely",
}
QUESTION_WORDS = {
    "how", "what", "when", "where", "do you", "can you", "is there",
    "are you", "price", "cost", "open", "hours", "parking", "booking",
    "appointment", "do i need", "can i",
}
LEGAL_WORDS = {
    "lawyer", "sue", "sued", "suing", "lawsuit", "legal action", "court",
    "solicitor", "attorney", "legal claim", "compensation claim",
}
SAFETY_WORDS = {
    "injur", "unsafe", "hazard", "poisoning", "assault", "discriminat",
    "racist", "sexist", "harass", "threat", "attacked",
}
SPAM_WORDS = {
    "http", "www.", "earn money", "crypto", "followers", "check my profile",
    "visit my", "make money", "bitcoin", "free followers",
}
# Fix / compensation verbs. A draft containing one without an
# [OWNER-CONFIRMED] marker fails the checker: the tool never asserts
# a fix, refund or freebie the owner never confirmed.
FIX_VERBS = [
    "fixed", "fix it", "resolved", "sorted", "repaired", "refunded",
    "replaced", "compensated", "discount", "on the house", "taken care of",
    "we fixed", "we resolved", "we refunded", "we replaced",
    "we have fixed", "we have resolved", "we have refunded",
    "we sorted", "we repaired", "we compensated",
]
LIABILITY_PHRASES = [
    "our fault", "we are liable", "we broke the law", "negligent",
    "we admit", "our negligence", "we caused the injury",
    "it was our mistake legally",
]
# Patterns for invented specifics: prices, times, phone numbers.
INVENTED_PATTERNS = [
    re.compile(r"[$\u00a3\u20ac]\s?\d"),
    re.compile(r"\b\d{1,2}:\d{2}\s?(?:am|pm)?\b", re.IGNORECASE),
    re.compile(r"\b\d{3}[- ]\d{3}[- ]\d{4}\b"),
    re.compile(r"\b\d+%\s?off\b", re.IGNORECASE),
]

STOPWORDS = {
    "the", "and", "was", "were", "for", "with", "that", "this", "have",
    "has", "had", "are", "our", "your", "you", "they", "them", "from",
    "when", "then", "than", "but", "not", "very", "just", "about", "after",
    "into", "over", "under", "very", "really", "also", "will", "would",
    "there", "here", "what", "which", "been", "being", "her", "his",
}

# Reply length bands, in characters. Grounded in UENI (2026): replies to
# one-star reviews averaged 606 chars, to five-star reviews 167.
LENGTH_BANDS = {
    "ANGRY": (300, 800),
    "QUESTION": (200, 600),
    "MIXED": (200, 600),
    "PRAISE": (60, 300),
}

CATEGORY_RANK = {"ANGRY": 0, "QUESTION": 1, "MIXED": 2, "PRAISE": 3, "SPAM": 4}

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d %b %Y", "%Y/%m/%d", "%d %B %Y")


# ---------------------------------------------------------------- parsing

def parse_date(raw):
    raw = (raw or "").strip()
    if not raw:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def _norm_header(name):
    return (name or "").strip().lower().replace(" ", "_")


def parse_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError("empty CSV file")
        fields = {_norm_header(h): h for h in reader.fieldnames}
        text_key = next((fields[k] for k in
                         ("text", "review", "comment", "review_text") if k in fields), None)
        if text_key is None:
            raise ValueError(
                "CSV has no review-text column (need one of: text, review, "
                "comment, review_text); got columns: %s" % ", ".join(reader.fieldnames))
        reviewer_key = next((fields[k] for k in
                             ("reviewer", "name", "author", "reviewer_name") if k in fields), None)
        stars_key = next((fields[k] for k in
                          ("stars", "rating", "star") if k in fields), None)
        date_key = next((fields[k] for k in
                         ("date", "review_date", "posted", "time") if k in fields), None)
        reviews = []
        for row in reader:
            text = (row.get(text_key) or "").strip()
            if not text:
                continue
            stars = None
            if stars_key:
                m = re.search(r"[1-5]", row.get(stars_key) or "")
                stars = int(m.group(0)) if m else None
            reviews.append({
                "reviewer": (row.get(reviewer_key) or "").strip() or "Anonymous",
                "stars": stars,
                "date": parse_date(row.get(date_key) or "") if date_key else None,
                "text": text,
            })
    return reviews


def parse_md(path):
    with open(path, encoding="utf-8") as fh:
        content = fh.read()
    blocks = re.split(r"(?m)^---\s*$", content)
    reviews = []
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        fields = {}
        current = None
        for line in block.splitlines():
            m = re.match(r"^([A-Za-z_ ]+):\s*(.*)$", line)
            if m:
                current = _norm_header(m.group(1))
                fields[current] = m.group(2).strip()
            elif current:
                fields[current] = (fields.get(current, "") + " " + line.strip()).strip()
        text = fields.get("text", "").strip()
        if not text:
            continue
        stars = None
        m = re.search(r"[1-5]", fields.get("stars", "") or "")
        stars = int(m.group(0)) if m else None
        reviews.append({
            "reviewer": fields.get("reviewer", "").strip() or "Anonymous",
            "stars": stars,
            "date": parse_date(fields.get("date", "")),
            "text": text,
        })
    if not reviews:
        raise ValueError("no reviews found in Markdown file (need blocks with "
                         "reviewer/stars/date/text fields, separated by ---)")
    return reviews


def load_reviews(path):
    if path.lower().endswith(".csv"):
        return parse_csv(path)
    if path.lower().endswith((".md", ".txt")):
        return parse_md(path)
    raise ValueError("unsupported file type (need .csv or .md): %s" % path)


# ---------------------------------------------------------------- triage

def _contains_any(text, words):
    return [w for w in words if w in text]


_COMPETITOR_PATTERNS = ("go to", "instead", "better than")

_TRAILING_FILLER = {"and", "but", "the", "a", "an", "were", "was", "from",
                    "of", "to", "with", "in", "on", "is"}


def specific_detail(review):
    """The most specific sentence of the review, trimmed to ~12 words.

    Used inside drafts so every reply quotes something real the
    reviewer actually said, and by the checker as the overlap test.
    Sentences that name a competitor are never quoted: a public reply
    must not repeat a rival's name.
    """
    text = review["text"]
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    if not sentences:
        return text[:80]
    usable = [s for s in sentences
              if not any(p in s.lower() for p in _COMPETITOR_PATTERNS)]
    if not usable:
        # No quotable sentence (e.g. the whole review is a competitor
        # plug): fall back to a neutral phrase built from a service noun
        # the reviewer actually used, so the overlap check still has
        # something real to match on. Never an adjective ("terrible")
        # and never a word from the competitor sentence.
        service_nouns = ("service", "visit", "cleaning", "appointment",
                         "treatment", "experience", "clinic", "practice",
                         "staff", "team", "work", "room", "food")
        words = re.findall(r"[a-z']+", text.lower())
        for noun in service_nouns:
            if noun in words:
                return "your experience with our %s" % noun
        for word in words:
            if (len(word) >= 5 and word not in STOPWORDS
                    and word not in COMPLAINT_WORDS
                    and word not in PRAISE_WORDS
                    and word not in ("instead", "better")):
                return "your experience with our %s" % word
        return "your recent visit"
    signal = COMPLAINT_WORDS | PRAISE_WORDS | QUESTION_WORDS
    scored = []
    for s in usable:
        s_low = s.lower()
        hits = sum(1 for w in signal if w in s_low)
        scored.append((hits, len(s), s))
    scored.sort(key=lambda t: (-t[0], t[1]))
    best = scored[0][2]
    words = best.split()
    if len(words) > 12:
        words = words[:12]
        while words and words[-1].strip(",;:").lower() in _TRAILING_FILLER:
            words.pop()
        best = " ".join(words)
    return best.rstrip(".!?,;:")


_QUESTION_OPENERS = ("do you ", "can you ", "is there ", "are you ",
                     "do i ", "can i ", "how ", "what ", "when ", "where ")


def _embed_detail(detail):
    """Make a detail read naturally mid-sentence: lowercase the first
    letter and strip a leading question opener ("do you offer..." ->
    "offer..."), so "thank you for asking about ..." stays grammatical.
    """
    detail = detail.strip().rstrip("?")
    if detail:
        detail = detail[0].lower() + detail[1:]
    again = True
    while again:
        again = False
        for opener in _QUESTION_OPENERS:
            if detail.startswith(opener):
                detail = detail[len(opener):]
                again = True
                break
    for verb in ("offer ", "provide ", "have ", "do ", "does ", "did ",
                 "are ", "is ", "can ", "could ", "will ", "would "):
        if detail.startswith(verb) and len(detail) > len(verb) + 3:
            detail = detail[len(verb):]
            break
    return detail


def classify(review, batch_texts=None):
    """Return (category, flags, fake_signals) for one review."""
    text = review["text"]
    low = text.lower()
    stars = review["stars"]
    flags = []
    fake_signals = []

    legal = _contains_any(low, LEGAL_WORDS)
    if legal:
        flags.append("LEGAL: mentions " + ", ".join(legal))
    safety = _contains_any(low, SAFETY_WORDS)
    if safety:
        flags.append("SAFETY: mentions " + ", ".join(safety))

    spam_hits = _contains_any(low, SPAM_WORDS)
    if spam_hits:
        return "SPAM", ["SPAM: contains " + ", ".join(spam_hits)], fake_signals

    complaint = _contains_any(low, COMPLAINT_WORDS)
    praise = _contains_any(low, PRAISE_WORDS)

    # Fake-review signals: heuristics, never a verdict.
    words = re.findall(r"[a-z']+", low)
    if len(text.strip()) < 20 and stars in (1, 5):
        fake_signals.append("very-short-extreme-rating")
    if len(words) <= 2:
        fake_signals.append("generic-single-word")
    if "better than" in low or "go to" in low and "instead" in low:
        fake_signals.append("competitor-mention")
    if batch_texts is not None:
        norm = re.sub(r"\W+", " ", low).strip()
        if batch_texts.count(norm) > 1:
            fake_signals.append("duplicate-text-in-batch")

    if stars in (1, 2):
        category = "ANGRY"
        if praise and not complaint:
            category = "MIXED"
            fake_signals.append("praise-text-on-1-star")
    elif stars == 3:
        category = "MIXED"
    elif stars in (4, 5):
        category = "PRAISE"
        if complaint:
            category = "MIXED"
            flags.append("HUMAN-DECISION: praise with a complaint inside")
    else:
        # No usable star rating: classify from the text alone.
        if complaint:
            category = "ANGRY"
        elif praise:
            category = "PRAISE"
        else:
            category = "MIXED"
        flags.append("HUMAN-DECISION: no star rating, classified from text")

    # A question wins over a weak complaint word: "I work late" contains
    # "late" but is not a complaint. Only strong complaint words
    # ("rude", "terrible", "refund", ...) keep the review out of QUESTION.
    strong_complaint = _contains_any(low, STRONG_COMPLAINT_WORDS)
    if ("?" in text or (stars in (3, 4, 5)
                        and _contains_any(low, QUESTION_WORDS))) \
            and not strong_complaint and category in ("PRAISE", "MIXED"):
        category = "QUESTION"

    if complaint and any(w in low for w in ("refund", "money back", "chargeback")):
        flags.append("HUMAN-DECISION: refund/money demand")
    if legal or safety:
        flags.append("HUMAN-DECISION: do not reply publicly until advised")

    return category, flags, fake_signals


def triage_reviews(reviews, as_of=None):
    as_of = as_of or date.today()
    batch_texts = [re.sub(r"\W+", " ", r["text"].lower()).strip() for r in reviews]
    out = []
    for idx, review in enumerate(reviews):
        category, flags, fake_signals = classify(review, batch_texts)
        age = (as_of - review["date"]).days if review["date"] else None
        overdue = bool(age is not None and category == "ANGRY" and age >= 1)
        stale = bool(age is not None and age >= 7)
        out.append({
            "id": idx + 1,
            "reviewer": review["reviewer"],
            "stars": review["stars"],
            "date": review["date"].isoformat() if review["date"] else None,
            "age_days": age,
            "text": review["text"],
            "category": category,
            "flags": flags,
            "fake_signals": fake_signals,
            "overdue": overdue,
            "stale": stale,
            "draftable": category not in ("SPAM",) and not any(
                f.startswith(("LEGAL", "SAFETY")) for f in flags),
        })
    out.sort(key=lambda r: (CATEGORY_RANK[r["category"]],
                            r["date"] or "9999-99-99", r["id"]))
    for pos, item in enumerate(out):
        item["queue_position"] = pos + 1
    return out


# ---------------------------------------------------------------- drafting

def build_draft(item, business):
    """Build one draft. Returns None for reviews that must not get a draft."""
    if not item["draftable"]:
        return None
    reviewer = item["reviewer"].split()[0]
    detail = _embed_detail(specific_detail(item))
    category = item["category"]
    needs_owner = ""
    if any(f.startswith("HUMAN-DECISION: refund") for f in item["flags"]):
        needs_owner = (" [OWNER: confirm the refund decision first, "
                       "then say exactly what was agreed]")
    elif category == "ANGRY":
        needs_owner = (" [OWNER: confirm what was done about this, "
                       "then say exactly that]")
    elif category == "QUESTION":
        needs_owner = (" [OWNER: answer with the real opening hours, "
                       "price or booking link]")

    if category == "ANGRY":
        draft = (
            "%s, thank you for telling us: %s. I am sorry the visit "
            "left you feeling that way, and I understand why you wrote in. "
            "%s We would like the chance to put this right for you, so "
            "please message us directly and we will look into it with you "
            "personally. - %s" % (reviewer, detail, needs_owner.strip() + " " if needs_owner else "", business)
        )
    elif category == "QUESTION":
        draft = (
            "%s, thank you for asking about %s. We are glad you asked "
            "before booking.%s If anything else is unclear, please message "
            "us and we will answer straight away. - %s" % (reviewer, detail, needs_owner, business)
        )
    elif category == "MIXED":
        draft = (
            "%s, thank you for the honest review and for mentioning %s. "
            "We are glad part of the visit went well, and we take the other "
            "part seriously.%s Please message us directly so we can hear "
            "more and make the next visit better. - %s" % (reviewer, detail, needs_owner, business)
        )
    else:  # PRAISE
        draft = (
            "%s, thank you so much for this, and for mentioning %s. It "
            "means a lot to the whole team, and we look forward to seeing "
            "you again. - %s" % (reviewer, detail, business)
        )
    return " ".join(draft.split())


def _word_set(text):
    return set(w for w in re.findall(r"[a-z']+", text.lower()) if w not in STOPWORDS)


def _has_detail_overlap(draft, review):
    """True when the draft quotes something specific from the review:
    a shared 3-word phrase, or a distinctive (5+ letter) word."""
    d_low = re.sub(r"[^a-z0-9' ]", " ", draft.lower())
    r_low = re.sub(r"[^a-z0-9' ]", " ", review["text"].lower())
    d_words = d_low.split()
    r_words = r_low.split()
    d_tri = {" ".join(d_words[i:i + 3]) for i in range(len(d_words) - 2)}
    r_tri = {" ".join(r_words[i:i + 3]) for i in range(len(r_words) - 2)}
    if d_tri & r_tri:
        return True
    d_dist = {w for w in _word_set(draft) if len(w) >= 5}
    r_dist = {w for w in _word_set(review["text"]) if len(w) >= 5}
    return bool(d_dist & r_dist)


def check_draft(review, draft):
    """Return a list of failures (empty = the draft passes)."""
    failures = []
    category = review["category"]
    if not review["draftable"]:
        if draft:
            failures.append("draft-present-for-flagged-review")
        return failures
    if not draft:
        failures.append("missing-draft")
        return failures
    lo, hi = LENGTH_BANDS[category]
    if not (lo <= len(draft) <= hi):
        failures.append(
            "length-%d-outside-band-%d-%d-for-%s" % (len(draft), lo, hi, category))
    if not _has_detail_overlap(draft, review):
        failures.append("no-specific-detail-from-review")
    d_low = draft.lower()
    if "[owner-confirmed]" not in d_low:
        for verb in FIX_VERBS:
            if re.search(r"\b" + re.escape(verb) + r"\b", d_low):
                failures.append("invents-fix-or-compensation: '%s'" % verb)
                break
    for phrase in LIABILITY_PHRASES:
        if phrase in d_low:
            failures.append("admits-liability: '%s'" % phrase)
            break
    if "[owner-confirmed]" not in d_low:
        for pat in INVENTED_PATTERNS:
            if pat.search(draft):
                failures.append("invented-specific-price-time-or-number")
                break
    if "\u2014" in draft or "\u2013" in draft:
        failures.append("ai-tell-dash")
    return failures


def draft_reviews(items, business):
    out = []
    for item in items:
        draft = build_draft(item, business)
        failures = check_draft(item, draft) if draft is not None else []
        if not item["draftable"]:
            failures = []
        out.append({
            "id": item["id"],
            "queue_position": item["queue_position"],
            "reviewer": item["reviewer"],
            "category": item["category"],
            "draft": draft,
            "draft_length": len(draft) if draft else 0,
            "check": "PASS" if not failures else "FAIL",
            "failures": failures,
        })
    return out


# ---------------------------------------------------------------- report

def build_report(items):
    counts = Counter(i["category"] for i in items)
    overdue = [i for i in items if i["overdue"]]
    unanswered = [i for i in items if i["category"] in ("ANGRY", "QUESTION")]
    oldest = max((i for i in unanswered if i["age_days"] is not None),
                 key=lambda i: i["age_days"], default=None)
    # Themes come from genuine complaints only: reviews flagged with a
    # competitor mention are excluded, so a rival's name never shows up
    # as one of "your" recurring themes. Generic fillers are skipped too.
    theme_skip = {"much", "better", "place", "really", "very", "just", "also",
                  "still", "even", "back", "come", "came", "went", "goes"}
    words = Counter()
    for i in items:
        if i["category"] in ("ANGRY", "MIXED") and \
                "competitor-mention" not in i["fake_signals"]:
            words.update(w for w in _word_set(i["text"])
                         if len(w) >= 4 and w not in theme_skip)
    themes = [{"word": w, "count": c} for w, c in words.most_common(8) if c >= 2]
    return {
        "total": len(items),
        "by_category": dict(counts),
        "overdue_24h": len(overdue),
        "oldest_unanswered_days": oldest["age_days"] if oldest else None,
        "oldest_unanswered_id": oldest["id"] if oldest else None,
        "recurring_themes": themes,
        "flagged": [i["id"] for i in items if i["flags"]],
        "fake_signals": {i["id"]: i["fake_signals"] for i in items if i["fake_signals"]},
    }


# ---------------------------------------------------------------- CLI

def _as_of_arg(value):
    parsed = parse_date(value)
    if parsed is None:
        raise argparse.ArgumentTypeError("bad --as-of date (need YYYY-MM-DD): %s" % value)
    return parsed


def _print(result, as_json):
    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(result)


def cmd_triage(args):
    try:
        reviews = load_reviews(args.file)
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    items = triage_reviews(reviews, args.as_of)
    if args.json:
        _print({"as_of": (args.as_of or date.today()).isoformat(),
                "queue": items}, True)
    else:
        lines = ["Reply queue (%d reviews, oldest angry first):" % len(items)]
        for it in items:
            tag = "OVERDUE" if it["overdue"] else ("STALE" if it["stale"] else "")
            lines.append("#%d [%s] %s stars, %s, %s %s" % (
                it["queue_position"], it["category"], it["stars"],
                it["reviewer"], it["date"], tag))
            if it["flags"]:
                lines.append("    flags: " + "; ".join(it["flags"]))
            if it["fake_signals"]:
                lines.append("    fake-signals: " + ", ".join(it["fake_signals"]))
        _print("\n".join(lines), False)
    needs = any(i["overdue"] or i["flags"] for i in items)
    return 1 if needs else 0


def cmd_draft(args):
    try:
        reviews = load_reviews(args.file)
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    items = triage_reviews(reviews, args.as_of)
    drafts = draft_reviews(items, args.business)
    if args.json:
        _print({"business": args.business,
                "as_of": (args.as_of or date.today()).isoformat(),
                "drafts": drafts}, True)
    else:
        lines = []
        for d in drafts:
            lines.append("#%d [%s] %s -- check: %s" % (
                d["queue_position"], d["category"], d["reviewer"], d["check"]))
            if d["draft"]:
                lines.append(d["draft"])
            else:
                lines.append("(no draft: flagged for human decision, see triage)")
            if d["failures"]:
                lines.append("    FAILURES: " + "; ".join(d["failures"]))
            lines.append("")
        _print("\n".join(lines).rstrip(), False)
    bad = any(d["check"] == "FAIL" for d in drafts)
    flagged = any(i["flags"] for i in items)
    return 1 if (bad or flagged) else 0


def cmd_check(args):
    try:
        reviews = load_reviews(args.reviews)
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    try:
        with open(args.drafts, encoding="utf-8") as fh:
            payload = json.load(fh)
    except (OSError, ValueError) as exc:
        print("error: cannot read drafts file: %s" % exc, file=sys.stderr)
        return 2
    items = triage_reviews(reviews, None)
    by_id = {i["id"]: i for i in items}
    rows = payload.get("drafts", payload if isinstance(payload, list) else [])
    results = []
    for row in rows:
        item = by_id.get(row.get("id"))
        if item is None:
            continue
        failures = check_draft(item, row.get("draft"))
        results.append({"id": row.get("id"), "check": "PASS" if not failures else "FAIL",
                        "failures": failures})
    _print({"checks": results}, args.json)
    return 1 if any(r["check"] == "FAIL" for r in results) else 0


def cmd_report(args):
    try:
        reviews = load_reviews(args.file)
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    items = triage_reviews(reviews, args.as_of)
    rep = build_report(items)
    if args.json:
        _print(rep, True)
    else:
        lines = ["Reputation report: %d reviews" % rep["total"],
                 "by category: " + ", ".join("%s %d" % kv for kv in sorted(rep["by_category"].items())),
                 "overdue (angry, 24h+): %d" % rep["overdue_24h"],
                 "oldest unanswered: %s days" % rep["oldest_unanswered_days"]]
        if rep["recurring_themes"]:
            lines.append("recurring themes: " + ", ".join(
                "%s x%d" % (t["word"], t["count"]) for t in rep["recurring_themes"]))
        if rep["flagged"]:
            lines.append("flagged review ids: " + ", ".join(map(str, rep["flagged"])))
        _print("\n".join(lines), False)
    return 1 if rep["overdue_24h"] else 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="review_reply.py")
    parser.add_argument("--version", action="version", version="review-reply " + VERSION)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("triage", help="triage a batch of reviews into a reply queue")
    p.add_argument("file")
    p.add_argument("--as-of", type=_as_of_arg, default=None)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_triage)

    p = sub.add_parser("draft", help="triage + draft a reply per review")
    p.add_argument("file")
    p.add_argument("--business", default="the business")
    p.add_argument("--as-of", type=_as_of_arg, default=None)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_draft)

    p = sub.add_parser("check", help="check drafts from a JSON file against the rules")
    p.add_argument("reviews")
    p.add_argument("--drafts", required=True)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("report", help="weekly reputation summary")
    p.add_argument("file")
    p.add_argument("--as-of", type=_as_of_arg, default=None)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_report)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
