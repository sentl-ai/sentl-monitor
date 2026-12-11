"""The insights that explain a figure (DEVPLAN M2b): which fact the answers state, the
sources most cited by the answers giving an outdated fact or a low score, how many distinct readings the rounds are,
episodes inside a period, answers that found no evidence, and who wrote the cited pages."""

import functools
import re
from collections import Counter
from urllib.parse import urlparse

from .common import REDIRECT_HOSTS, fold, folded, prose
from .facts import held
from .i18n import FORMER, MISSING_EVIDENCE, THIRD_PERSON

TOP_SOURCES = 5
EPISODE_EARLIER = 5
EPISODE_RUNS = 3
EPS = 1e-9


def fact_terms(question, day=None, lang=None):
    """The current and outdated terms of the facts a question holds on `day` (every fact when None), with `former`, the
    phrases that mark an outdated term as past: those of the answers' language `lang` (every language's when it has
    none) and the facts' own. None when the facts hold no term."""
    terms, own = {"current": [], "outdated": []}, []
    for fact in held(question, day):
        for kind in terms:
            values = fact.get(kind) if isinstance(fact.get(kind), list) else []
            terms[kind] += [t for t in values if isinstance(t, str) and t.strip() and t not in terms[kind]]
        phrases = fact.get("former") if isinstance(fact.get("former"), list) else []
        own += [p for p in phrases if isinstance(p, str) and p.strip() and p not in own]
    if not (terms["current"] or terms["outdated"]):
        return None
    return {**terms, "former": _former(lang, tuple(own))}


@functools.lru_cache(maxsize=None)
def _former(lang, own):
    patterns = [p for code in ([lang] if lang in FORMER else list(FORMER)) for p in FORMER[code]]
    patterns += [r"(?<!\w)" + re.escape(tight(fold(p.strip()))) + r"(?!\w)" for p in own]
    return re.compile("|".join(f"(?:{p})" for p in patterns))


CURRENCY_SPACE = re.compile(r"(?<=\d)\s+(?=[€£$¥])|(?<=[€£$¥])\s+(?=\d)")


def tight(text):
    """Text with no space between a number and a currency sign, on either side."""
    return CURRENCY_SPACE.sub("", text)


@functools.lru_cache(maxsize=None)
def _as_terms(answer):
    return tight(folded(answer))


# A phone number or another code: digits with spaces, dots, dashes, slashes or brackets between them, six digits or more.
IDENTIFIER = re.compile(r"\+?[\d\s./()-]+")
IDENTIFIER_DIGITS = 6


@functools.lru_cache(maxsize=None)
def _term(term):
    """A fact term matched on word boundaries and never inside a longer number: "10 €" is not
    stated by "12,10 €", nor "£2" by "£2.10". A phone number or another code is matched on its
    digits, whatever separates them: "800 123 456" is stated by "800123456" and "800-123-456"."""
    digits = re.sub(r"\D", "", term)
    if IDENTIFIER.fullmatch(term.strip()) and len(digits) >= IDENTIFIER_DIGITS:
        return re.compile(r"(?<![\d,])" + r"[\s./()-]*".join(digits) + r"(?![.,]?\d)")
    return re.compile(r"(?<!\w)(?<!\d[.,])" + re.escape(tight(folded(term))) + r"(?![.,]?\d)(?!\w)")


# The sentences of an answer, split as `period` splits them to find a namesake.
SENTENCES = re.compile(r"(?<=[.!?])\s+|\n+")


@functools.lru_cache(maxsize=None)
def _sentences(answer):
    return tuple(tight(folded(s)) for s in SENTENCES.split(answer) if s.strip())


def _only_as_past(answer, outdated, former):
    """Whether every sentence of the answer stating an outdated term marks it as past (`former`)."""
    found = False
    for sentence in _sentences(answer):
        if any(_term(t).search(sentence) for t in outdated):
            if not former.search(sentence):
                return False
            found = True
    return found


def classify(answer, terms):
    """`current_only`, `outdated_only` or `both`, by the terms the answer states (folded like
    aliases); None when it states neither. An outdated term stated only in sentences that mark it
    as past (`terms["former"]`: "has left", "l'ex direttore") states the current fact."""
    if answer is None:
        return None
    text = _as_terms(answer)
    current = any(_term(t).search(text) for t in terms["current"])
    outdated = any(_term(t).search(text) for t in terms["outdated"])
    if outdated and terms.get("former") and _only_as_past(answer, terms["outdated"], terms["former"]):
        current, outdated = True, False
    return {(True, False): "current_only", (False, True): "outdated_only", (True, True): "both"}.get((current, outdated))


