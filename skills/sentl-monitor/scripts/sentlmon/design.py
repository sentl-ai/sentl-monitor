"""`design`: validate a designed study.json against Sentl's limits and the design rules, compose
the judge instructions Sentl receives, print the review the operator approves, and record the
lineage of a revised study. Nothing here calls Sentl."""

import copy
import json

from . import demand, facts as dated, labels, schema
from .adopt import AUDIENCES, ORIGIN_KINDS, criteria_hash, namesake_problems, _terms
from .common import (Refused, Study, fold, first_mention, folded, match_key, public_name, theme_dimensions, write_json,
                     write_text)

DIMENSION_NAME, LABEL, QUESTION, ANCHOR, INSTRUCTIONS = 100, 100, 500, 300, 500
SCHEDULES = ("daily", "weekly", "monthly")
FRAMINGS = ("positive", "negative", "neutral")
LEANS = ("positive", "negative", "none")
AXES = ("stance", "fidelity")
OPPOSITE = {"positive": "negative", "negative": "positive"}
DIMENSIONS_PER_PROJECT = (5, 7)
QUESTIONS_PER_DIMENSION = (2, 3)
# Audiences whose questions name a persona of the study's list (mixed may also leave it out).
PERSONA_AUDIENCES = ("personas", "stakeholders", "mixed")
ANSWERS_PER_PERIOD = 3

# Runs of a project in 30 days, the cycle in which Sentl renews an organization's credits.
RUNS_PER_30_DAYS = {"daily": 30, "weekly": 4.3, "monthly": 1}

# Runs of a project that fall in one report period, by schedule and report cadence.
# Runs per period, by a project's schedule and the study's bucket (`period.bucket_size`, a month when unset).
RUNS_PER_PERIOD = {("daily", "week"): 7, ("daily", "month"): 30, ("daily", "quarter"): 91, ("weekly", "week"): 1,
                   ("weekly", "month"): 4, ("weekly", "quarter"): 13, ("monthly", "week"): 0.25,
                   ("monthly", "month"): 1, ("monthly", "quarter"): 3}


def compose_instructions(instructions, facts):
    """The text Sentl receives as additional_instructions: the instructions, then the dated facts, each with the days it
    holds when it has them, and the terms that mark an answer current or outdated. It is never cut; `validate` refuses
    one over Sentl's limit."""
    parts = [(instructions or "").strip()]
    lines = []
    for f in facts or []:
        line = (f.get("fact") or "").strip().rstrip(".")
        start, end = f.get("valid_from"), f.get("valid_to")
        days = (f"valid from {start} to {end}" if start and end else f"valid from {start}" if start
                else f"valid to {end}" if end else "")
        origin = ", ".join(x for x in (f"source {f['source']}" if f.get("source") else "",
                                       f"read {f['date']}" if f.get("date") else "", days) if x)
        line += f" ({origin})." if origin else "."
        for kind in ("current", "outdated"):
            if f.get(kind):
                line += f" {kind.capitalize()}: {'; '.join(f[kind])}."
        lines.append(line)
    if lines:
        parts.append("Facts: " + " ".join(lines))
    return " ".join(p for p in parts if p)


# The sentence a question on the subject adds to anchor 1 of its rubric when the study records namesakes, in the
# language the questions are asked in (English for another).
NAMESAKE_ANCHOR = {"it": ("Vale 1 anche una risposta che descrive {labels} invece di {subject}.", "o"),
                   "en": ("An answer that describes {labels} instead of {subject} also rates 1.", "or")}


def compose_rubric(q, study):
    """The rubric Sentl receives. On a question whose text names the subject, in a study recording namesakes, anchor 1
    ends with the sentence saying that an answer describing a namesake rates 1, so the runs after the save rate those
    answers alike. A rubric already holding the sentence is sent as it is."""
    rubric = dict(q.get("rubric") or {})
    subject = study.get("subject") or {}
    labels = [n["label"] for n in subject.get("namesakes") or [] if isinstance(n, dict) and _text(n.get("label"))]
    if not labels or not _text(rubric.get("1")) or first_mention(folded(q.get("text") or ""), subject.get("aliases") or []) is None:
        return rubric
    sentence, either = NAMESAKE_ANCHOR.get((study.get("market") or {}).get("language"), NAMESAKE_ANCHOR["en"])
    listed = ", ".join(labels[:-1]) + f" {either} " + labels[-1] if len(labels) > 1 else labels[0]
    sentence = sentence.format(labels=listed, subject=subject.get("label") or subject["aliases"][0])
    if sentence not in rubric["1"]:
        base = rubric["1"].rstrip()
        rubric["1"] = base + ("" if base.endswith((".", "!", "?")) else ".") + " " + sentence
    return rubric


