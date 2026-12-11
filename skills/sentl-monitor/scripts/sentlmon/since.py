"""What changed since the period before, besides the figures (ARCHITECTURE.md §Comparability): the changes of the
study's design between the two periods, and the domains the answers cite in one period and not in the other. The
figures of the two buckets, with their labels, are the period's `record` (labels.py)."""

from collections import Counter

from .common import is_owned
from .insights import TOP_SOURCES

NEW_QUESTION = ("new_intent", "created")


def models_of(block):
    """The models a period's project block expected answers from."""
    return {m for m, c in block["by_model"].items() if c["expected"]}


def _asked(dim):
    return [q for q, c in dim["questions"].items() if c["total"]["expected"]]


def _domains(dim, questions, models):
    """The domains the answers of `models` to `questions` cite, with how many answers cite each."""
    found = Counter()
    for q in questions:
        cells = dim["questions"].get(q, {}).get("by_model", {})
        for m in models:
            if cells.get(m):
                found.update(cells[m]["domains"])
    return found


def _version_max(period, key):
    return max((v for v in period["versions"].get(key, []) if v is not None), default=0)


class History:
    """The recorded versions of one project, read for what changed between two periods."""

    def __init__(self, versions):
        self.by_number = {v["version"]: v for v in versions}

    def changes(self, after, upto):
        return [(n, c) for n in sorted(self.by_number) if after < n <= upto for c in self.by_number[n]["changes"]]

    def blocked(self, after, upto):
        """Questions that start a new baseline between two versions, with the change that does it."""
        return {c["question"]: c["change"] for _, c in self.changes(after, upto)
                if c["change"] in ("criteria",) + NEW_QUESTION}

    def _question(self, number, key):
        v = self.by_number.get(number) or {}
        return next(((d["key"], q) for d in v.get("dimensions", []) for q in d["questions"] if q["key"] == key),
                    (None, {}))

    def measured(self, number):
        """The dimensions measured under a version; the first version for runs older than every one."""
        layout = self.by_number.get(number) or self.by_number.get(min(self.by_number, default=0), {})
        return {d["key"] for d in layout.get("dimensions", []) if not d["archived"]}

    def text(self, number, key):
        return self._question(number, key)[1].get("text")

    def dimension(self, number, key):
        return self._question(number, key)[0]


def _since(period, key, history):
    """The date of the period's first run of version `number` or later."""
    starts = sorted(zip(period.get("starts", {}).get(key, []), period["versions"].get(key, [])))

    def since(number):
        found = next((s for s, v in starts if v is not None and v >= number), None)
        return (found or history.by_number[number]["recorded_at"])[:10]
    return since


def changes(study, current, prev, versions, owned):
    """{design_changes, cited} of `current` against the period before, `prev` (None for a first period): the dimensions
    added and archived, the questions reworded, given a new intent, rejudged under new criteria, created and retired,
    and the models added and removed; and, per dimension, the domains at least two answers cite in one period and none
    in the other, on the questions both asked and the models both expected."""
    out = {"design_changes": [], "cited": {"new": [], "lost": []}}
    if prev is None:
        return out
    for proj in study["projects"]:
        key = proj["key"]
        block, pblock = current["projects"].get(key), prev["projects"].get(key)
        if block is None or pblock is None:
            continue
        names = {d["key"]: d["name"] for v in versions.get(key, []) for d in v["dimensions"]}
        names.update({d["key"]: d["name"] for d in proj["dimensions"]})
        # A dimension only a project it carries on asked (`continued`) is named by that project.
        for c in (c for p in (current, prev) for c in p.get("continued") or () if c["by"] == key):
            for d in (d for v in versions.get(c["project"], []) for d in v["dimensions"]):
                names.setdefault(d["key"], d["name"])
        history = History(versions.get(key, []))
        upto = _version_max(current, key)
        since = _since(current, key, history)
        now_models, prev_models = models_of(block), models_of(pblock)
        basis = now_models & prev_models
        blocked = history.blocked(_version_max(prev, key), upto)
        design, dims_design = [], []
        gone = {q for qs in prev.get("dropped", {}).get(key, {}).values() for q in qs}
        for dkey, dim in block["dimensions"].items():
            pdim = pblock["dimensions"].get(dkey)
            if pdim is None or not _asked(pdim):
                # Asked then with its questions dropped from those runs (criteria changed) is neither new nor compared.
                if not gone & set(dim["questions"]):
                    dims_design.append({"project": key, "change": "dimension_added", "dimension": dkey,
                                        "name": names.get(dkey, dkey)})
                continue
            shared = [q for q in _asked(dim) if q in set(_asked(pdim)) and blocked.get(q) not in NEW_QUESTION]
            here, there = _domains(dim, shared, basis), _domains(pdim, shared, basis)
            for kind, (a, b) in (("new", (here, there)), ("lost", (there, here))):
                out["cited"][kind] += [{"project": key, "dimension": dkey, "domain": d, "answers": n,
                                        "owned": is_owned(d, owned)}
                                       for d, n in sorted(a.items(), key=lambda kv: (-kv[1], kv[0]))
                                       if n >= 2 and not b.get(d)]
        measured = history.measured(upto)
        archived = {dkey for dkey, pdim in pblock["dimensions"].items()
                    if dkey not in block["dimensions"] and dkey not in measured and _asked(pdim)}
        dims_design += [{"project": key, "change": "dimension_archived", "dimension": dkey,
                         "name": names.get(dkey, dkey)} for dkey in sorted(archived)]
        new_dims = {d["dimension"] for d in dims_design if d["change"] == "dimension_added"}
        found = history.changes(_version_max(prev, key), upto)
        replaced = {c.get("replaces") for _, c in found}
        for number, c in found:
            kind, q = c["change"], c.get("question")
            if kind not in ("reworded", "new_intent", "criteria", "created", "retired"):
                continue
            dkey = history.dimension(number - 1 if kind == "retired" else number, q)
            if (kind == "created" and dkey in new_dims) or \
                    (kind == "retired" and (q in replaced or dkey not in block["dimensions"])):
                continue
            item = {"project": key, "change": kind, "question": q}
            if kind == "new_intent":
                item["replaces"] = c["replaces"]
            if kind != "retired":
                item["text"] = history.text(number, q)
            if kind in ("reworded", "new_intent", "retired"):
                item["previous_text"] = history.text(number - 1, c.get("replaces", q))
            if kind != "retired":
                item["since"] = since(number)
            design.append(item)
        added, removed = now_models - prev_models, prev_models - now_models
        if added or removed:
            design.append({"project": key, "change": "models", "added": sorted(added), "removed": sorted(removed),
                           "basis": sorted(basis)})
        out["design_changes"] += dims_design + design
    for kind in ("new", "lost"):
        out["cited"][kind] = sorted(out["cited"][kind], key=lambda d: (-d["answers"], d["domain"], d["project"],
                                                                       d["dimension"]))[:TOP_SOURCES]
    return out