def fact_cell(responses, terms):
    """The answers stating a fact's terms. `terms` may be a function giving each answer's terms, those of the fact that
    held on the day its run started: an answer with none is not counted."""
    of = terms if callable(terms) else (lambda r: terms)
    given = [(r, of(r)) for r in responses if r["answer"] is not None]
    given = [(r, found) for r, found in given if found]
    kinds = Counter(classify(r["answer"], found) for r, found in given)
    stating = kinds["current_only"] + kinds["outdated_only"] + kinds["both"]
    return {"given": len(given), "stating": stating, "current_only": kinds["current_only"],
            "outdated_only": kinds["outdated_only"], "both": kinds["both"],
            "current_share": (kinds["current_only"] + kinds["both"]) / stating if stating else None}


def top_sources(group, opposite):
    """The five domains cited by most answers of a group, ties broken by domain name, each with
    its count and share in the group and in the opposite group. A share is out of the group's
    answers that cite a source; a group whose answers cite nothing gets no list. `group` and
    `opposite` are lists of the sets of domains each answer cites."""
    group, opposite = [found for found in group if found], [found for found in opposite if found]
    if not group:
        return []
    here = Counter(d for found in group for d in found)
    there = Counter(d for found in opposite for d in found)
    return [{"domain": d, "citing": n, "answers": len(group), "share": n / len(group),
             "other": {"citing": there[d], "answers": len(opposite),
                       "share": there[d] / len(opposite) if opposite else None}}
            for d, n in sorted(here.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP_SOURCES]]


def page_of(source):
    """A cited page as host and path, without query or fragment. A grounding redirect's URL
    differs on every call, so its page is the domain its title names."""
    parts = urlparse(source.get("url") or "")
    host = (parts.hostname or "").lower()
    if host in REDIRECT_HOSTS:
        return source.get("domain") or host
    return host.removeprefix("www.") + parts.path.rstrip("/")


def readings(responses):
    """Answers given, counting as one reading the rounds of a question–model pair in one run
    that cite the same ordered list of pages; an answer citing nothing is a reading of its own."""
    given = [r for r in responses if r["answer"] is not None]
    lists = {(r["run"], r["question"], r["model"], tuple(page_of(s) for s in r["sources"]))
             for r in given if r["sources"]}
    return len(lists) + sum(1 for r in given if not r["sources"])


def episodes(earlier, current):
    """Runs of this period whose value lies outside the range of the runs before them (the
    previous period's `earlier` values and this period's runs so far, at least five), on
    the same side, three or more in a row. The range is the one before the first of them;
    the episode closes at the first value back inside it, or ends as a switch when the value
    jumps to the other side. `current` is [(date, value)]; runs without a value are skipped."""
    before = [v for v in earlier if v is not None]
    runs = [(d, v) for d, v in current if v is not None]
    found, i = [], 0
    while i < len(runs):
        seen = before + [v for _, v in runs[:i]]
        if len(seen) < EPISODE_EARLIER:
            i += 1
            continue
        lo, hi = min(seen), max(seen)

        def side(value):
            return "above" if value > hi + EPS else "below" if value < lo - EPS else None
        first = side(runs[i][1])
        j = i
        while first and j < len(runs) and side(runs[j][1]) == first:
            j += 1
        if j - i >= EPISODE_RUNS:
            after = side(runs[j][1]) if j < len(runs) else first
            found.append({"first": runs[i][0], "last": runs[j - 1][0], "runs": j - i,
                          "values": [v for _, v in runs[i:j]], "range": [lo, hi], "earlier": len(seen),
                          "side": first, "closed": runs[j][0] if after is None else None,
                          "switched": runs[j][0] if after not in (None, first) else None})
            i = j
        else:
            i += 1
    return found


def says_missing(answer, lang):
    """Whether the answer says the assistant found no source of the kind asked for, by the
    phrase list of the market's language (every list when it has none). A phrase in a
    sentence whose subject is a third party (users, customers) does not count."""
    if not answer:
        return False
    langs = [lang] if lang in MISSING_EVIDENCE else list(MISSING_EVIDENCE)
    text = folded(answer)
    for code in langs:
        for pattern in MISSING_EVIDENCE[code]:
            for m in re.finditer(pattern, text):
                sentence = text[text.rfind(".", 0, m.start()) + 1:m.start()]
                if not re.search(THIRD_PERSON[code], sentence):
                    return True
    return False


def reset():
    """Forget the folded answers of the previous period."""
    prose.cache_clear()
    folded.cache_clear()
    _as_terms.cache_clear()
    _sentences.cache_clear()