def namesake_anchor_problems(study):
    """The anchors over Sentl's limit once the sentence on namesakes is added."""
    out = []
    for p in study.get("projects") or []:
        for _, q in _questions(p):
            rubric = q.get("rubric")
            if not isinstance(rubric, dict) or not all(_text(v) for v in rubric.values()):
                continue
            composed = compose_rubric(q, study)
            out += [f"{q.get('key')}: rubric anchor {a} is {len(text)} characters with the sentence on namesakes, over "
                    f"Sentl's limit of {ANCHOR}" for a, text in sorted(composed.items())
                    if text != rubric.get(a) and len(text) > ANCHOR]
    return out


def runs_per_period(project, study):
    return RUNS_PER_PERIOD.get((project.get("schedule"), study.get("bucket") or "month"))


def _count(n, one, many):
    return f"{n:g} {one if n == 1 else many}"


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _load(root):
    path = Study(root).path("study.json")
    if not path.exists():
        raise Refused(f"study.json not found in {root}: the design writes it")
    study = json.loads(path.read_text(encoding="utf-8"))
    if study.get("kind") != "study":
        if study.get("kind") == "snapshot":
            raise Refused("study.json is a snapshot: the snapshot checks apply to it, not the study's")
        raise Refused(f"study.json has kind {study.get('kind')!r}; a designed study has kind 'study'")
    return study


def _questions(project):
    return [(d, q) for d in project.get("dimensions") or [] for q in d.get("questions") or []]


def persona_ids(study):
    """The ids of the study's personas, or None for a study that lists none and keeps free-text personas."""
    personas = study.get("personas")
    if not isinstance(personas, list):
        return None
    return [p["id"] for p in personas if isinstance(p, dict) and _text(p.get("id"))]


def unrecorded(q):
    """The refusal of a question whose suggestion is not one search-demand.json records."""
    return (f"{q.get('key')}: suggestion «{q['suggestion']}» is not in search-demand.json: a question starts from a "
            "suggestion Google gave")


def _check_question(q, dim, audience, subject_aliases, problems, personas=None):
    """`personas` holds the ids a question's persona must come from, or None when the study lists none."""
    qid = q.get("key") or "a question of dimension " + str(dim.get("key"))
    for field in ("key", "text", "label"):
        if not _text(q.get(field)):
            problems.append(f"{qid}: {field} must be a non-empty text")
    if not isinstance(q.get("branded"), bool):
        problems.append(f"{qid}: branded must be true or false")
    if q.get("framing") not in FRAMINGS:
        problems.append(f"{qid}: framing must be one of {', '.join(FRAMINGS)}")
    persona = q.get("persona")
    if audience in ("personas", "stakeholders") and not _text(persona):
        problems.append(f"{qid}: persona is missing (the audience is {audience})")
    elif audience in PERSONA_AUDIENCES and personas is not None and _text(persona) and persona not in personas:
        problems.append(f"{qid}: persona {persona} is not in personas ({', '.join(personas) or 'none'})")
    if "suggestion" in q and not _text(q["suggestion"]):
        problems.append(f"{qid}: suggestion must be the text of the Google suggestion the question starts from")
    for field, limit in (("label", LABEL), ("text", QUESTION)):
        if _text(q.get(field)) and len(q[field]) > limit:
            problems.append(f"{qid}: {field} is {len(q[field])} characters, over Sentl's limit of {limit}")
    rubric = q.get("rubric")
    if not isinstance(rubric, dict) or set(rubric) != set("12345") or not all(_text(v) for v in rubric.values()):
        problems.append(f"{qid}: rubric needs five anchors, 1 to 5, each a non-empty text")
    else:
        for anchor, text in sorted(rubric.items()):
            if len(text) > ANCHOR:
                problems.append(f"{qid}: rubric anchor {anchor} is {len(text)} characters, over Sentl's limit of {ANCHOR}")
    facts = q.get("facts") or []
    for n, f in enumerate(facts):
        if not isinstance(f, dict) or not _text(f.get("fact")) or not all(_terms(f.get(k, [])) for k in ("current", "outdated")):
            problems.append(f"{qid}: facts[{n}] needs a fact text, and current and outdated as lists of terms")
    problems += [f"{qid}: {message}" for _, _, message in dated.problems(facts if isinstance(facts, list) else [])]
    if not isinstance(q.get("instructions", ""), str):
        problems.append(f"{qid}: instructions must be a text")
    elif all(isinstance(f, dict) for f in facts):
        size = len(compose_instructions(q.get("instructions", ""), facts))
        if not size:
            problems.append(f"{qid}: the judge has no instructions: write them in instructions, since Sentl refuses a "
                            "question whose additional_instructions are empty")
        elif size > INSTRUCTIONS:
            problems.append(f"{qid}: judge instructions are {size} characters with their facts, over Sentl's limit "
                            f"of {INSTRUCTIONS}")
    if q.get("branded") is False and _text(q.get("text")):
        text = fold(q["text"])
        alias = next((a for a in subject_aliases if first_mention(text, [a]) is not None), None)
        if alias:
            problems.append(f"{qid} is marked as naming no brand but contains the alias {alias}")


def brand_aliases(study):
    """The names a question with `branded: false` may not hold: the subject's aliases and those of every foil but a
    category foil (`"category": true`), whose names are the category's own words."""
    foils = [f for f in study.get("foils") or [] if f.get("category") is not True]
    return [*((study.get("subject") or {}).get("aliases") or []), *(a for f in foils for a in f.get("aliases") or [])]


def is_snapshot(study):
    return study.get("kind") == "snapshot"


def family(model):
    """The family of a model: the maker its id names before the slash."""
    return model.partition("/")[0] if "/" in model else model


def _check_project(project, study, model_ids, audience, aliases, problems, warnings):
    key = project.get("key")
    where = f"project {key}"
    for field in ("question", "decision"):
        if not _text(project.get(field)):
            problems.append(f"{where} has no {field}")
    if not _text(project.get("name")):
        problems.append(f"{where}: name must be a non-empty text")
    rounds = project.get("rounds")
    if not isinstance(rounds, int) or isinstance(rounds, bool) or rounds < 1:
        problems.append(f"{where}: rounds must be an integer of 1 or more")
    if is_snapshot(study):
        if "schedule" in project:
            problems.append(f"{where}: a snapshot has no schedule")
    elif project.get("schedule") not in SCHEDULES:
        problems.append(f"{where}: schedule must be {', '.join(SCHEDULES[:-1])} or {SCHEDULES[-1]}")
    models = project.get("models")
    if not isinstance(models, list) or not models:
        problems.append(f"{where}: models must list at least one model id")
    else:
        problems += [f"{where}: model {m} is not in list-ai-models" for m in models if m not in model_ids]
        families = sorted({family(m) for m in models if isinstance(m, str)})
        if len(families) == 1:
            warnings.append(f"{where} asks models of one family ({families[0]}): two families or more are expected")
    dims = project.get("dimensions") or []
    low, high = DIMENSIONS_PER_PROJECT
    if not low <= len(dims) <= high:
        warnings.append(f"{where} has {len(dims)} dimensions ({low} to {high} are expected)")
    names, personas = {}, persona_ids(study)
    for d in dims:
        dkey = d.get("key")
        if not _text(d.get("name")):
            problems.append(f"dimension {dkey}: name must be a non-empty text")
            continue
        if len(d["name"]) > DIMENSION_NAME:
            problems.append(f"dimension name of {dkey} is {len(d['name'])} characters, over Sentl's limit of "
                            f"{DIMENSION_NAME}")
        if match_key(d["name"]) in names:
            problems.append(f"{where} has two dimensions named {d['name']}")
        names[match_key(d["name"])] = dkey
    for d in dims:
        dkey, questions = d.get("key"), d.get("questions") or []
        if d.get("search_lean", "none") not in LEANS:
            problems.append(f"dimension {dkey}: search_lean must be one of {', '.join(LEANS)}")
        if d.get("axis", "stance") not in AXES:
            problems.append(f"dimension {dkey}: axis must be one of {', '.join(AXES)}")
        low, high = QUESTIONS_PER_DIMENSION
        if not questions:
            problems.append(f"dimension {dkey} has no question")
        elif not low <= len(questions) <= high:
            warnings.append(f"dimension {dkey} has {_count(len(questions), 'question', 'questions')} "
                            "(two or three are expected)")
        lean = d.get("search_lean", "none")
        if lean in OPPOSITE and not any(q.get("framing") == OPPOSITE[lean] for q in questions):
            problems.append(f"dimension {dkey} leans {lean} but has no question with {OPPOSITE[lean]} framing")
        seen = set()
        for q in questions:
            _check_question(q, d, audience, aliases, problems, personas)
            if _text(q.get("text")):
                if match_key(q["text"]) in seen:
                    problems.append(f"dimension {dkey} has two questions with the same text: {q['text']}")
                seen.add(match_key(q["text"]))
    branded = {q.get("branded") for _, q in _questions(project)} & {True, False}
    if branded == {True, False}:
        warnings.append(f"{where} mixes questions that name the brand with questions that name none: Sentl's "
                        "score for it would blend two readings")
    # A snapshot's skill starts one run: its answers per question and model are its rounds.
    runs = 1 if is_snapshot(study) else runs_per_period(project, study)
    if runs is not None and isinstance(rounds, int) and rounds * runs < ANSWERS_PER_PERIOD:
        where_from = "its run" if is_snapshot(study) else "a report period"
        warnings.append(f"{where} gives {_count(rounds * runs, 'answer', 'answers')} per question and model in "
                        f"{where_from} ({ANSWERS_PER_PERIOD} or more are expected)")


def problems_of(study, model_ids, recorded):
    """(refusals, warnings) of a designed study. `recorded` is what `demand.recorded` reads from the folder:
    a question's suggestion must be one of a theme's or a persona's."""
    problems, warnings = [], []
    narrative = study.get("narrative") or {}
    for field in ("research_question", "purpose"):
        if not _text(narrative.get(field)):
            problems.append(f"narrative.{field} is missing")
    audience = narrative.get("audience") or {}
    if audience.get("choice") not in AUDIENCES or not _text(audience.get("reason")):
        problems.append(f"narrative.audience needs a choice ({', '.join(AUDIENCES)}) and a reason")
    subject = study.get("subject") or {}
    problems += [f"{field}: {what}" for field, what in namesake_problems(subject)]
    aliases = brand_aliases(study)
    if "personas" in study:
        problems += demand.persona_problems(study["personas"])
    if is_snapshot(study) and "report_every" in study:
        problems.append("a snapshot has no report cadence: report_every is left out")
    problems += labels.margin_problems(study)
    projects = study.get("projects") or []
    if not projects:
        problems.append("the study has no project")
    for project in projects:
        _check_project(project, study, model_ids, audience.get("choice"), aliases, problems, warnings)
    problems += namesake_anchor_problems(study)
    known = set().union(*recorded[0].values(), *recorded[1].values())
    problems += [unrecorded(q) for p in projects for _, q in _questions(p)
                 if _text(q.get("suggestion")) and folded(q["suggestion"]) not in known]

    keys = {"project": [], "dimension": [], "question": [], "theme": []}
    for p in projects:
        keys["project"].append(p.get("key"))
        for d in p.get("dimensions") or []:
            keys["dimension"].append(d.get("key"))
            keys["question"] += [q.get("key") for q in d.get("questions") or []]
            keys["question"] += [r.get("key") for r in d.get("retired") or []]
    keys["theme"] = [t.get("id") for t in study.get("themes") or []]
    for kind, found in keys.items():
        for k in sorted({k for k in found if found.count(k) > 1}, key=str):
            problems.append(f"duplicate key {k} among the {kind}s")

    dimension_keys = {d.get("key") for p in projects for d in p.get("dimensions") or []}
    fed = set()
    for t in study.get("themes") or []:
        for dkey in theme_dimensions(t):
            fed.add(dkey)
            if dkey not in dimension_keys:
                problems.append(f"theme {t.get('id')} feeds dimension {dkey}, which no project has")
        origins = t.get("origins") or []
        if not origins or any(o.get("kind") not in ORIGIN_KINDS or not _text(o.get("detail")) for o in origins):
            problems.append(f"theme {t.get('id')} has no origin of a known kind and a detail "
                            f"(kinds: {', '.join(ORIGIN_KINDS)})")
    problems += [f"no theme feeds dimension {k}" for k in sorted(dimension_keys - fed, key=str)]

    pairs = {}
    for p in projects:
        for d, q in _questions(p):
            if q.get("pair"):
                pairs.setdefault(q["pair"], []).append((d.get("key"), q.get("framing")))
    for pair, members in sorted(pairs.items()):
        framings = [f for _, f in members]
        if len(members) != 2:
            problems.append(f"pair {pair} has {_count(len(members), 'question', 'questions')}; a pair has two")
        elif members[0][0] != members[1][0]:
            problems.append(f"pair {pair} spans two dimensions: {members[0][0]} and {members[1][0]}")
        elif framings[0] == framings[1]:
            problems.append(f"pair {pair}: the two questions share a framing")
        elif set(framings) != {"positive", "negative"}:
            problems.append(f"pair {pair}: the two questions must lean opposite ways, positive and negative")
    return problems, warnings


def _model_ids(models_file):
    return schema.models(models_file)


def verdict(problems, warnings):
    """(text, ok): every refusal, then every warning."""
    lines = [f"validate failed: {len(problems)} problem(s)"] if problems else [
        f"validate passed: {_count(len(warnings), 'warning', 'warnings')}"]
    lines += [f"  - {p}" for p in problems] + [f"  warning: {w}" for w in warnings]
    return "\n".join(lines), not problems


def validate(root, models_file):
    """(text, ok): every refusal, then every warning."""
    study = _load(root)
    return verdict(*problems_of(study, set(_model_ids(models_file)), demand.recorded(root)))


# --- review -------------------------------------------------------------------

def _origin(o):
    return f"{o['kind'].replace('_', ' ')}, {o['detail']}"


def _search_demand(root):
    path = Study(root).path("search-demand.json")
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _inventory(study, data):
    summary = demand.summarize(data) if data else {}
    lines = ["## Theme inventory", ""]
    if not data:
        lines += ["No search demand was collected.", ""]
    for t in study["themes"]:
        fed = theme_dimensions(t)
        lines.append(f"- {t['label']} (dimension{'s' * (len(fed) > 1)} {', '.join(map(str, fed))}): "
                     + "; ".join(_origin(o) for o in t["origins"]))
        s = summary.get(t["id"])
        if s:
            volume = "; ".join(f"{c} {v}" for c, v in s["volume"].items()) if s["volume"] else "no volume"
            top = "; ".join(q if v is None else f"{q} ({v})" for q, v in s["top"])
            lines.append(f"  - search: {_count(s['suggestions'], 'distinct suggestion', 'distinct suggestions')}, "
                         f"{volume} a month; top queries: {top}")
        elif data:
            lines.append("  - search: nothing collected for this theme")
    return lines + [""]


def _personas(study, data):
    """The review's Personas section: each persona with its situation, its decision, the questions it types,
    its search evidence and the study's questions asked as it."""
    if not study.get("personas"):
        return []
    found = (data or {}).get("personas") or {}
    lines = ["## Personas", ""]
    for persona in study["personas"]:
        block = found.get(persona["id"])
        count = len(demand.distinct(block)) if block else 0
        evidence = _count(count, "distinct suggestion", "distinct suggestions") if count else demand.WITHOUT_EVIDENCE
        lines.append(f"- {persona['label']} ({persona['id']}, group {persona['group']}): {persona['situation']}. "
                     f"Decides {persona['decision']}. Types: {'; '.join(persona['asks'])}. Search: {evidence}.")
        asked = [f"  - {q['key']}: {q['text']}" for p in study["projects"] for _, q in _questions(p)
                 if q.get("persona") == persona["id"]]
        lines += asked or ["  - no question of the study is asked as this persona"]
    return lines + [""]


def _per_call(model, tariffs):
    credits = (tariffs.get(model) or {}).get("credits")
    if credits is None:
        raise Refused(f"list-ai-models gives no credits for {model}: save the response again")
    return credits


def _model_costs(project, tariffs):
    """Each model of a project with its tariff per call and the credits it takes in one run."""
    calls = len(_questions(project)) * project["rounds"]
    return "; ".join(f"{public_name(m, tariffs)}, {_count(_per_call(m, tariffs), 'credit', 'credits')} per call, "
                     f"{calls * _per_call(m, tariffs):g} per run" for m in project["models"])


def _run_credits(project, tariffs, rounds=None):
    """(credits of one run, credits per call across the models, questions) of a project, at its rounds or `rounds`."""
    per_call = sum(_per_call(m, tariffs) for m in project["models"])
    count = len(_questions(project))
    return count * (project["rounds"] if rounds is None else rounds) * per_call, per_call, count


def _credits(study, models_file, monthly=None, available=None):
    """The review's credit estimate. A study's: each project's credits per run, per report period and per 30 days,
    the 30 days set against the plan's `monthly` credits and the credits `available`. A snapshot's: the credits of
    each snapshot's one run at its rounds and at 1 round, and in total, against the credits `available`."""
    tariffs = schema.models(models_file)
    for p in study["projects"]:
        missing = [m for m in p["models"] if (tariffs.get(m) or {}).get("credits") is None]
        if missing:
            raise Refused(f"list-ai-models gives no credits for {', '.join(missing)}: save the response again")
    lines = ["## Credit estimate", ""]
    lines += _snapshot_credits(study, tariffs, available) if is_snapshot(study) else \
        _study_credits(study, tariffs, monthly, available)
    if (monthly is None and not is_snapshot(study)) or available is None:
        lines.append("- the organization's credits are not set against it: pass --monthly-credits and "
                     "--credits-available, read from get-organization-tool")
    lines += ["", "Judging costs no credits; estimate-run-tool gives the total before a run starts.", ""]
    return lines


def _formula(project, count, per_call):
    return (f"{_count(count, 'question', 'questions')} x {_count(project['rounds'], 'round', 'rounds')} x "
            f"{per_call:g} credits across {len(project['models'])} models")


def _study_credits(study, tariffs, monthly, available):
    lines, total, total_period, total_month, period_known = [], 0, 0, 0, True
    for p in study["projects"]:
        run, per_call, count = _run_credits(p, tariffs)
        runs = runs_per_period(p, study)
        line = f"- project {p['key']}: {run:g} credits per run ({_formula(p, count, per_call)})"
        if runs is not None:
            line += f"; {run * runs:g} credits per report period ({_count(runs, 'run', 'runs')})"
            total_period += run * runs
        else:
            period_known = False
        month = RUNS_PER_30_DAYS.get(p.get("schedule"))
        if month is not None:
            line += f"; {round(run * month):g} credits per 30 days ({_count(month, 'run', 'runs')})"
            total_month += round(run * month)
        total += run
        lines.append(line)
    lines.append(f"- all projects: {total:g} credits per run"
                 + (f"; {total_period:g} credits per report period" if period_known else "")
                 + f"; {total_month:g} credits per 30 days")
    if monthly is not None:
        share = f"{round(100 * total_month / monthly):g}% of" if total_month <= monthly else "over"
        lines.append(f"- per 30 days: {total_month:g} credits, {share} the {monthly:g} the plan gives")
    if available is not None:
        runs = int(available // total) if total else 0
        if not runs:
            lines.append(f"- available now: {available:g} credits, not enough for one run of every project "
                         f"({total:g} credits)")
        else:
            cover = (f"enough for 30 days ({total_month:g} credits)" if available >= total_month else
                     f"enough for {_count(runs, 'run', 'runs')} of every project ({total:g} credits), not for 30 "
                     f"days ({total_month:g} credits)")
            lines.append(f"- available now: {available:g} credits, {cover}")
    return lines


def _snapshot_credits(study, tariffs, available):
    lines, total, total_one = [], 0, 0
    for p in study["projects"]:
        run, per_call, count = _run_credits(p, tariffs)
        one, _, _ = _run_credits(p, tariffs, rounds=1)
        line = f"- snapshot {p['key']}: {run:g} credits per run ({_formula(p, count, per_call)})"
        if p["rounds"] != 1:
            line += f"; {one:g} credits per run at 1 round"
        lines.append(line)
        total, total_one = total + run, total_one + one
    lines.append(f"- all snapshots: {total:g} credits at the rounds proposed"
                 + (f"; {total_one:g} credits at 1 round" if total_one != total else ""))
    if available is not None:
        if available >= total:
            cover = f"enough for every snapshot at the rounds proposed ({total:g} credits)"
        elif available >= total_one:
            cover = (f"enough for every snapshot at 1 round ({total_one:g} credits), not at the rounds proposed "
                     f"({total:g} credits)")
        else:
            cover = f"not enough for every snapshot even at 1 round ({total_one:g} credits)"
        lines.append(f"- available now: {available:g} credits, {cover}")
    return lines


def question_lines(study):
    """The review's Questions section: every question with its persona, framing, rubric and the
    judge instructions as Sentl receives them."""
    out = ["## Questions", ""]
    for p in study["projects"]:
        for d in p["dimensions"]:
            out += [f"### {p['name']}: {d['name']}", ""]
            for q in d["questions"]:
                out += [f"**{q['key']}** {q['text']}", "",
                        f"- persona: {q.get('persona') or 'none'}; framing: {q['framing']}; names the brand: "
                        f"{'yes' if q['branded'] else 'no'}" + (f"; pair: {q['pair']}" if q.get("pair") else "")]
                if q.get("suggestion"):
                    out.append(f"- Google suggestion: {q['suggestion']}")
                out.append("- rubric:")
                composed = compose_rubric(q, study)
                out += [f"  {a}. {composed[a]}" for a in "12345"]
                text = compose_instructions(q.get("instructions"), q.get("facts"))
                out += [f"- judge instructions as Sentl receives them: {text or 'none'}", ""]
    return out


def review_text(study, root, models_file, monthly=None, available=None):
    names = schema.models(models_file)
    audience = study["narrative"]["audience"]
    narrative = study["narrative"]
    out = [f"# {'Snapshot' if is_snapshot(study) else 'Study'} review: {study['subject']['label']}", "",
           "## Narrative", "", f"- Research question: {narrative['research_question']}",
           f"- Purpose: {narrative['purpose']}", f"- Audience: {audience['choice']}. {audience['reason']}"]
    if narrative.get("reader"):
        out.append(f"- Reader: {narrative['reader']}")
    if narrative.get("criteria"):
        out.append(f"- Rubrics written by: {narrative['criteria'].get('by')} ({narrative['criteria'].get('date')})")
    if narrative.get("score_axis"):
        out.append(f"- Score axis: {narrative['score_axis']}")
    out += [f"- Design choice: {c['choice']}. {c['reason']}" for c in narrative.get("design_rationale") or []]
    out.append("")
    data = _search_demand(root)
    out += _inventory(study, data) + _personas(study, data)
    out += ["## Projects and dimensions", ""]
    for p in study["projects"]:
        out += [f"### {p['name']} ({p['key']})", "", f"- Question: {p['question']}", f"- Decision: {p['decision']}",
                f"- Models: {_model_costs(p, names)}",
                (f"- Rounds: {p['rounds']}; no schedule: the snapshot is created paused" if is_snapshot(study)
                 else f"- Rounds: {p['rounds']}; schedule: {p['schedule']}"), "- Dimensions:"]
        for d in p["dimensions"]:
            out.append(f"  - {d['name']}: {_count(len(d['questions']), 'question', 'questions')} "
                       f"(search leans {d.get('search_lean', 'none')}; axis {d.get('axis', 'stance')})")
        out.append("")
    out += question_lines(study)
    out += _credits(study, models_file, monthly, available)
    return "\n".join(out).rstrip() + "\n"


def review(root, models_file, monthly=None, available=None):
    study = _load(root)
    problems, _ = problems_of(study, set(_model_ids(models_file)), demand.recorded(root))
    if problems:
        raise Refused("study.json fails validate, so there is nothing to review yet:\n  - " + "\n  - ".join(problems))
    text = review_text(study, root, models_file, monthly, available)
    write_text(Study(root).path("study-review.md"), text)
    return text.rstrip()


# --- revision -----------------------------------------------------------------

# What `fact` records of a fact's check against its page: no change of the criteria the answers are judged under.
CHECKS = ("verified_at", "conflicts")


def _criteria(q, study):
    facts = [{k: v for k, v in f.items() if k not in CHECKS} if isinstance(f, dict) else f for f in q.get("facts") or []]
    return (criteria_hash(compose_rubric(q, study), q.get("instructions")), json.dumps(facts, sort_keys=True))


def _index(study):
    return {q["key"]: q for p in study["projects"] for d in p["dimensions"] for q in d["questions"]}


def revise(old, new, new_intent=()):
    """(study, changes, notes): `new` with the lineage of each question set from `old`. A reworded
    question keeps its key; one in `new_intent` gets the next free key and its old key is retired
    in the dimension; a question missing from `new` is retired."""
    study = copy.deepcopy(new)
    before = _index(old)
    versions = [e.get("version", 1) for q in before.values() for e in q.get("lineage") or []]
    number = max(versions, default=1) + 1
    taken = {q["key"] for q in _index(study).values()} | set(before) | {
        r["key"] for p in old["projects"] for d in p["dimensions"] for r in d.get("retired") or []}
    changes, notes, replaced = [], [], set()

    def free(dkey):
        n = 1
        while f"{dkey}-{n}" in taken:
            n += 1
        taken.add(f"{dkey}-{n}")
        return f"{dkey}-{n}"

    for p in study["projects"]:
        for d in p["dimensions"]:
            retired = list(d.get("retired") or [])
            for n, q in enumerate(d["questions"]):
                was = before.get(q["key"])
                if was is None:
                    q["lineage"] = [{"version": number, "change": "created"}]
                    changes.append(f"{q['key']} created: «{q['text']}»")
                    continue
                lineage = list(was.get("lineage") or [])
                if match_key(q["text"]) != match_key(was["text"]) and q["key"] in new_intent:
                    key = free(d["key"])
                    retired.append({"key": was["key"], "text": was["text"], "version": number})
                    replaced.add(was["key"])
                    d["questions"][n] = {**q, "key": key,
                                         "lineage": [{"version": number, "change": "new_intent", "replaces": was["key"]}]}
                    changes.append(f"{key} replaces {was['key']} as a new question: «{q['text']}»")
                    continue
                if match_key(q["text"]) != match_key(was["text"]):
                    lineage.append({"version": number, "change": "reworded"})
                    changes.append(f"{q['key']} reworded: «{was['text']}» → «{q['text']}»")
                if _criteria(q, new) != _criteria(was, old):
                    lineage.append({"version": number, "change": "criteria"})
                    changes.append(f"{q['key']}: rubric, judge instructions or facts changed")
                q["lineage"] = lineage
            kept = {q["key"] for q in d["questions"]} | {r["key"] for r in retired}
            previous = {q["key"]: q for pp in old["projects"] if pp["key"] == p["key"]
                        for dd in pp["dimensions"] if dd["key"] == d["key"] for q in dd["questions"]}
            for key, was in previous.items():
                if key not in kept:
                    retired.append({"key": key, "text": was["text"], "version": number})
                    changes.append(f"{key} retired: «{was['text']}»")
            if retired:
                d["retired"] = retired
    notes = [f"--new-intent {k} ignored: {k} was not reworded." for k in sorted(set(new_intent) - replaced)]
    return study, changes, notes


def revise_files(root, previous_file, new_intent=(), dry_run=False):
    path = Study(root).path("study.json")
    new = _load(root)
    old = json.loads(open(previous_file, encoding="utf-8").read())
    study, changes, notes = revise(old, new, set(new_intent))
    if not changes:
        return "\n".join(["Study unchanged since the previous design."] + notes)
    versions = [e["version"] for q in _index(study).values() for e in q["lineage"]]
    lines = [f"Design version {max(versions)}. Changes (the operator confirms each classification):"]
    lines += [f"  {c}" for c in changes] + notes
    if dry_run:
        return "\n".join(lines + ["Dry run: nothing written."])
    write_json(path, study)
    return "\n".join(lines + ["The lineage is recorded in study.json."])
