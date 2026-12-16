# Architecture

sentl-monitor is a set of route playbooks that an assistant follows, plus one
standard-library script, `scripts/monitor.py`, for everything that must be deterministic:
search demand, validation, the arguments sent to Sentl, run ingestion, comparison, the
figures of the deck and its check. The assistant calls the Sentl MCP tools
and saves their responses into the study folder; the script reads those files and never
calls Sentl.

## Stages and the files they write

| Stage | Reads | Writes | Stops for |
|---|---|---|---|
| `brief <subject>` | the client's documents, Google autocomplete, a keyword-data source if present | `brief.md`, `seeds.json`, `volumes.json` (optional), `search-demand.json` | the operator's review of the themes and their origins |
| `design` | `brief.md`, `search-demand.json`, a saved `list-ai-models` response | `study.json`, `study-review.md` | the operator's review of the questions, rubrics and credit estimate |
| `setup` | `study.json`, `sentl.json` | Sentl projects; `sentl.json`, `history/versions/` | the operator's go before a run starts or a schedule is activated |
| `adopt <project>` | saved `get-project-tool` and `get-run-results-tool` responses (the latest completed run) | `study.json`, `sentl.json`, `history/versions/` | the operator's answers on purpose, audience, theme origins, market, the deck's language and the period, who wrote the criteria, and optionally the foils' domains and the current and outdated terms of facts that carry a figure or a name |
| `report` | `study.json`, `sentl.json`, saved `list-runs-tool`, `get-run-results-tool` and `get-project-tool` responses | `history/versions/` (a detected edit; an adopted project's `study.json` and `sentl.json` follow it), `history/runs/`, `history/unavailable.json`, `history/ended.json`, `history/periods/`, `history/material/`, then, through `report/DECK.md`, `history/deck/`, `reports/<date>.deck.json`, `reports/<date>.deck.pdf`, `reports/share/` and `history/reports.json`; with `--quick`, through `report/QUICK.md`, `reports/<date>.quick.json` and `.quick.pdf` in place of the deck's | nothing when run unattended |
| `snapshot <subject>` | what `brief` and `design` read, saved `list-ai-models`, `get-organization-tool`, `estimate-run-tool`, `list-runs-tool` and `get-run-results-tool` responses | `brief.md`, `study.json` (`kind: snapshot`), `study-review.md`, one snapshot in Sentl per project; `sentl.json`, `history/versions/`, `history/runs/`, `history/periods/`, `history/material/`, then the deck as in `report` | the operator's review of the themes, then of the questions, rubrics and credits, then the go after each snapshot's estimate |
| `compare` | two snapshot folders of one snapshot each, with their periods | `reports/<date>.compare.md` and `history/compare/<date>.json` in the later folder |

## The study folder

One folder per monitored subject, kept for the whole engagement. A change to the questions
is a new version inside the same folder, so the history stays in one place.

```
<study>/
  brief.md                       themes, origins, search demand, who asks, personas: the first gate
  seeds.json                     seed queries per theme and per persona, the personas, the sources to watch
  volumes.json                   volumes and related searches from a keyword-data source (optional)
  search-demand.json             merged search demand, every figure dated with its source
  study.json                     the design; source of truth for what the study should ask
  study-review.md                printed by `monitor.py review`: the second gate
  sentl.json                     Sentl organization, project, dimension and question ids
  inbox/                         MCP responses saved for the script, one file per call
  history/
    versions/<project>-<NNN>.json   the configuration in force in Sentl, numbered
    runs/<project>/<run_id>.json.gz one normalized snapshot per ingested run
    unavailable.json                completed runs whose results Sentl could not return, retried at each invocation
    ended.json                      runs that ended failed or stalled with no results, named by the period they fall in
    periods/<YYYY-MM-DD>.json       metrics of one period, its record and its changes since the period before
    material/<YYYY-MM-DD>.md        the figures and every answer of the period, which the deck's writer reads
    deck/<YYYY-MM-DD>.figures.md    the figures of the deck and of the material, with the answers taken out
    deck/<YYYY-MM-DD>.notes.md      what the writer has found so far, for a session that starts again
    reports.json                    index of periods: dates, runs, status, the deck that recorded it
    last-report.json                outcome of the latest `report` invocation
  reports/<YYYY-MM-DD>.deck.json the deck's text; .deck.html and .deck.pdf, the deck drawn from it (§The deck)
  reports/<YYYY-MM-DD>.quick.json the quick deck's text; .quick.html and .quick.pdf, drawn from it (§The quick deck)
  reports/share/                 the copy of each deck to send
```

A snapshot folder has the same layout, `volumes.json` only when a keyword-data tool was used, and
holds the runs of its snapshots and one deck. A snapshot of the earlier shape has no `brief.md`;
its `seeds.json` holds one seed per dimension and its `search-demand.json` their Google
suggestions. On a host with no network, `seeds.json` is written before `demand autocomplete`
runs, and `autocomplete` writes `search-demand.json` with no suggestion in any dimension's block
before it exits 1. A snapshot made before personas and suggestions has neither file.

On a host that deletes its files when the conversation ends, the folder travels between
conversations as a pack (§Hosts without a lasting folder).

The skill's repository ignores study and snapshot folders. They hold client data.

## Where state lives

| Sentl holds | The study folder holds |
|---|---|
| organization, role, credits | the theme inventory with origins, and the search demand |
| project settings: name, researcher models, rounds, schedule, active | purpose, research question, who asks and why, the reasons for each design choice |
| dimensions: name, order, archived | subject aliases, foils, components, owned domains, market and language |
| questions: label, text, rubric, judge instructions | per question: stable key, framing, pair, persona, dated facts, lineage |
| runs: status, trigger, times, score | the ids binding each local key to Sentl (`sentl.json`) |
| responses: model, answer, sources, score, sentiment | the configuration in force at each run (`history/versions/`) |
| | a normalized copy of every run ingested, the period metrics, the decks |

Two rules keep them consistent:

- `study.json` is the source of truth for what the study should ask; Sentl is the source of
  truth for what was asked and answered. When `report` or `setup` finds that a project in
  Sentl differs from the latest recorded version (an edit made in the Sentl web panel), it
  records a `detected` version and tells the operator. It never overwrites either side
  without the operator's choice. An adopted project's questions are Sentl's, as the operator
  chose by adopting it, so its entry in `study.json` follows the detected version; a
  designed study keeps its `study.json` until the operator chooses.
- A run is ingested once and kept. Every route that writes to Sentl first ingests every
  completed run not yet in `history/runs/`, so that each run is matched against the version
  recorded for its time: the results of a run show the wording asked when it ran
  (Assumptions, A1), and after an edit that wording survives only in the recorded versions.
  A run whose results Sentl returns as a server error is recorded in
  `history/unavailable.json`, listed to the operator and requested again at every
  invocation; it blocks neither a period nor a write. A run that ended `failed` or `stalled` holds
  no results; `ingest` records it once in `history/ended.json`, and the period its start falls in
  names it.

**Why the script never calls Sentl.** The assistant already holds the MCP connection with
whatever authentication the operator chose (OAuth or token). A script that called the
endpoint itself would need its own token, stored on disk. Keeping every call in the
assistant also keeps every write behind the assistant's approval prompt.

## File schemas

All JSON files carry `"schema": "sentl-monitor/<name>@<n>"`. Dates are ISO 8601.

### `search-demand.json`

```json
{
  "schema": "sentl-monitor/search-demand@1",
  "market": {"country": "IT", "language": "it"},
  "themes": {
    "health": {
      "seeds": ["latte d'avena fa male", "latte d'avena salute"],
      "autocomplete": [{"prefix": "latte d'avena fa", "suggestions": ["latte d'avena fa male", "..."],
                        "source": "google autocomplete hl=it gl=it", "collected": "2026-10-16"}],
      "volumes": [{"keyword": "latte d'avena fa male", "monthly_volume": 1900, "class": "component",
                   "provider": "<server or file>", "tool": "<tool name>", "collected": "2026-10-16",
                   "related": [{"keyword": "latte d'avena fa ingrassare", "monthly_volume": 320,
                                "class": "component"}],
                   "related_dropped": 14}]
    }
  },
  "personas": {
    "genitore": {"seeds": ["latte d'avena bambini"],
                 "autocomplete": [{"prefix": "latte d'avena bambini", "suggestions": ["latte d'avena bambini 1 anno"],
                                   "source": "google autocomplete hl=it gl=it", "collected": "2026-10-16"}]}
  },
  "volume_source": {"providers": ["<server or file>"], "from": "2026-10-16", "to": "2026-10-16"}
}
```

`personas` is present only when `seeds.json` lists personas: one block per persona id, with its
seeds and their suggestions in the shape of a theme's. A persona whose seeds gave no suggestion
keeps its block with empty lists of suggestions; `brief.md` marks it as without search evidence.

`class` is `subject` (the keyword contains an alias of the subject), `foil`, `component` (it
contains a component term and no subject alias) or `generic`; a keyword that fits several is
given the first in that order, with `foil` before `component`. `volume_source` is the providers
and the first and last collection dates, or `null` when no keyword-data source was used.

`seeds.json` holds what the commands need to class and filter keywords:

```json
{
  "schema": "sentl-monitor/seeds@1",
  "market": {"country": "IT", "language": "it"},
  "subject": {"aliases": ["Avenello"]},
  "foils": [{"aliases": ["Avoria"]}],
  "components": [{"terms": ["latte d'avena", "bevanda all'avena"]}],
  "themes": {"health": ["latte d'avena fa male", "avenello zuccheri"]},
  "personas": [
    {"id": "genitore", "label": "Un genitore che sceglie per i figli", "group": "chooses",
     "situation": "cerca una bevanda vegetale per un figlio intollerante al lattosio",
     "decision": "quale bevanda all'avena comprare",
     "asks": ["il latte d'avena va bene per i bambini?"],
     "seeds": ["latte d'avena bambini"]}
  ],
  "sources_to_watch": [{"label": "Un'associazione dei consumatori", "domains": ["consumatori.example"]}]
}
```

`personas` and `sources_to_watch` are optional. Every persona needs a unique `id` and a non-empty
`label`, `group`, `situation` and `decision`, one or more `asks` (the questions as the persona
types them) and `seeds` (the searches the persona types; an empty list when there is none).
`group` is `chooses`, `customer`, `buys_for_others`, `works_there`, or a group the operator
names. `sources_to_watch` lists the bodies the assistants cite and nobody asks as (regulators,
consumer associations, the press), each with a `label` and optional `domains`; their names are
never sent to Google. `demand` refuses a seeds file whose personas lack a field, repeat an id, or
share a label with a source to watch (exit 2).

`volumes.json` is what the assistant saves from a keyword-data server: `provider`, `tool` and
`collected` (a date) for the whole file, and `keywords`, each with its `theme`, `keyword`,
`monthly_volume` (a whole number) and optional `related` searches with the same two fields.

### `study.json`

```json
{
  "schema": "sentl-monitor/study@1",
  "kind": "study",
  "subject": {"id": "avenello", "label": "Avenello", "kind": "brand",
              "aliases": ["Avenello", "Avenello Oat"], "owned_domains": ["avenello.example"],
              "places": ["Valdoria"],
              "namesakes": [{"label": "Avenello Arredi", "places": ["Borgoverde"], "products": ["divani"],
                             "domains": ["avenelloarredi.example"],
                             "listings": ["lavoro.example/azienda/avenello-arredi"]}]},
  "foils": [{"id": "cow-milk", "label": "latte vaccino", "aliases": ["latte vaccino", "latte di mucca"]},
            {"id": "avoria", "label": "Avoria", "aliases": ["Avoria"], "domains": ["avoria.example"]}],
  "components": [{"id": "oat-drink", "label": "bevanda all'avena",
                  "terms": ["latte d'avena", "latte di avena", "bevanda all'avena"]}],
  "market": {"country": "IT", "language": "it"},
  "report_language": "it",
  "report_every": "monthly",
  "organization": "<Sentl organization slug>",
  "narrative": {
    "criteria": {"by": "il team marketing di Avenello", "date": "2026-09-15"},
    "research_question": "Cosa viene detto a chi chiede a un assistente AI delle bevande all'avena e di Avenello?",
    "purpose": "Sapere cosa dicono gli assistenti AI a chi sceglie una bevanda vegetale, per decidere quali pagine scrivere e quali affermazioni correggere.",
    "audience": {"choice": "personas",
                 "reason": "Un genitore, un celiaco e chi fa sport fanno domande diverse sullo stesso prodotto."},
    "design_rationale": [{"choice": "Due progetti: con il marchio e senza marchio",
                          "reason": "Il primo si legge dal punteggio medio, il secondo da quante risposte nominano Avenello."}],
    "score_axis": "stance"
  },
  "personas": [
    {"id": "genitore", "label": "Un genitore che sceglie per i figli", "group": "chooses",
     "situation": "cerca una bevanda vegetale per un figlio intollerante al lattosio",
     "decision": "quale bevanda all'avena comprare", "asks": ["il latte d'avena va bene per i bambini?"]}
  ],
  "themes": [
    {"id": "health", "label": "Bevande all'avena e salute",
     "origins": [{"kind": "client_issue", "detail": "Domande al servizio clienti, 2026"},
                 {"kind": "search", "detail": "Google autocomplete, Italia, ottobre 2026"}],
     "dimension": "health"}
  ],
  "projects": [
    {"key": "brand", "name": "Avenello · Con il marchio",
     "question": "Cosa sente dire di Avenello chi la nomina?",
     "decision": "Quali affermazioni correggere nelle pagine di prodotto",
     "models": ["<id from list-ai-models>"], "rounds": 1, "schedule": "weekly",
     "dimensions": [
       {"key": "health", "name": "Salute", "search_lean": "negative", "axis": "stance",
        "questions": [
          {"key": "health-1", "label": "Avenello fa male", "branded": true,
           "text": "Il latte d'avena Avenello fa male?",
           "framing": "negative", "pair": "health-a",
           "persona": "genitore",
           "rubric": {"1": "...", "2": "...", "3": "...", "4": "...", "5": "..."},
           "instructions": "...",
           "facts": [{"fact": "...", "source": "https://avenello.example/...", "date": "2026-10-01",
                      "valid_from": "2026-10-01", "verified_at": "2026-12-11",
                      "current": ["2,10 €"], "outdated": ["1,90 €"]}],
           "lineage": [{"version": 1, "change": "created"}]}
        ]}
     ]}
  ]
}
```

- `kind` at the top is `study` or `snapshot`. A snapshot has the fields and checks of a study,
  designed by the same rule (DESIGN.md steps 2 to 9), with no `schedule` on its projects and no
  `report_every`. A snapshot whose `themes` is empty is one designed before snapshots followed
  `design`: one project, one question per dimension, `rounds` 1, and each dimension carrying
  `catalogue`, the id of the catalogue entry it was taken from, and `measures`, one sentence on
  what it measures for the subject. It needs no `audience`, and its `design_rationale` holds one
  entry per dimension, whose `choice` is the dimension's name. `validate` checks it under those
  rules, and `report`, `deck` and `compare` still read it.
- `personas` is copied from the brief's `seeds.json` (`seeds` may stay behind). With an audience
  of `personas`, `stakeholders` or `mixed`, a question's `persona` is an id of that list; with
  `mixed` it may be left out. A study written before the list existed has no `personas` and a
  `persona` in plain words on each question, and validates as before.
- A snapshot's `narrative.reader` names who will read the deck and the decision it feeds;
  `review` prints it. A snapshot's `persona` is one line in plain words: who types the question and
  in what situation. `suggestion` is the Google suggestion a question starts from, as Google gave
  it; a snapshot designed with no network has none.
- `report_every` is `weekly` or `monthly`: how often a report is written. `bucket` is `week`
  (ISO, from Monday), `month` or `quarter`: the calendar period a report covers, a month when it is
  left out (§Periods). With each project's `schedule` the bucket sets how many runs a period pools.
  A snapshot has neither.
- `kind` of a theme origin is `client_material`, `client_issue`, `client_analysis`, `search`
  or `probe` (a pilot run of questions).
- `search_lean` is `positive`, `negative` or `none`, set from the theme's searches. A theme's
  `dimension` is the key of the dimension it feeds, or a list of keys. A dimension may carry
  `retired`: `[{"key", "text", "version"}]`, the questions withdrawn from it.
- `framing` is `positive`, `negative` or `neutral`; two questions with the same `pair` ask the
  same thing with opposite leans.
- `axis` is `stance` (1 against the subject, 5 for it with grounds) or `fidelity` (1 wrong as
  fact, 5 accurate with the conditions the evidence sets). The report explains the score by it.
- Sentl's `additional_instructions` is composed from `instructions` and the dated `facts`. Sentl refuses an empty one
  (`invalid_argument`, "field is required", seen live on 2026-11-07), so `validate` refuses a question with neither.
- A fact may carry `current` and `outdated` terms, as answers write them; `period` counts the
  answers stating each (§Insights).
- A fact may carry `valid_from` and `valid_to` (UTC days, `YYYY-MM-DD`, both included), the days it holds; a fact with
  neither holds always. `validate` refuses a `valid_from` after its `valid_to`, and two facts of one question that hold
  on a common day; `period` refuses a day that is not a date. `former` lists the fact's own phrases that mark an
  outdated term as past, added to those of the market's language (§Insights). `verified_at` is the day the agent last
  found the fact stated on its source page, and `conflicts` lists `{date, text, source}`, what a page stated against
  it. `monitor.py fact` writes these two and nothing else, and neither is part of the criteria: the judge's
  instructions, `revise` and the figures ignore them. A foil may carry `domains`, the sites it owns; a cited page
  on one of them, or on a subdomain, is the foil's. A foil may carry `"category": true`: its names are the category's
  own words, which a question with `branded: false` may hold (`design.brand_aliases`); it is counted in the answers as
  any foil.
- `subject.places` (optional) lists where the subject is: its towns, regions, sites. `subject.namesakes`
  (optional) lists other organisations sharing the subject's name, each a `label` (unique) and at least one
  marker: `places`, `domains` (the sites it owns), `products` (what it makes or sells, as answers write it) and
  `listings` (address fragments of the pages listing it on other sites, such as a job site's company page).
  §Namesakes says how the markers are read. Without the field nothing changes. When a question names the
  subject, the sentence of `NAMESAKE_ANCHOR` (in the market's language, English otherwise) is appended to its
  rubric's anchor 1 as Sentl receives it (`compose_rubric`): an answer describing a namesake also rates 1.
  `validate` counts it in the anchor's length; `bind` and the criteria hash compare the rubric as sent.
- `subject.former` (optional) lists the aliases that are former names of the subject, each one of `subject.aliases`.
  They still count as naming the subject; `period` also counts the answers naming it by them alone (§Periods), so that
  a page still carrying an old name can be asked to correct it. Without the field nothing changes.
- A project may carry `replaced`: `{"by": "<key of the project replacing it>", "date": "YYYY-MM-DD", "series":
  "exclude" | "continue", "recorded_at": "<time>"}`, written by `monitor.py replace` on the operator's choice
  (§Replaced projects). The replaced project stays in `projects`, with its dimensions and questions. A project may
  carry `apart`: the keys of the later projects the operator answered are separate series, not replacements of it
  (`--series apart`).

**Sentl's limits, checked before any save:** dimension name and question label at most 100
characters; question at most 500; each rubric anchor at most 300; judge instructions,
facts included, at most 500; at least one question per dimension; rounds at least 1;
schedule `daily`, `weekly` or `monthly`.

### `sentl.json`

```json
{
  "schema": "sentl-monitor/binding@1",
  "organization": "<slug>",
  "projects": {
    "brand": {"project_id": 0, "version": 3,
              "dimensions": {"health": 0},
              "questions": {"health-1": 0}}
  }
}
```

It is kept apart from `study.json` so the same design can be set up again in another
organization. A replaced project's binding carries `replaced`: `{"by", "date", "series"}`, as in
`study.json`.

A snapshot also carries `closed`, written by the route's last step:
`{"closed_at": "<time>", "how": "kept" | "archived" | "deleted"}`. `kind` is the `kind` of the
saved `get-project-tool` response (`project` or `snapshot`) and is written only when Sentl returns
it. When a snapshot designed as a study is followed (`promote`), each snapshot's binding moves from
`projects` to `snapshots`, under the same key, so `setup` creates a project for it; the runs it
holds stay in `history/runs/<key>/`, and `ingest` refuses a later run of it. `promote` refuses a binding of kind `snapshot` in a folder of
the earlier shape, whose `study.json` has no themes.

### Version snapshot, `history/versions/<project>-<NNN>.json`

```json
{
  "schema": "sentl-monitor/version@1",
  "project": "brand", "version": 3,
  "source": "detected", "recorded_at": "2026-11-30T09:14:00Z", "seen_at": "2026-11-30T09:14:00Z",
  "window": {"from": "2026-10-31T09:02:00Z", "to": "2026-11-30T09:14:00Z"},
  "settings": {"models": ["..."], "rounds": 1, "schedule": "weekly", "active": true},
  "dimensions": [{"key": "health", "id": 0, "name": "Salute", "archived": false,
                  "questions": [{"key": "health-1", "id": 0, "text": "...",
                                 "criteria_hash": "<hash of rubric and judge instructions>"}]}],
  "changes": [{"question": "health-2", "change": "reworded"},
              {"change": "models", "added": ["<model id>"], "removed": []}]
}
```

`source` is `setup` (saved by the skill), `adopt`, or `detected` (found to differ from the
previous version by `monitor.py detect`). A `setup` version's `recorded_at` is when Sentl saved its
questions, the latest `updated_at` of the saved response's dimensions and questions, when that time
falls after the previous version's `recorded_at` and no later than the `bind`; otherwise the time
of the `bind`. A `bind` that finds the project unchanged moves the latest `setup` version's
`recorded_at` back to that save time when it is earlier, so a version bound after its runs is
dated before them; the runs already ingested under the version before are named, and `ingest`
matches each again. A change of models or rounds alone leaves the questions' `updated_at` as it
was, so a `setup` version that differs from the one before only there is dated, when `bind` records
it or finds it unchanged, at the start of the first run started between the two versions' dates
that ran with its settings. Sentl's `expected` count of the run in the listing given with `--runs`
says so when it is one setting's count and not the other's (questions × models × rounds); the
answers of the run given with `--run`, or of a run in `history/runs/`, say so when they hold a
model or a round only one of the two has. A run whose answers fit both, as a run of 3 rounds
stopped after round 1 fits 1 round, is told by the count alone; without it the date stays at the
`bind` and a note names the run. A run of the previous settings started after the first run of the
new ones also leaves the date as it is, and a note names both. `seen_at` is the last time a saved
`get-project-tool` response matched the version. A detected version carries `window`: the
previous version's `seen_at` and the time the difference was found; the edit was made
between the two. `change` is `created`, `reworded`, `new_intent` (with `replaces`, the key it
retires), `criteria`, `retired`, `renumbered` (with `from` and `to`, the old and new Sentl
ids), `models` (with `added` and `removed`), `rounds` (with `from` and `to`),
`schedule` and `active` (each with `from` and `to`, from `schedule_frequency` and `is_active`),
`dimension_added`, `dimension_archived`, `dimension_renamed` or `dimension_renumbered` (with
`from` and `to`); a question taken in by `adopt` starts its lineage with `adopted`. A question
or a dimension keeps its key through its Sentl id. One whose id changed while its text, or its
name, is that of a question of the same dimension, or of a dimension, whose id is gone is the
same one renumbered: it keeps that key, so its comparison goes on, and the lineage does not
record it. A text that differs from the version's only by the normalization of §Matching
is a transcription, not an edit. A change of schedule or activation alone is a `detected` version
whose questions are the previous version's: it starts no new baseline, and every figure of a period
is the same across it. `setup payload` does not refuse a saved project that differs only there, since
it sends the study's own schedule.

### Run snapshot, `history/runs/<project>/<run_id>.json.gz`

```json
{
  "schema": "sentl-monitor/run@1",
  "run_id": 0, "project": "brand", "status": "completed", "trigger": "scheduled",
  "started_at": "...", "finished_at": "...", "sentl_score": 3.4, "error": null,
  "version": 3, "ingested_at": "...",
  "plan": {"questions": ["health-1"], "models": ["<model id>"], "rounds": 1},
  "observed": {"models": ["<model id>"], "rounds": 1},
  "expected": 48, "received": 48, "judged": 47,
  "responses": [
    {"response_id": 0, "question": "health-1", "dimension": "health", "model": "<model id>",
     "score": 4, "sentiment": "positive", "answer": "...",
     "sources": [{"url": "...", "title": "...", "domain": "example.org"}],
     "match": "exact", "round": 1, "judge_report": "..."}
  ]
}
```

- `observed` is what the run measured: the distinct model ids that returned an answer, sorted, and
  the highest `round` Sentl numbered, `null` when no answer carries one. `plan` holds what the
  version configured; the two differ when a configured model returns nothing or Sentl asks more
  rounds than configured.
- `judge_report` is the judge's reason for the score, a text Sentl returns on each judged answer
  since 2026-10-31. An answer keeps it only when Sentl sends a text; `round` only when Sentl sends
  one.
- A run file is written once and never rewritten: files ingested before `observed` and
  `judge_report` existed lack them, and every reader takes a run without them.
- `plan` is the questions, models and rounds of the version in force, and `expected` their
  product; `received` and `judged` are counted from the response. `criteria_unknown` lists
  the questions whose rubric the run cannot be placed under (§Matching). `criteria_settled`,
  present when it is not empty, holds each question placed after all, with its version and
  how it was placed: `rubric` or `updated_at`.
- A run that started before the first recorded version (a run read from a project's history
  when it is adopted) has no known configuration (gap G2): `version` is `null`, and
  `plan` holds the distinct questions answered, the distinct models and the largest number
  of responses of one question–model pair as its rounds. Its `expected` counts every
  distinct question it asked, matched or not, so a run asked in a wording no version holds
  falls under the run floor of §Coverage.
- `score` and `sentiment` are `null` for an answer the judge did not score. Sentl returns
  `judge_score: null` with `sentiment: "neutral"` on such an answer.
- `answer` is `null` when the model returned no answer; Sentl leaves its score `null` too.
  Such a response counts against coverage and is left out of presence, whose denominator is
  the answers given.
- A source's `domain` is its URL's host without `www.`. A grounding redirect
  (`vertexaisearch.cloud.google.com`, the URL of every source one assistant cites) hides the
  site; its title is the site's domain and is used instead.
- Whether an answer names the subject or a foil, and whether a cited domain is owned, is not
  stored: `period` computes it from the aliases and owned domains in `study.json` at the time,
  by string match (case- and accent-folded, on word boundaries), never by asking a model. An
  alias the operator corrects applies to the whole history. `position` is the subject's order
  among the subject and the foils named in the answer.
- An occurrence of a name counts only where it does not lie inside an occurrence of a longer name of another party of
  the study (an alias of the subject or of another foil) that contains it (`common.mentions`): "Avena" inside "Valle
  Avena Superiore" counts for the subject alone, and inside "Avena Classica" for that foil alone. Presence, position,
  the foils named and the former names read the rule; two aliases of one party need none.
- A name counts in the answer's text as its reader reads it (`common.prose`): a Markdown link
  keeps its label and loses its address, a link whose label is itself a domain or an address
  goes whole, and so do bare addresses (`http://`, `https://`, `www.`) and the definitions of
  reference links. A domain written in a sentence ("see example.it for prices") stays a name.
  An answer whose only trace of the subject was `[example.it](https://example.it/page)` used to
  count as naming it. A period records the rule as `"names_counted_in": "prose"`; a period file
  without it was built before the rule and counted names anywhere in the answer. Such files are
  read as they are and never rebuilt: `deck` draws a period with the reader that counted it
  (`Reader.of`), so a deck drawn again from a period on file keeps its counts, and `period`
  tells the operator when it compares with a period counted the earlier way, since presence can
  differ by a few answers for that alone.
- `match` is `exact`, `version` (matched against the text of the other version tried for a
  run started inside a detection window) or `unmatched` (kept with the dimension and question
  Sentl returned under `asked`, excluded from every figure, listed to the operator).
- Runs are compressed because the history grows with every run: a project of 30 questions and
  4 models produces about 120 answers per run.

### Ended runs, `history/ended.json`

```json
{"schema": "sentl-monitor/ended@1",
 "runs": [{"run_id": 0, "project": "brand", "status": "stalled", "started_at": "...",
           "finished_at": "...", "error": "..."}]}
```

A run that ended `failed` or `stalled`, recorded by `ingest` from its results, once per `run_id`.
`started_at` is `null` when Sentl gives none, and such a run is placed in no period; `finished_at`
and `error` are present when Sentl gives them. No run file is written for it.

### Period metrics, `history/periods/<YYYY-MM-DD>.json`

```json
{
  "schema": "sentl-monitor/period@2",
  "date": "2026-12-10", "from": "2026-11-02T06:00:00Z", "to": "2026-11-30T06:00:00Z",
  "bucket": {"size": "month", "start": "2026-11-01T00:00:00Z", "end": "2026-12-01T00:00:00Z"},
  "names_counted_in": "prose",
  "runs": {"brand": [0, 0, 0, 0]}, "versions": {"brand": [2, 3, 3, 3]},
  "starts": {"brand": ["2026-11-02T06:00:00Z", "..."]},
  "excluded": {"brand": [{"run_id": 0, "reason": "..."}]}, "dropped": {"brand": {"0": ["health-2"]}},
  "projects": {"brand": {"total": {}, "by_model": {},
     "dimensions": {"health": {"total": {}, "by_model": {},
        "questions": {"health-1": {"total": {}, "by_model": {}}}}}}},
  "names": {"<model id>": "<public name>"},
  "previous": "2026-10-31",
  "design_changes": [{"project": "brand", "change": "reworded", "question": "health-2",
                      "text": "...", "previous_text": "...", "since": "2026-11-09"}],
  "cited": {"new": [{"project": "brand", "dimension": "health", "domain": "example.org", "answers": 3,
                     "owned": false}], "lost": []},
  "presence_sources": [{"project": "brand", "dimension": "health", "question": "health-1",
                        "new": [{"domain": "example.org", "answers": 3}], "lost": []}],
  "record": {"brand": {
     "bucket": {"size": "month", "start": "2026-11-01T00:00:00Z", "end": "2026-12-01T00:00:00Z",
                "cells": [{"model": "<model id>", "question": "health-1", "criteria": "<hash>",
                           "runs": [{"run": 0, "answers": 1, "judged": 1, "mean": 4.0, "present": 1,
                                     "favourable": 1, "stating": 1, "current": 1}]}]},
     "before": {"size": "month", "start": "2026-10-01T00:00:00Z", "end": "2026-11-01T00:00:00Z",
                "period": "2026-10-31", "cells": []},
     "common": [{"model": "<model id>", "question": "health-1", "criteria": "<hash>"}],
     "figures": {"project": {"mean": {"before": 3.5, "now": 4.0, "delta": 0.5, "cells": 1}},
                 "dimensions": {"health": {}}, "questions": {"health-1": {}}},
     "headlines": {"project": {"mean": {"before": 3.5, "now": 4.0, "effect": 0.5, "low": 0.38, "high": 0.62,
                                        "p": 0.0001, "q": 0.0004, "provisional": false,
                                        "runs": {"before": 4, "now": 5}, "label": "changed"},
                               "presence": {}, "favourable": {}, "current": {}},
                   "dimensions": {"health": {"mean": {}}}},
     "screen": {"mean": [{"model": "<model id>", "question": "health-1", "criteria": "<hash>", "before": 3.5,
                          "now": 4.0, "effect": 0.5, "low": 0.38, "high": 0.62, "runs": {"before": 4, "now": 5}}],
                "presence": [], "favourable": [], "current": []},
     "series": [{"start": "2026-10-01T00:00:00Z", "end": "2026-11-01T00:00:00Z",
                 "vendors": {"<vendor>": {"mean": 3.5, "answers": 2, "models": ["<model id>"]}}},
                {"start": "2026-11-01T00:00:00Z", "end": "2026-12-01T00:00:00Z", "vendors": {}}]}}
}
```

`series`, in the record of the report's own period only, holds one entry per bucket from the first bucket with a run
of the study up to the report's bucket: per vendor (the model id before its first `/`), the mean rating of its answers
over every cell it answered in that bucket, weighted by the answers judged, the answers and the exact models. A bucket
with no completed run has an empty `vendors`. `period` carries the entries of the latest earlier period file with the
same bucket size and adds the buckets after it, so a slim pack keeps the history; the deck's slide of what changed
draws it.

Each cell also carries `readings` (the distinct readings among the answers given) and
`authors` (answers citing owned, a foil's and third-party pages, each out of `with_sources`,
and `foil_pages`, the foil pages most cited). A question's scope may carry `facts` (the terms;
per cell `given`, `stating`, `current_only`, `outdated_only`, `both`, `current_share`, for all
assistants, `by_model` and per run in `runs`; `held` when a fact has days: each fact read, its days and its runs), `group_sources` (per group, `outdated`, `current`,
`low` or `high`, up to five domains, each with `citing`, `answers` and `share` in the group and
the same under `other` for the opposite group), `presence_runs` (per run `named` of
`given`, for a question naming no brand), `namesake_answers` (`run_id`, `response_id` and the `namesake`
label of each answer about a namesake, §Namesakes), `episodes` (`measure`, `first`, `last`, `first_at`, `last_at` (the start
times of the episode's first and last run), `runs`,
`values`, `range`, `earlier`, `side`, `closed`, and on a closed episode `later`: the runs of the
period after it whose value lies on its side of `range`, each `date` and `value`) and `missing`
(per model `answers`, `given`,
`judged`, `mean`, `mean_without`); each is present only when it has content, except `later`,
  present on every closed episode, empty when no later run lies on its side. The period
carries `presence_sources` for a project whose presence headline is labelled changed: per question where the presence
of a common cell moved, the domains `new` and `lost` in the answers naming the subject. §Insights gives the rules.

`previous` is the date of the period before, the latest reported or rebuilt one, and `null` for a period with none.
`design_changes` and `cited` set the period against it: the design changes since it, and the domains cited new or
lost, five per list across all dimensions and projects. Each entry names its project and dimension, because two
projects of a study may share a dimension key: `adopt` and `detect` keep keys unique across the study, except for a
dimension archived when its project was adopted and restored after another project took its key. A project whose
replacement was answered otherwise since the period before was built is left out of both (§Replaced projects).

`settings` holds, per project, the models, the rounds and the schedule of the period: those
of the latest version among its runs, or, for runs older than every version, the rounds and
the schedule the runs show (the largest number of answers of one question–model pair, and
the median gap between their starts), falling back on the first version's schedule for a
single run. The deck's method table states the models and the rounds from each run's `observed`, and falls back on
`settings` for a run ingested before `observed` existed.

`continued` (present only when it has content) lists each replaced project whose series the
successor carries on (`series` `continue`, §Replaced projects), in every period where the successor
is measured, the replaced project's runs in it or not: `project`, `by`, `date`, `questions` and
`dimensions` (the replaced project's keys matched to the successor's in this period), `unmatched`
and `ambiguous` (`{key: text}` of the replaced project's questions the successor does not ask, and
of those whose text is asked under more than one topic with no topic name to settle it), `crossed`
(`{key: {text, runs}}` of the matched questions whose answers in those runs were judged under other
criteria than the successor's, left out of the period), and `models` (`before`: those of the
replaced project's runs in the period, empty without them; `after`: the successor's own). Those runs
stay listed in `runs`, `versions` and `starts` under the replaced project's key; the successor's
block in `projects` and its `asked` hold their answers. `replacements` holds the replacements that
shaped the period, `{replaced key: {by, date, series}}`; `deck` refuses a period whose
`replacements` differ from what `study.json` records for its date, and a later period is not
compared with this one for the projects whose answer differs now (§Replaced projects).

`health` holds, per project the period reads, what the period lacks: `completed`, the completed
runs started in the period's window, those under the run floor included; `ended`, the entries of
`history/ended.json` started in it, without their project; `weeks_without_run`, the ISO weeks
(`2026-W45`) overlapping the window in which no completed run of the project started; and
`schedule`, the latest version's. Weeks are listed only on a `daily` or `weekly` schedule, and a
week counts once it has ended by the end of the report's date, when it starts after the project is
first known (its first run or version), and when it ends before the date the project was replaced.
A week still open on the report's date is read by the next period. `period` prints one line per
project from it for the operator; the deck reads none of it. A snapshot's period has no `health`.

`excluded` lists the runs left out under the run floor, `dropped` the questions a run lost
because their criteria changed later in the period or are unknown for it (§Comparability,
§Matching), and `starts` the runs' start times beside `runs` and `versions`. `asked` holds,
per project, the dimensions and questions of the period with the names and wordings its
runs had: those of the latest version among its runs (the first version for runs older than
every version), less any with no answer expected. The deck reads the period's
dimensions and questions from it, so an edit made after the period's last run belongs to the
next period. A design change's `since` is the start date of the period's first run under the version that made it.

Each `total`, and each model under `by_model`, is a cell: `mean`, `figure` (false when fewer
than 80% of the expected answers were judged), `received`, `judged`, `expected`, `coverage`,
`bands` (answers scored 1–2, 3, 4–5), `presence` (`named` answers out of the `given` ones,
their `rate`, and the mean `position`), `unstable_pairs` (question–model pairs whose answers
in the period differ by two points or more), `domains` (domain → answers citing it) and
`owned` (answers citing an owned domain out of the answers citing any). `names` maps each
model of the period and of the periods compared with it to its public name, which the deck
prints and its `check` needs to tell a name from a figure. When `study.json` records namesakes, each cell also
carries `namesakes` (the answers about a namesake: `given`, `judged`, their `bands` and the judged ones per `labels`),
and the period carries the `namesakes` it read; the cell's own figures still count those answers. A mixed answer
(§Namesakes) is about no namesake, so `namesakes` and `namesake_answers` leave it out, and the cell's own figures count
it as the subject's, as the record's cells do. The period then carries `mixed` per project: `count`, the mixed answers of its bucket; `before`,
those the record's bucket before holds (null when its rows carry no `mixed`, as in a period file of 0.15.0 or earlier read for the bucket before; absent from a snapshot's period); and
`answers`, each with its `run_id`, `response_id`, `model`, `question`, `score` and the addresses of its `sources`.
`period` prints one `Mixed answers of K` line per project for the operator.

The report's period, not a rebuilt one, carries `judge_disagreements` per project: the answers whose score their text
contradicts, each with its `run_id`, `response_id`, `model`, `question`, `score`, `kind` and the judge's
`judge_report` whole, null when Sentl sent none. `low_but_present` is an answer scored 1 or 2 that names the subject, is
neither mixed nor about a namesake, and, on a question with a fact holding on its run's day, states the current term
and no outdated term outside a former phrase (§Insights). `high_but_wrong` is an answer scored 4 or 5 that states only
the outdated term outside a former phrase, or is mixed. An answer of neither kind is not listed. `period` prints one
`Judge disagreements of K` line per project; the deck reads neither field.

When `study.json`
marks former names, each cell carries `former` (the `answers` naming the subject by a former name alone and the `pages` they
cite most, each counted once per answer), the period carries the `former` names it read, and `check` accepts those counts
over the answers given and those naming the subject. A question's or a dimension's `mean` is the mean of its
judged answers; a project's `mean` is the mean of its dimension means, the way Sentl
computes a run's score (A4). A period rebuilt from a project's history carries
`"rebuilt": true` and no `design_changes`, `cited` or labelled record (see Periods). `bucket` and `record` are described in §The
record; a snapshot's period has neither, and a period file written by 0.14.0 or earlier has neither.

### `history/reports.json`

A list of `{date, file, status, period: {from, to}, runs, previous, deck}`, in date order.
The deck's `check` writes the entry of its date again from the period the deck read, its bounds and `runs`, on a first
check, on a redo and on an entry an earlier version wrote, so a run ingested since is not pooled again by the next period.
When it passes, the entry is `final`, with `deck`, the deck's text `reports/<date>.deck.json`, and `last-report.json`
says `written`, a draft entry included. A quick deck that passes records its entry the same way, with `deck` naming
`reports/<date>.quick.json`, unless the entry already names a full deck that passed, which stays. `check --unattended` on a deck that fails writes the period as `draft` when the
date has no entry yet; on a date that has one, the entry keeps its status and its `deck` and takes the period's runs. The
next period starts after the runs of the latest entry, a draft included, and a draft counts as the previous period. An
entry an earlier version wrote for its long report carries `file`, `reports/<date>.md` or `.draft.md`, and is read like
any other: its period bounds the next one and it is the previous period. The deck's `check` keeps that `file` while the
report is in the folder and drops it once the report is gone; a `file` that names a deck, as earlier versions wrote it,
is dropped too. The next deck compares with the latest earlier entry whose deck passed, and a pack holds that deck's text. In a snapshot folder the deck that passes replaces the entries of the earlier dates, so the folder records one deck, the one that read every run. `previous` is the date of the period the entry's period compared with, a rebuilt one included; it is
null on a first period. `last-report.json` holds `{at, outcome, detail}`, where `outcome` is
`written`, `draft`, `nothing_new` or `below_floor`.

## The stages

### `brief <subject>`

1. **Read what the client gave.** Positioning decks, product sheets, complaint summaries,
   brand-health studies, social-listening reports. List every theme each document raises,
   with the document's name as the origin's `detail`. Origins: `client_material` (a document),
   `client_issue` (a concern the client raised in conversation), `client_analysis` (another
   analysis the client ran). Summarise back in three lines, then ask only about the gaps.
2. **Define the subject.** Label, kind (brand, category, method, organisation), aliases, the
   foils it is measured against with their aliases, the components (an ingredient, a
   material, a technology) with their terms, owned domains, market and language. Then the
   personas, each with its group, situation, decision, the questions it types and its search
   seeds, and the sources to watch: regulators, consumer associations, the press and other
   bodies the assistants cite and nobody asks as.
3. **Collect search demand** (next section). A theme that only search surfaced joins the
   inventory with origin `search`.
4. **Write `brief.md`**: the subject, the theme inventory (theme, origin, detail, search
   demand), the search-demand table with its source and date or the no-volume statement, a
   proposal for who asks with the reason, the persona table (`| id | label | group | situation |
   decision | asks | search evidence |`, a persona with no suggestion marked *without search
   evidence*), the sources to watch, and the documents read.
5. **Stop.** Say which themes came from documents, which from the operator, which from search.

### Search demand

**Always, without a key.** `monitor.py demand autocomplete --seeds seeds.json --hl <lang>
--gl <country>` sends each seed to Google's suggestion endpoint in the market's language and
country, as typed and followed by each question stem (Italian: *è, fa, come, perché, quanto,
quale, si può*; English: *is, does, how, why, can, which, vs*; `--stems` for any other
language). Every prefix is recorded with its source and date. Prefixes that could not be
fetched are listed and the command exits 1; running it again fills them. Each persona's seeds
are sent the same way and recorded under `personas` in `search-demand.json`; the sources to watch
are never sent.

**With a keyword-data source.** The playbook asks for a capability: monthly volume and
related searches for a keyword, a location and a language. It reads the tool names from the
connected server when the step runs, and writes what the tool returned to `volumes.json`
with the provider, the tool and the date. An export file from such a tool is accepted in the
same shape. `monitor.py demand volumes volumes.json` merges it and then:

- **keeps a related search only when it concerns the subject**: it must contain a relevance
  term (an alias of the subject or a foil, a component term, or a non-stopword of the seed it
  came from). The count of dropped related searches is recorded per keyword, and the agent
  reviews the kept list before the brief;
- **classifies every keyword** as `subject`, `foil`, `component` or `generic`;
- **never adds volumes across classes**: a theme's volume is reported per class, so the
  searches that name the subject stay apart from the searches about a component alone.

**Without a volume source.** The agent says so to the operator when the step runs. `brief.md`
carries the line, and `monitor.py demand summary` prints it: *the counts are Google suggestions:
they measure how many ways a theme is phrased, not how many people search it.*

`monitor.py demand import --provider P --tool T --theme X file.csv` reads an export of a
keyword tool (a keyword column, a volume column and, optionally, a `related to` column that
makes a row a related search of the keyword it names), writes `volumes.json` and merges it as
`volumes` does. A JSON file in the `volumes.json` shape is merged as it is. A volume that is
not a whole number refuses the file (exit 2), and so does a theme absent from `seeds.json`; a
refused file changes nothing.

`monitor.py demand namesakes` proposes, for the operator to judge, other organisations sharing the subject's name: the
words that suggestions naming the subject add and the study never uses, the cited sites named like the subject that it
does not own, the pages of other sites whose address carries its name, and the places the answers say it is based in that
`subject.places` does not hold. It reads `search-demand.json`, `seeds.json`, `study.json` and the runs ingested, skips
the namesakes already recorded and writes nothing; the operator's choice goes to `subject.namesakes`.

`monitor.py demand summary` prints, per theme, the distinct suggestions, the volume per
class or none, and the top queries (by volume when there is one, else the first suggestions).
A keyword that appears twice in a theme counts once. `design` copies it into each theme's
`search` block. With `seeds.json` in the folder, `summary` then prints each persona by id and
label with its distinct suggestions and top suggestions, or `without search evidence`, and the
sources to watch on a line of their own.

### `design`

The steps run in the order the report tells them:

1. **Themes.** Merge duplicates; a theme with no origin is traced or dropped.
2. **Dimensions.** Each comes from one or more themes and is named the way the client names
   it. Five to seven per project, two or three questions each. A theme left out says why in
   `design_rationale`.
3. **Projects.** A project groups the dimensions the reader takes one decision with. **One
   study project is one Sentl project**, because Sentl computes one score per run per
   project: a project that mixes questions naming the subject (read by mean score) with
   questions naming no brand (read by presence) produces a score nobody can read. Projects
   also differ in models, rounds and schedule. When the brief lists personas, projects are
   grouped by the personas they serve, with branded and unbranded questions still apart.
   Sentl sets no cap on dimensions or questions, so capacity plays no part in the split. A
   snapshot is split by the same rule, one snapshot in Sentl per project.
4. **Who asks.** `generic_consumer`, `personas`, `stakeholders` or `mixed`, with the reason.
   The brief's personas are copied into `study.json`; with personas, stakeholders or mixed,
   each question's `persona` is an id of that list. The playbook proposes to spread each
   persona's questions along the funnel (discovery naming no brand, comparison with the foils,
   the decision on the subject's offer, the experience after); the operator may use another
   framework, recorded in `design_rationale`, and `validate` does not check it.
5. **Questions.** Written as the person types them, in the market's language, starting from
   the top queries of the theme. A question that names no brand contains no alias of the
   subject or of a foil. Where a dimension's searches lean one way, the opposite question is
   added and the two are paired. The market is named in the question when it matters,
   because Sentl sets no location for the researcher models.
6. **Rubrics.** Five anchors per question, each an observable property of the answer, adapted
   from `catalogue.md` (the dimension catalogue). On a question that
   names no brand, 2 is *not mentioned* and 1 is *named negatively or advised against*. The
   axis is chosen before the anchors are written. Judge instructions carry the dated facts
   the judge needs to recognise an outdated or wrong statement.
7. **Narrative.** Research question (neutral: what is monitored, never one valence of it),
   purpose, audience, each project's question and decision, each design choice with its
   reason, score axis.
8. **Models, rounds, schedule, report cadence.** From the saved `list-ai-models` response, by
   one reasoning for a study and a snapshot: the assistants the audience uses, as the operator
   or the brief records them and never an invented share of use; two model families or more
   (the maker an id names before the slash; `validate` warns on one); at least one model that
   searches the web and cites its sources; the tariff per call. Projects of one study may ask
   different models, and `review` prints each with its tariff and the credits of one run.
   Rounds × runs per report period (from `schedule` and `bucket`) should reach three
   answers per question and model, so a period's figure does not rest on a single answer.

`monitor.py validate` refuses: a schema error; a field over Sentl's limits; a dimension fed
by no theme or a theme with no origin; an alias in a question marked as naming no brand; a
dimension with `search_lean` and no question of the opposite framing; a pair whose two
questions sit in different dimensions or share a framing; duplicate keys; two questions with
the same text in one dimension or two dimensions with the same name in one project (results
identify questions by dimension name and text); a model id absent from `list-ai-models`; a
narrative without research question, purpose, audience and reason, or a project without its
question and decision. It warns on: dimensions per project outside 5–7, fewer than two
questions in a dimension, a project mixing branded and unbranded questions, fewer than three
answers per question and model per report period.

`validate --models <saved list-ai-models>` prints `validate failed: N problem(s)` and one line
per problem, exit 1, or `validate passed` and one `warning:` line per warning, exit 0. Beyond
the list above it refuses a pair with other than two questions or whose framings are not one
positive and one negative, a missing `persona` when the audience is `personas` or
`stakeholders`, a `persona` absent from the study's `personas` list when the audience is
`personas`, `stakeholders` or `mixed` and the list exists, a `personas` value of another type
than a list, a persona that lacks a field or repeats an id, a blank `suggestion` or one that
`search-demand.json` records under no theme and no persona (compared after folding case and
accents), and a dimension with no question. A question's judge instructions are counted
as Sentl receives them: the instructions followed by the dated facts with their `current` and
`outdated` terms (`compose_instructions`). A snapshot `study.json` is checked by the snapshot
mode of `validate` and `review` (§`snapshot <subject>`); any other `kind` is refused with exit 2. Answers per question and model per report period is
`rounds` times the runs in a period: daily 7 (weekly report) or 30 (monthly), weekly 1 or 4,
monthly 0.25 or 1.

`monitor.py review` writes `study-review.md`: the narrative, the theme inventory with
origins and search demand, the personas (each with its group, situation, decision, the questions
it types, its search evidence and the study's questions asked as it), projects and dimensions
with question counts, every question with its persona, framing and rubric, and the credit
estimate from the models' tariffs. The
estimate for a project is its questions times `rounds` times the sum of its models' `credits`
(the tariff per call in `list-ai-models`), for one run and for a report period; judging costs no
credits, and `estimate-run-tool` gives the total before a run starts. `review` refuses a
study that fails `validate` and a model whose `credits` the response does not give (exit 2).

**Revising a study.** A question keeps its `key` when it is reworded with the same intent
(lineage `reworded`), and gets a new key when the intent changes (`new_intent`; the old key
is retired). A change to the rubric, the judge instructions or the facts is `criteria`.
The operator confirms each classification at the gate. Comparison across versions follows
these labels (see Comparability).

`monitor.py revise --previous <the earlier study.json> [--new-intent KEY] [--dry-run]` compares
the edited `study.json` with the earlier one and writes the lineage: the next version number is
one more than the highest in any lineage; a question whose text changed gets `reworded` and
keeps its key, or, if named in `--new-intent`, takes the next free `<dimension>-<n>` key with
`{"change": "new_intent", "replaces": <old key>}` while the old key and text go to the
dimension's `retired` list with the version; a changed rubric, instruction or fact is
`criteria`; a question absent from the edit is retired; a new one gets `created`. A retired key
is never given again, and `validate` refuses a key that appears twice among questions and
retired entries.

### `setup`

1. Preflight: `list-organizations` (connection and role), `get-organization-tool` (credits,
   subscription).
2. Ingest every completed run not yet in `history/runs/` for projects that already exist;
   runs Sentl cannot return go to `history/unavailable.json` and do not block the save.
   `payload` enforces it: given the saved `list-runs-tool` response, it refuses (exit 2) while
   a completed run is neither ingested nor unavailable, and names the runs. A run still open is
   named in its notes. It also refuses a saved project that differs from the latest recorded
   version, since a save would overwrite an edit made in the panel; `detect` records it first.
3. New project: `payload` prints the `create-project-tool` arguments (the project is created
   paused); after the call, `get-project-tool` is saved and `monitor.py bind` records the
   project, which holds no question yet. `update-project-settings-tool` is called when the
   saved project's name, models, rounds or schedule differ from `study.json`; `payload` prints
   it and never sets `is_active`.
4. Questions: `monitor.py payload` builds the `save-project-questions-tool` arguments, keeping
   every id from `sentl.json`; a new question or dimension has none. Every write tool call,
   a dry run included, has the operator's explicit go. The tool is called with `dry_run: true`
   first and the changes are shown to the operator; then for real. `payload` never sets
   `delete_missing`: the playbook adds it to the real call only when the operator approves the
   listed deletions, and `payload`'s notes name the questions that would be deleted. A
   dimension to drop is sent archived with its id.
5. Bind: `get-project-tool`, saved; `monitor.py bind` records the ids in `sentl.json` and a
   `setup` version in `history/versions/`, with the changes between the versions (`created`,
   `reworded`, `new_intent`, `criteria`, `retired`, the dimension changes, `models`,
   `rounds`). It refuses a saved project that does not hold `study.json`: a dimension or
   question missing, a text, rubric or judge instructions that are not the study's (the save
   did not apply). A project with no dimension and none bound is just created and is bound
   without that check. A change of models or rounds alone is dated at the start of the first run
   that ran with it when a run started before the `bind` (§Version snapshot), and the runs to
   ingest again are named.
6. `estimate-run-tool`: credits per model, available credits, whether the
   run can start. Shown to the operator.
7. Only on the operator's explicit go: `trigger-run-tool` for a first run, and
   `update-project-settings-tool` with `is_active: true` for the schedule. If a run is already
   open, the skill follows it and starts nothing.
8. `project-edit-link-tool` gives the operator the project's page in Sentl.

### `adopt <project>`

`list-projects-tool` to find it, `get-project-tool` saved, and the results of the project's
latest completed run saved. `monitor.py adopt` writes `study.json`, `sentl.json` and an
`adopt` version. It refuses a saved project in which a question text or a dimension name of
that run is not found (see Responses saved by the assistant), and the assistant saves the
project again. Every question gets a key; every dimension a theme placeholder. The agent
then asks the operator for what Sentl does not hold: purpose, research question, who asks
and why, the origin of each dimension's themes, subject aliases, foils with their domains and
owned domains, the subject's places and its namesakes (`demand namesakes` proposes candidates once runs are ingested),
market and language, the deck's language (`report_language`), `report_every`, who wrote the criteria
and when, and for the questions whose facts carry a figure or a name (prices, fees, people in
charge) the current and outdated terms.
`list-runs-tool`, saved and read by `monitor.py runs`, names the latest completed run by start
time and the runs available; the first `report` rebuilds the periods before the first one from
them (see Periods). When more than half of the questions of the adopted project, or of a project
already in the study, are worded as the other's, `adopt` asks at once and the operator answers
`exclude`, `continue` or `apart` (§Replaced projects).

### `report`

1. `list-runs-tool` for each project in `sentl.json`, saved; `monitor.py runs` prints the
   runs to fetch, ordered by start time, never by their position in the listing, which is
   newest first with exceptions. New runs: completed (`completed` or
   `completed_with_warnings`) and not in `history/runs/`, started in the latest bucket complete by
   the period's date and after the last run of the previous period; on the
   first period, those started in that bucket and the four buckets before it; none when the
   previous period covers that bucket. Runs in
   `history/unavailable.json` are requested again. Runs not final yet, runs ended with no
   results, runs the listing shows under the floor and statuses never seen are listed apart and
   not fetched (§Responses from Sentl); the runs ended with no results that `history/ended.json`
   does not hold yet end a `Record:` line. `runs` without `--saved` prints the tool's arguments for
   the window; a listing whose `total` exceeds the runs read is refused, and one saved without
   `total` is warned about when its oldest run started after the window's start. Unattended, the
   listings are saved as `inbox/runs-<project id>.json`, later pages as `.p2.json` and on, and
   `monitor.py pending` reads them: when no project has a run to fetch and none holds a run
   ingested but not yet in a period, it writes `nothing_new` to `last-report.json` and the route
   stops. A period dated the day of the invocation counts as the previous one, so a second
   invocation on the same day finds nothing new.
2. `get-project-tool` for each project, saved; `monitor.py detect` compares it with the latest
   version and records a `detected` version on a difference. With the operator present it
   runs with `--dry-run` first: a reworded question keeps its key unless the operator says it
   now asks something else, and is then recorded with `--new-intent <key>`.
3. `get-run-results-tool` for each new run, saved to `inbox/`; `monitor.py ingest` writes the
   run snapshot. A saved response that does not parse as complete JSON is refused, since a
   host that truncates output cuts it mid-string. A run whose `project_id` is not the project
   `--project` is bound to in `sentl.json` is refused with exit 2, naming both ids; a run of a
   snapshot set aside under `snapshots` is refused the same way. Fewer answers than expected count
   against coverage. A run whose results come back as a server error goes to
   `history/unavailable.json`. A run on the `Record:` line is fetched the same way, and `ingest`
   records it in `history/ended.json` and writes no run file.
4. The agent reads each fact that holds today on its source page (`monitor.py page`). `monitor.py fact --verified`
   records the day the page stated it; `fact --conflict --source` records what a page states against it, which the
   agent tells the operator. Neither changes the fact, its terms or its days.
5. `monitor.py period` builds the period: the runs of the latest calendar bucket complete by the
   date, pooled; on the first period, the four buckets before it rebuilt as well (see Periods). It
   computes the cells, the record of the bucket against the bucket before with each headline
   labelled (§What counts as a change), the design changes and cited domains since the period
   before, and writes
   `history/periods/<date>.json` and `history/material/<date>.md`. It refuses a study without
   `report_every`, and a date whose latest complete bucket an earlier report covers.
6. The route goes on into the deck, `report/DECK.md`, with the same date (§The deck): `monitor.py deck`
   writes the figures file and the text to fill, the agent writes `reports/<date>.deck.json`, and
   `monitor.py check` on it records the period in `history/reports.json` with status `final` and
   `last-report.json` says `written`. Fail, when unattended (`check --unattended`): the period is
   recorded as `draft` when its date has no entry yet, an entry already there takes the period's runs
   and keeps its status, and `last-report.json` says `draft` and what failed; a later `check` that
   passes makes it `final`. `period` records `below_floor` in
   `last-report.json` when it ends with exit 4. `monitor.py pdf` prints the deck and its copy
   to send. No long report is written.
7. In the chat, never in the deck: the runs covered, runs left out, unmatched responses,
   versions detected, facts older than 90 days, facts whose page states something else.

### `compare <folder> <folder>`

Two snapshots of one subject, taken at two moments with no study between them. `report` already compares a
promoted study with its snapshot, so this serves only snapshots that were not promoted. The earlier folder comes first; a
folder with no period, that is no snapshot, or that holds several snapshots, is refused. Questions are matched by Sentl's id when both folders bind one
project and by text otherwise, and a question on one side only is refused by name, as is a dimension whose questions sit in
two dimensions of the other side. The figures are the periods', pooled on the assistants both sides asked; the limits name
them when the two differ. Each row is labelled as a headline is (§What counts as a change), on the per-run values of the
cells both sides hold; a side of 3 runs or fewer is provisional, and a snapshot of one run always is. The report takes the
later date and the order purpose, changes, limits, and its rows are written by the script. `check` on a `.compare.md`
reads the order, the rows and the limits against `history/compare/<date>.json` and the leaks of §The deck. It calls no
tool and spends nothing.

### `snapshot <subject>`

A one-off check in its own folder: a study designed by the rule of `brief` and `design`, run once
as snapshots in Sentl, one deck, and nothing left running in Sentl. A snapshot differs from a study
only in schedule, report cadence and the cost shown. `study.json` carries `"kind": "snapshot"`,
no `report_every`, no schedule on its projects, `rounds` on each project (3 proposed, as for a
study) and `narrative.reader`. Each project is one snapshot in Sentl, named
`Snapshot · <subject> · <project> · <date>`; a snapshot takes none of the plan's project slots.
The earlier version ran on Sentl end to end on 2026-11-07 with skill 0.6.0 (M10).

1. **Preflight.** `list-organizations` (connection, and the Owner or Admin role in the
   organization the operator picks), `get-organization-tool` (credits, subscription),
   `list-projects-tool` (the operator is told of any project already named after the
   subject), `list-ai-models` saved.
2. **Brief.** `brief/BRIEF.md` with what a prospect gives: its step 2 is skipped when there is
   no client material; themes come from the operator's remarks (`client_issue`), the search
   suggestions (`search`) and a probe (`probe`); personas as a list; seeds per theme and persona;
   volumes only with a keyword-data tool and the operator's yes; who will read the deck and in
   which language.
3. **Design.** `design/DESIGN.md` steps 2 to 9, the study's rule: themes with origins, five to
   seven dimensions per project, each fed by a theme, two or three questions each, projects split
   by persona group and by naming the subject or no brand, models of two families or more.
4. **Gate.** `monitor.py validate` runs the study's checks plus the absence of a schedule and of
   a report cadence; `monitor.py review --credits-available <n>` writes `study-review.md` with the
   credits of each snapshot's run at its rounds and at 1 round, and the total, against the credits
   available.
5. **Budget and approval.** A budget below the design's cost: the operator chooses which
   snapshots or dimensions to leave out, recorded in `narrative.design_rationale`. Stops for the
   operator's approval.
6. **Snapshots.** For each project: `monitor.py payload` builds `create-snapshot-tool` with the
   name, the models and `rounds`, always sent, since Sentl creates a snapshot of 5 rounds without
   them; on the go it is created, `get-project-tool` saved and bound; then
   `save-project-questions-tool` with `dry_run: true` and for real, and bound again. Sentl takes 1 to
   10 rounds on a snapshot; a refusal of the rounds stops the route with Sentl's code and message, as
   any refusal of a write does.
7. **Cost.** Before each snapshot's run, `estimate-run-tool` saved to `inbox/estimate-<key>.json`
   and shown in Sentl credits. Stops for the go.
8. **Run.** On the go, `trigger-run-tool` once for that snapshot. The snapshots run one after the
   other, each once the previous run is final and after its own estimate and go. The operator may
   run a snapshot again by hand; a run ended `completed_with_warnings` with a researcher's answers
   missing is run again only on the operator's go after its estimate.
9. **Period and deck.** Each completed run saved from `get-run-results-tool` and ingested under its
   snapshot's key; `period` pools the runs of every snapshot, with no window and no comparison, and
   needs no `report_every`; a run under the 90% judged floor is left out, and named with its judged
   share, when another run of the same snapshot meets the floor, and every run of a snapshot is
   pooled when none does; a snapshot of `study.json` never created or never run
   is left out of the period and the deck, and `period` names it; then the deck of that period (`report/DECK.md` or
   `report/QUICK.md`). The deck's `check` records the period in `history/reports.json` as final.
10. **End.** For each snapshot the operator keeps it, deletes it, or follows the subject. Deleting
    is `delete-snapshot-tool` on the operator's go, then `monitor.py close --project <key>
    --deleted`; keeping is `monitor.py close --project <key> --saved <get-project-tool, read now>`,
    which refuses a project still active and records `archived` when Sentl says so; `--project` may
    be left out when the folder holds one snapshot. Both write `closed` to `sentl.json`; closing a
    closed snapshot changes nothing. Deleting loses nothing the deck needs, because the runs are
    saved in the folder.

**Where it resumes.** `monitor.py resume [--runs <one list-runs-tool response per snapshot not
closed>]` reads the folder and prints `Next step: design`, `project`, `cost`, `run`, `deck`, `end`
or `done`, naming the snapshot and the runs: no `study.json` → design; a snapshot not bound, or
bound with no question → project; a run open in any snapshot → follow it and start nothing; the
first snapshot whose runs ended with no results → run, told to the operator; the first snapshot with
no run → cost and go; a completed run not in `history/runs/`, no deck that passed `check`, or a run
ingested that the latest deck to pass did not read (a snapshot run again by hand after the deck; a
run that deck's period left out under the judged floor counts as read) → deck; a snapshot not
closed → end; every snapshot closed before a run of it was ingested → done, saying that no deck is
written. The listing of a closed snapshot is not read. A listing of a project
no snapshot of the folder is bound to is refused, and so is a missing listing.

**Following the subject.** `monitor.py promote --answers <json> --models <list-ai-models>` on a
snapshot designed as a study, every snapshot bound and run and the deck passed after reading every
run ingested (a later run is refused, naming it, until the period and the deck are built again): `kind` becomes
`study`; the answers give `schedule` (one value, or one per project key), `report_every`, and
optionally `rounds` (one value, or per project key); each project's name drops `Snapshot` and the
date. Themes, personas, dimensions, questions and models are untouched. The study is validated as
`design` does and nothing is written when that fails. The snapshots' bindings move to `snapshots`
in `sentl.json`, and `setup` creates each project from its step 4. `bind` of a project created for
a key whose questions were asked before records no question as retired on its empty bind, and
compares its full bind with the last version that held questions, so a question kept as it was
stays comparable: the first `report` compares its period with the snapshots'.

**A snapshot of the earlier shape** (no themes in `study.json`: one project of four or five
catalogue dimensions with one question each, rounds 1) still validates under its earlier rules,
and `period`, `deck`, `check` and `compare` still read it. Its `validate` refuses: fewer than 4
or more than 5 dimensions; a dimension with more or fewer than one question; a dimension without a
catalogue id or with an id absent from `catalogue.md`; a field over Sentl's limits; an alias in a
question marked as naming no brand; a model id absent from `list-ai-models`; rounds other than 1;
a schedule; a narrative without research question and purpose; a study with other than one
project; a dimension without `measures` or without an entry in `design_rationale`; a question
without a `persona`; a `suggestion` that `search-demand.json` does not record under the
question's dimension; a question with no `suggestion` when its dimension's block there holds one;
duplicate keys. It warns when every dimension names the subject. Such a snapshot created as a
project before Sentl had snapshots is promoted on its own project: the schedule, `report_every`,
the audience and the project's question and decision come from the operator's answers, each
dimension gets a theme whose origin is `probe`, and `sentl.json` is untouched. Such a snapshot
created as a snapshot in Sentl is not followed: a study is designed for the subject.

**Reading a snapshot.** The deck places each question in its block and reads each dimension on
its own: by its score when the question names the subject, by whether and where the subject
appears when it names no brand. The run floor of §Coverage does not apply to a snapshot's runs; a
dimension under 80% judged is shown without a figure, and the operator is told. The deck counts
the answers per question and model from every run the period pooled.

## MCP mapping

The Sentl tools by route. R reads, W writes. No route calls a write tool without the
operator's approval in that session.

| Tool | brief | design | setup | adopt | report | snapshot |
|---|---|---|---|---|---|---|
| `list-organizations` (R) | preflight | preflight | preflight | preflight | preflight | preflight |
| `get-organization-tool` (R) | | | credits, subscription | | | credits, subscription |
| `list-ai-models` (R) | | models and tariffs | ids still offered | | public names | models, tariffs, public names |
| `list-projects-tool` (R) | existing project for the subject | | | find the project | | existing project for the subject |
| `get-project-tool` (R) | | | bind, edits | read the project | detect edits | bind |
| `project-edit-link-tool` (R) | | | link for the operator | | | link to archive by hand |
| `estimate-run-tool` (R) | | | credit estimate | | | credit estimate before the go |
| `list-runs-tool` (R) | | | pending runs | runs available | new runs | follow the run |
| `get-run-results-tool` (R) | | | ingest pending runs | | ingest | ingest |
| `create-project-tool` (W) | | | new project, paused | | | a project of the earlier shape, paused, no schedule |
| `create-snapshot-tool` (W) | | | | | | one snapshot per project, with its rounds |
| `update-project-settings-tool` (W) | | | settings, activation on go | | | name, models or rounds that differ, or a pause |
| `save-project-questions-tool` (W) | | | dry run, then save | | | dry run, then save |
| `trigger-run-tool` (W) | | | first run on go | | | one run per snapshot, each on its own go, with `confirm: true` |
| `delete-snapshot-tool` (W) | | | | | | a snapshot the operator deletes, on go |

`brief` also uses Google autocomplete and, when present, the keyword-data source.

## History and comparison

### Matching responses to questions

`get-run-results-tool` identifies a response by the question's text and the dimension's
name, with no ids and no round number. The results of a run show the text asked when it ran
(A1). `ingest` matches each response against the version in force at the run's start; inside
a detection window it also tries the previous version. The run then takes the version of the
two that explains it: the one whose models and rounds are those of its responses, then the
one with fewer questions that the run asked and the version does not hold, or that the
version holds and the run never asked, so a run made before a question or a dimension was
added keeps the earlier version; the later one on a tie. A response that matches only the
other version's text is `version`. A tie leaves the rubric of the run's answers unknown for
every question whose criteria changed between the two versions, unless the run settles it. It
does when every answer to the question carries the rubric and instructions it was judged under
and they are one version's. It also does when the project read saved in the inbox
(`project-<Sentl id>.json`) says the question was last edited (`updated_at`) before the run
started and holds the later version's criteria: the run was then judged under the later version.
A question settled either way is recorded in `criteria_settled`; the others stay in
`criteria_unknown`, and `period` leaves them out of the run, so such a question's new baseline
starts from the first run known to be under the new criteria. `period` settles a run on file
again with the run's results and the project read the inbox holds then, without rewriting the
run's file, and names to the operator a question that no run of the period keeps. A run older than the first recorded version is matched
against that version alone, so a question reworded before it was recorded leaves that run's
answers to the earlier wording `unmatched`. Texts are compared after normalization: Unicode
NFKC, typographic quotes and apostrophes folded to plain ones, whitespace collapsed. A
response that matches nothing is kept as `unmatched`, excluded from every figure and listed
to the operator. This is why `validate` refuses duplicate texts in a dimension and duplicate
dimension names in a project.

### Responses saved by the assistant

The host saves a large response to a file, and the assistant copies the file to `inbox/`:
the results of a run of 39 answers came to about 250,000 characters, and Claude Code saved
them as complete JSON. A small response (`get-project-tool`, `list-runs-tool`,
`list-ai-models`) arrives inline, and reaches `inbox/` only by the assistant writing it out,
which can alter a character. Three rules contain it:

- matching uses the normalization above;
- `adopt` and `bind` refuse a saved project in which a question text or a dimension name of
  the project's latest completed run is not found, and the assistant saves it again; with
  no completed run the check is skipped and the operator is told. `bind` excepts a text that
  the latest recorded version holds and `study.json` rewords or drops on purpose;
- `payload` never sends a text that differs from the one in the latest saved
  `get-project-tool` response only by that normalization, so a transcription never rewords
  a question in Sentl.

### Responses from Sentl

`scripts/sentlmon/schema.py` states the fields, types and ranges the skill reads from each
tool's response. `adopt`, `detect`, `runs` and `ingest` check a saved response against it, and
`period` checks the saved `list-ai-models`, before anything is written. A field
that is missing, renamed, of another type or out of range is refused with exit 5, naming the
tool, the field, what was expected and what was found; the same change in many items is
listed once with their count. Fields the skill does not read, or only copies into the run
snapshot (`trigger`, `finished_at`, `error`, `sentiment`), are accepted with any value. A file
that holds another tool's response (its top-level key is that tool's), or that cannot be read,
is refused with exit 2: it is to be saved again.

| Tool | What the skill reads |
|---|---|
| `get-project-tool` | under `project`: `id`, `name`, `schedule_frequency` (text or null), `rounds` (1 or more), `is_active` (optional), `researcher_model_ids`; `dimensions` with `id`, `name`, `archived` (optional) and `questions`, each `id`, `question`, `label` (optional, text or null), `grading_rubric` (null, or an object whose keys are anchors from `1` to `5`, each a text or null: Sentl does not require every anchor), `additional_instructions` (optional, text or null), `updated_at` (optional, time or null) |
| `list-runs-tool` | `project_id`, `total` and `next_page` (optional); `runs`, each `id`, `status` (any text), `started_at` (null only on a run that is not completed), `expected` and `judged` (optional, a count or null) |
| `get-run-results-tool` | under `run`: `id`, `project_id`, `status` (a known status), `started_at`, `reputation_score` (1 to 5, or null); `responses`, each `id`, `model_id`, `dimension`, `question`, `answer` (text or null), `judge_score` (an integer from 1 to 5, or null), `sources` (a list, or null for none), each `url` and `title` (optional, text or null), `grading_rubric` and `additional_instructions` (optional, as on the project: what the answer was judged under), `judge_report` (optional, text or null). The results of a run not final yet are read for `id` and `status` only; those of a run ended with no results, for `id`, `status` and `started_at` (optional, time or null) |
| `list-ai-models` | under `researcher_models`: each model id with its public `name`, and `credits` (the tariff per call; optional here, required by `review`) |

Times are ISO 8601; a time written without a time zone is read as UTC. The nine statuses are
`completed` and `completed_with_warnings`, final; `failed` and `stalled`, final with no results to
fetch; and `queued`, `pending`, `researching`, `running` and `judging`, not final yet (A2). `runs`
lists each group apart and a status outside them as never seen, and fetches none of them; `ingest`
exits 3 on an open run and 5 on a status never seen, and records a run ended with no results in
`history/ended.json` (exit 0). A run the
listing shows under the 90% floor by `expected` and `judged` is left out before its results are
read and listed to the operator; a listing without those fields leaves it to the results. A
refusal carries `error.code` and a message, which the playbooks tell the operator as they came, and
a saved error is refused with exit 2. The read tools' codes are `internal`, called once more and
then recorded as unavailable (`get-run-results-tool`) or stopping the route (any other tool);
`not_found`, which stops and names the id; and `invalid_argument`, which stops because the skill
needs an update. The write tools also refuse with `project_limit_reached` and its `limit` and
`active`, and stop the route. Any other unexpected error in
`monitor.py` exits 6 with a one-line message; `--debug`, before or after the command, or
`SENTL_MONITOR_DEBUG=1`, prints the traceback. Ctrl-C exits 130 with one line. `runs` lists the
runs not final yet, ended with no results or of a status never seen among the runs of the report's
window and those with no start time, so a run left open long ago is not reported at every report.

### Periods

A period is a calendar bucket: the ISO week from Monday, the month or the quarter, as `study.json`
sets `bucket`, a month when it sets none. A bucket starts and ends at UTC midnight. The period of a
report dated `D` is the latest bucket complete by the end of `D`: on 10 March, February; on 31
March, March. `report_every` says how often a report is written and `bucket` what it covers. With
weekly reports on monthly buckets, a report inside a month whose bucket the previous report covers
builds nothing: `period` exits 2 naming the next bucket's last day, `runs` fetches nothing, and
`pending` records `nothing_new`. With a weekly Sentl schedule and monthly buckets, a period pools
four or five runs. Pooling gives each question–model pair several answers, which a single run with
one round cannot.

The first report covers the runs started in its bucket. When the project has earlier runs (an
adopted project), the first report also rebuilds the four buckets before that one from them
(`period.REBUILT`), one period per bucket, dated the bucket's last day, written to `history/periods/`
with `"rebuilt": true` and given no report of their own. The first report's record then compares
its bucket with the bucket before, as a later report's does. Runs Sentl cannot return are left out of a rebuilt period
and listed; so are runs under the run floor; a bucket with no run left gets no period. With no
earlier run, `period` tells the operator there is no earlier period and the material says this
period is the first measurement. Building the first period again replaces the rebuilt periods.

A later report covers, for each project, the completed runs started in its bucket after the last
run of the previous report. That run falls before the bucket unless the previous period was built
by 0.14.0 or earlier, or was the snapshot the study follows. Its `previous` is the latest of the earlier reports in
`history/reports.json` and the rebuilt periods: the design changes and cited domains are set against it. When the
snapshot a study follows ran in the bucket of the first report, the bucket before holds none of its runs, and that
report's record has no common cell. A period file
written by 0.14.0 or earlier has no `bucket`: its bucket is the latest complete by its date.

### The record

Every period built from runs, a rebuilt one included, holds `bucket` (`size`, `start`, `end`, the
end left out) and `record`: per project it measures, the comparison of its bucket with the bucket
before, on the cells both hold.

- A cell is an exact model id, a question key and the criteria the answers were judged under: the
  `criteria_hash` of the version `judged_under` gives for the run, or of `study.json` for a
  version that records none. A replaced project carried on (`continue`) puts its runs in its
  successor's cells, under the successor's keys and its own criteria.
- `bucket.cells` and `before.cells` are the cell tables of the two buckets: per cell, one row per
  run, its rounds pooled, with the `answers` given, the answers `judged` and their `mean`, the
  answers naming the subject (`present`) and those scored 4 or 5 (`favourable`), and, on a
  question with fact terms, the answers `stating` a term and those stating a current one
  (`current`, alone or beside an outdated one). A mixed answer (§Namesakes) counts in every one of
  them as the weighing assigns it, the subject's, exactly as in the period's own cells, so the
  record and the deck's bars give one presence for a bucket. In a study recording namesakes each
  row also counts its `mixed` answers, which no figure reads: the period's `mixed.before` is
  their sum.
- `before` also holds `period`, the date of the earlier period file of that bucket (null when
  there is none), and `read`: `runs` when its cells were counted from the bucket's runs in
  `history/runs/` under the rules of the version running, or `period file` when they were read
  from that file's `record`. A project's bucket before is counted from its runs whenever every run
  the earlier period file lists for it is in `history/runs/`; a period built in the same
  invocation is used as built. Only when some of those runs are missing, as after a slim pack that
  kept the period file but not the runs, are the file's cells read, counted under the rules of the
  version that wrote it (dated facts, `former` phrases and mixed answers came later), and
  `period` prints one `Bucket before of K read from the period file of D` line per project. A project
  whose replacement was answered otherwise since that file was built is counted from its runs.
- `common` lists the cells both tables hold.
- `figures` gives each bucket's figure on the common cells with fixed weights, at `project`
  level, per key under `dimensions` and per key under `questions`: the mean over the cells of
  each cell's value pooled over its runs. A cell's `mean` is its judged answers' mean score,
  `presence` the share of its answers naming the subject, `favourable` the share of its judged
  answers scored 4 or 5, and `current` the share of its answers stating a term that state a
  current one. Each metric holds `before`, `now`, `delta` and `cells`, the cells valued in both
  buckets; a metric with no such cell is left out.
- With no common cell, `figures` is null and `statement` says there is no delta.
- `headlines` holds the labelled headlines (§What counts as a change): under `project` the `mean`, `presence`,
  `favourable` and, on a project with fact terms, `current`; under `dimensions` each dimension's `mean`. Each holds
  `before` and `now` (the mean of each bucket's run values), `effect`, `low` and `high` (the 95% interval), `p`, `q`
  (the Benjamini–Hochberg adjusted p-value), `provisional`, `runs` (per bucket) and `label`. `low`, `high`, `p`, `q` and
  `label` are null on a provisional headline. `headlines` is null with no common cell.
- `screen` ranks, per metric, the common cells by the absolute difference of their run values, each with its
  `before`, `now`, `effect`, interval and `runs`, and no label.

`period` prints one `Record of K` line per project for the operator, naming the headlines labelled changed or saying
the record is provisional. The deck's slide of what changed reads `series`, `figures` and `headlines`.

### Replaced projects

A study may move to new Sentl projects that ask the same questions of newer assistants, the old
ones archived. Pooled with no choice, a period would count the same questions twice: every topic
drawn twice, the cover counting both sets. The operator answers, per pair of projects, with
`monitor.py replace --project OLD --by NEW --series exclude|continue|apart [--date D]`; the skill
never answers, and `--series` has no default. `D` is written YYYY-MM-DD and defaults to the local
day, as `period` takes it. The answer is recorded on OLD in `study.json` (`replaced`, or `apart`)
and, for `exclude` and `continue`, in `sentl.json` (`replaced`); calling `replace` again changes it
and says what changed. `replace` refuses a project replacing itself, a project not yet in
`sentl.json`, a successor that is itself replaced, a second `continue` over a project that already
carries on another's series, and a second `continue` into a successor another project already
continues into (`exclude` of several projects into one successor is allowed).

- `apart`: NEW replaces nothing; both are separate series, each with its own rows, and `period`
  stops asking about the pair.

- `exclude`: every period dated on or after `D` leaves OLD out, with its last runs; the rebuilt
  periods dated before `D` keep it. `runs --project OLD` for such a date prints
  `Fetch: none`, `pending` reads no listing of it, and `pack` holds only its runs read by the
  latest report when that report is dated on or after `D`. Its runs and versions stay in
  `history/`.
- `continue`: every period built while the choice is recorded reads OLD's runs as NEW's. Each
  period matches OLD's questions against the layouts it reads, OLD's and NEW's latest versions
  among its runs (the first version of a project with no run in it): an OLD question takes the key
  of NEW's measured question worded the same (`match_key`: whitespace, case and quotes aside) in
  the run as read (`folded_from` marks it), and, where that text is asked more than once in either
  layout, the key of the one under the topic of the same name. One question is matched to one
  question. Each OLD dimension whose name matches NEW's is NEW's. The period's layout is NEW's,
  with OLD's unmatched questions added under NEW's dimension of the same name or in their own
  dimension; `period` names them, and tells the operator of a text the topic does not settle. A
  matched question OLD's runs answered under other criteria than NEW's in the period's layout, as
  the versions record them (`judged_under`; the rubric in `study.json` for a version that records
  none), has OLD's answers to it left out, as `latest_criteria` leaves out a project's own runs
  judged under earlier criteria, and `period` tells the operator. A matched question holds the
  facts of both projects (`common.studied`), OLD's first; a fact both record, the same `fact` text,
  is NEW's record. When each records a fact the other lacks, OLD's holds up to the day before the replacement date and
  NEW's from that date, each within its own days, so a run is read against the fact of its own project's time and no
  fact is removed from `study.json`. The period lists the pairing in `continued`. Where the assistants of OLD's runs
  and NEW's differ and this period, or the one it is compared with, holds OLD's runs, the deck's
  method slide says from which date the questions are put to which assistants and to which before,
  and the quick deck says it in its method line; the sentence ends by saying the answers are
  counted together, or, when only the compared period holds OLD's runs, that the earlier figures
  come from the answers before.

Two projects of the study where more than half of one's measured questions are worded as the
other's (`replace.looks_replaced`, either way) form a pair the operator answers for. The pair is
answered once either is recorded as replaced, by the other or by a third project, or the two are
`apart`, in either direction (`replace.unanswered`). `adopt` prints, for every unanswered pair the
new project forms, the questions worded the same, the three answers and the command, the project
already in the study named first. `period` refuses (exit 2) a study holding an unanswered pair,
with the same lines, whatever the two projects' runs, dates or state in Sentl, and when neither
has a run in the period; a snapshot skips the check. A study
adopted before 0.14.0 holding such a pair, two projects for different audiences asking the same
questions, stops once, until the operator answers `apart`. With `same_audience`, rows of two
projects sharing a topic's name or a question's text carry the project's name.

The record stays per project key. A period built under another answer than the one the study
records now for its date (`replace.changed_since` reads its `replacements`) holds another series
for the replaced project, and for its successor where `continue` is the answer then or now, since
only `continue` puts the replaced project's answers in the successor's block: `period` sets neither
their design nor their cited domains against it and says so, the record reads that bucket again from its runs under the
answer recorded now, and the method slide does not take the assistants of that period for them.
Between no answer, or `apart`, and `exclude`, the successor's block is the same and is set against it. The rebuilt
periods of a first report are built again under the answer recorded. `setup` does not read `replaced`.

### Comparability

| Change between the two buckets | Headlines | The material notes |
|---|---|---|
| none | on every cell | — |
| question reworded, same key | on its cells | the question was reworded on that date |
| question with a new intent, or added in Sentl (new key) | its cells are in one bucket only and left out | the question replaced an earlier one |
| rubric or judge instructions changed | its cells change criteria and are left out | the criteria were updated on that date |
| researcher model added, removed or given a new id | on the exact model ids both buckets hold | which assistants changed |
| rounds changed | on every cell, each run's rounds pooled first | — |
| dimension added | none for it | the dimension is new |
| dimension archived | none for it | the dimension is no longer measured |

A period that contains two versions of a question with a criteria change uses the runs of
the latest version only.

A headline is computed on the cells both buckets hold, each weighing the same in both, so a model added or a question
restarted changes neither side. A run with no version counts as judged under the first recorded version. A dimension
with no common cell has no headline; the design line of a dimension the period before never asked says it is new. New
and lost domains are counted on the questions asked in both periods and the models present in both.

### What counts as a change

- **The run is the unit.** A run's value of a metric is the mean, over the common cells it answered, of each cell's
  value in that run, its rounds pooled first: the mean score (`mean`), the share of its answers naming the subject
  (`presence`), the share of its judged answers scored 4 or 5 (`favourable`), and the share of its answers stating a
  term that state a current one (`current`). Each common cell weighs the same in every run.
- **Difference and interval.** A headline's `effect` is the mean of the bucket's run values less the mean of the bucket
  before's. `low` and `high` bound its Welch 95% interval, with Welch–Satterthwaite degrees of freedom and a t quantile
  from a table in the code (1 to 30, 40, 60, 120 and infinity degrees of freedom, interpolated linearly in their
  inverse); `p` is the two-sided Welch p-value.
- **Provisional.** A bucket of 3 runs or fewer, on either side, makes the headline provisional: both figures and the
  difference, with no interval and no label.
- **Label.** `margins` in `study.json` sets the margin of the mean and of a share, `{"mean": 0.3, "share": 0.10}` when
  left out; `validate` refuses a value that is not a positive number. A headline is `changed` when its whole interval
  lies beyond the margin on one side and the Benjamini–Hochberg procedure at a false discovery rate of 0.10 holds it
  (`q` at 0.10 or below), `stable` when its whole interval lies within the margin, and `cannot tell` otherwise, a
  headline beyond the margin that the procedure does not hold included. The procedure runs over the period's family:
  each project's mean, presence, favourable share and, where its facts have terms, current share, and each dimension's
  mean.
- **Screen.** The common cells are ranked by the absolute difference of their run values, each with its interval and
  run counts, and none is labelled. The material lists the five largest of each metric among the cells that moved.
- **Trend words.** `check` refuses "rose", "fell", "improved", "worsened" and their Italian equivalents in the title or
  the reading of a project's row on the slide of what changed unless one of that project's headlines is labelled
  changed. A word inside a clause of cannot tell ("cannot tell whether it rose") is not read as one.
- **State words.** A title of a slide of what changed that gives a figure (a percentage, a decimal, a count of x of y)
  says what the comparison shows for it in a word of its label (`STATES` in `deck.py`, per label and per language:
  "rose", "held", "cannot tell", "provisional" and their Italian equivalents), and no text of that slide holds a word of
  a state the label is not. A word of cannot tell fits a provisional figure too.
- **Sources.** Per dimension, a domain is new when at least two answers cite it in this
  period and none did in the period before; lost in the opposite case. Domains are compared
  rather than URLs, because pages change address. Owned domains and their subdomains are
  marked. The new and the lost are each listed five per list across all dimensions and
  projects: the five cited by most answers, ties broken by domain name.
- **Instability.** A pair whose answers in one period differ by two points or more is
  unstable. Its figure is reported with that note; it says where the assistants have no
  settled answer.

### Insights

The figures that explain a mean, each computed by `period` and printed in the material, which
the deck's writer reads.

- **Fact currency.** An answer states a term when the term, folded like an alias, appears on
  word boundaries and not inside a longer number ("10 €" is not in "12,10 €", "£2" not in
  "£2.10"); a space between a number and a currency sign is optional on both sides. A phone
  number or another code, six digits or more with only spaces, dots, dashes, slashes or brackets
  between them, is matched on its digits: "800 123 456" is stated by "800123456" and
  "800-123-456", never by a longer number. Answers are counted as stating a current term only, an outdated term only,
  both, or neither; the current share is the answers stating a current term out of those
  stating any.
- **The fact of a run's day.** Each run is read against the facts of the question that held on the day it started, in
  UTC (`valid_from`, `valid_to`): in a bucket a fact starts inside, the runs before its `valid_from` are read against
  the fact before it, so each bucket's share is measured against what was true on its runs' days. The scope's
  `facts.held` lists each fact read, with its days and its runs, when one has days; the material prints it.
- **An old term stated as past.** An outdated term stated only in sentences that also hold a phrase marking it as past
  counts as stating the current fact: "Mark Ross has left the company", "l'ex direttore Mario Rossi", "fino a settembre
  2026 costava 1,90 €". The phrases are those of the market's language (`i18n.FORMER`; every language's when it has
  none) and the fact's `former`. A plain past tense ("costava 1,90 €") is not one, since an answer uses it for a
  figure it still gives. Sentences are split as for namesakes.
- **Sources behind a fact or a score.** Four groups of a question's answers: those stating
  only an outdated term, those stating a current one, those scored 1–2 and those scored 4–5.
  Each group lists the five domains cited by most of its answers, ties broken by domain name,
  each with its count and share in the group and in the opposite group (outdated against
  current, 1–2 against 4–5). A share is out of the group's answers citing at least one source.
  A pair of groups is listed only when both groups have an answer citing a source; otherwise
  neither list of the pair is.
- **Readings.** The rounds of a question–model pair in one run that cite the same ordered list
  of pages are one reading. A page is its host and path without query or fragment; a grounding
  redirect, whose URL differs on every call, is the domain its title names. An answer citing
  nothing is a reading of its own.
- **Episodes.** For a question's mean and its current share, run by run: a value outside the
  range of the runs before it, in this period and the previous one and at least five of them,
  for three runs or more in a row on the same side. The values are computed on the
  assistants every run of the series has, and an earlier run judged under other criteria for
  the question (§Comparability) is left out. The range is the one before the first of those
  runs; the episode closes at the first value back inside it, or ends as a switch when the
  value jumps to the other side. A first period with no previous one reads its own earlier
  runs. The close date is the first run back inside the range; it says nothing about the
  runs after it: the later runs of the period that lie on a closed episode's side of its
  range are listed with it, so a report does not describe the measure as outside the range
  only during the episode.
- **Presence by run.** For a question whose text does not name the subject, the answers naming
  it in each run.
- **Missing evidence.** A phrase list per market language (`i18n.MISSING_EVIDENCE`) finds the
  answers in which the assistant says it found no source of the kind asked for. Each phrase is
  anchored on the assistant's own search (the first person, "the provided results", evidence
  not available or limited as such), so product sentences such as "limited integrations" do
  not match; a phrase in a sentence whose subject is a third party (`i18n.THIRD_PERSON`:
  users, customers, utenti, clienti) does not count. Per question–model pair: the answers found, and the mean with
  and without them.
- **Who wrote the sources.** Each cited domain is owned, a foil's (subdomains included) or a
  third party's. Per cell: the answers citing each kind out of those citing any source, and
  the foil pages cited most.
- **Presence changes.** For a project whose presence headline is labelled changed, per question where the presence of
  a common cell moved, the domains cited by the answers naming the subject in this period and by no answer to the
  question in the period before, and the reverse, on the models of its common cells; the five cited by most answers in
  each list, ties broken by domain name.

### Namesakes

An answer to a question naming the subject is about a namesake when the marks of a namesake in its text, and the
pages it cites inline, outweigh the subject's: a namesake's marks are its places, products and listings, its domains
written in the text and the inline citations of its pages; the subject's are its places, the aliases no namesake's label
holds, its domains in the text and inline citations of its own pages. On a tie the cited sources decide, and the
namesake needs more of its pages among them than the subject has; an answer whose text holds no namesake mark is about
the subject whatever it cites, so an answer that names a namesake only to tell it apart, beside the subject's own places
and site, stays with the subject. The rule is `Reader.namesake` in `period.py`; it runs on answers to questions naming the
subject only, and the questions naming no subject (reach) are left as they are.

Before that weighing, an answer is mixed (`Reader.mixed`) when its text names the subject by an alias no namesake's
label holds and bears at least one mark of a namesake, each read as above: an answer whose only subject marks are its
places or its site is weighed as before. A mixed answer is about no namesake. The namesake figures leave it out; every
other figure, the record's cells and the period's own cells alike, counts it as the weighing assigns it, the subject's,
so one bucket has one presence. `period` lists each mixed answer for the operator, and the deck shows none of it.

### Coverage

A run with fewer than 90% of its expected answers judged is left out of the period and
listed to the operator. In a snapshot it is left out only when another run of the same snapshot
meets the floor; when none does, every run of the snapshot is pooled. A response with no answer
is not judged and counts against it. A dimension whose judged answers in the period are under 80% of the expected ones shows its
answers without a figure, with one line saying how many were judged. A missing figure is
never a zero.

A dimension's figure is the mean of its judged answers. A project's figure is the mean of
its dimension figures, the way Sentl computes a run's score, so the report and the Sentl
web panel show the same number for a run. Sentl's run score is recorded in the run snapshot
beside the figure computed for that run; when the two differ by more than 0.05, the
operator is told.

## The deck

`report/DECK.md` turns one period into one slide deck, the only thing a client reads. The reader is the client's marketing manager: they know the market and the
competitors, and have never seen the questions, the ratings or the project names. The code decides the slides from the
period and its `record`, and the writer cannot add, drop or reorder one (DEVPLAN M52). They run (`_order`): cover, what this
report shows, the summary, one slide of what changed per project whose two buckets share a cell (`drawn_changes`), the
evidence block by block, the sources, the actions proposed the last time, the suggested actions, then an appendix of the
method and the list of questions, each of its pages marked as such (DEVPLAN M38: an executive reading the decks asked for a
summary after the opening and the actions at the end). A project whose buckets share no cell gets no slide of what
changed: the opening says in one sentence that the assistants or the questions differ (`_uncompared`), and `check`
refuses a `changed.<key>` for it. The first three must be enough to decide. The second gives
the two or three questions the report answers, in the reader's words, each with real questions; the summary answers them
in the same order, each group with its figure (`_headlines`: the markets of a project add up, projects of different
audiences keep a figure each) and the writer's sentence on what lies behind it, then the first action's what and the
slide of all the actions. Every evidence slide opens with the group it belongs to. Slide 2 alone prints each group's
question: the slides after it name the group in a few words (`_group`).

**The second edition.** The slide of what changed reads each project's `record`: the chart of `series`, and a table of
the project's headlines, each with both figures and its label (changed, stable, cannot tell), or "provisional: 3 runs or
fewer". The figures file gives each bucket's runs on the cells both hold (`runs compared: October 2026: 1 run; November
2026: 3 runs`), the count a provisional label rests on; a count of runs in that slide's text must be one of them
(`RUN_COUNT`), and `check` (`_state_problems`) refuses a title that gives figures with no word of their label (State
words, above). A deck that follows a final deck also prints each earlier action, its `read_next` and the writer's `earlier.now`.
`check` refuses a missing part, a `now` with no figure and a stated cause, since the deck does not know whether the client
acted.

**Findings.** Each slide of what changed (`changed.<key>`) and each evidence slide holds one finding in three fields,
which the slide prints as one paragraph (`_read`): `observed`, what the answers do, its figures held to the slide as any
text; `trend`, the label `record` gives the figure `observed` names, or empty; and `explanation`, empty or which cited
sites entered or left the sources between the two buckets (`period["cited"]`, from `since.py`). `check`
(`_finding_problems`) refuses a trend that is not one of `changed`, `stable`, `cannot tell` or `provisional`, a trend
other than the label of the figure named (matched by the figures the text cites, else any label of the slide's headlines
or of the topics an evidence slide draws), a word saying a figure rose or fell unless the trend is `changed`, a causal
word in the explanation (`CAUSAL`, per language), and an explanation naming no site or a site that neither entered nor
left. The trend is not printed: the table beside it prints the label. A `deck.json` written before M52 holds `read`; it
renders as `observed` and `check` reads it as M49 did, with a trend word allowed where any headline of the project is
labelled changed. `deck` run again moves `read` into `observed` with an empty trend and explanation (`migrated`).

**A provisional bucket.** A project whose bucket pools `labels.PROVISIONAL_RUNS` runs or fewer is provisional (a
snapshot has no bucket and never is): one answer more or less reorders its questions, assistants and competitors. The
deck then draws no position on the line under the first presence chart and lists the competitors in the study's order
with their counts (`_counted`), the figures file gives no position and says the bucket is provisional, the check of the
worst question shown (`_worst_shown`) does not apply, and `check` (`_ranked`, `rank_words`) refuses a ranking word
(weakest, strongest, best, worst, first, last, leads, trails, and the Italian ones) outside a quotation in the summary,
the slides of what changed and the evidence slides of that project. The quick deck does the same on its rows and
summary.
A snapshot's deck has no second edition: its period pools the runs of the snapshot, those an earlier deck read
included, so a deck built again after more runs replaces the earlier one.

**Who writes what.** `deck.py` draws everything that is a figure: cards, charts, tables, sources, the method table,
every label (`DECK` in `i18n.py`), the list of questions. The writer fills only text, in `reports/<date>.deck.json`. A weaker model can then
write a weak sentence, but not a wrong chart or a broken page.

**Blocks.** A block comes from the type of a question, never from the name of a project, so every study shape fits:
a question naming no subject is `reach`, unless the subject is a category or a method; any other is `description`.
`facts` is a second reading of questions already placed: a `description` question with recorded facts always shows there,
and a `reach` question when an answer states the fact. The question also counts in its own block, because a topic reading
9 of 9 beside its own question reading 3 of 9 flatters the topic. `moved` in the deck's text sends to `description` a
question that names no subject and scores a position in a debate.

**Figures.** Reach: named in x answers of y, beside the answers naming each competitor and the subject's position among
the names monitored. A figure alone misleads: 72 of 120 reads as weak and can be second of ten. A competitor the question
itself names does not count on that question, because an assistant repeating a name it was given says nothing of who it
finds. Description: favourable answers (a score of 4 or 5), x of y, drawn with the neutral and unfavourable parts; the deck
draws no mean and never says "score", since a score means nothing to a reader who has not seen its criteria. When the
period told answers about a namesake apart (§Namesakes), the favourable, neutral and unfavourable parts count the answers
about the subject, and those about a namesake are a fourth part with its count and the namesake's label; y stays all the
answers, so the parts still add to it. `check` accepts those counts, and the figures file lists the questions with such
answers and the sentence of each that names the namesake. Facts: answers
stating today's figure, x of y, one row per fact however many questions bring it out, with the fact's source and date, and the
pages cited by the answers with an old figure and hardly ever by those with today's, by who wrote them: a site usually feeds
both kinds of answer, so a site's count says nothing about where an old figure comes from. The facts chart draws no rating,
and its slide may cite none: an answer stating today's figure was drawn as neutral or unfavourable by a criterion the reader
never sees. Under a facts excerpt the slide prints which figure that answer states (today's, today's and an old one, only an
old one, none), classified with the fact's terms as the chart counts it. A
block's figure is one per project unless `same_audience` says otherwise: a count across audiences says nothing.
Under `same_audience`, a row whose topic name or question text another project's row shares carries its project's name
under the label, so no two rows read the same.
With `by_market`, the line under the first presence chart (`_ranking`) gives one position per topic of `reach`: a position over a home city where the subject
leads and a country where it is absent averages two markets. The writer sets it, because the code cannot tell a topic that
is a market from one that is a theme; the figures file gives each topic's position and suggests the setting when there are
several topics and competitors. When every question has fewer than `FEW_ANSWERS` answers, one answer reverses an order, so
that line names the assistants that name the subject in place of a position and slide 2 says the deck reads whether the
subject is named; on any deck `check` refuses a comparison or a position resting on a difference of one answer. The
presence chart adds a column for the answers naming the subject by a former name alone when a row has any. A block holds
up to `MAX_BLOCK_SLIDES` evidence slides, one more above `MANY_TOPICS` topics, and the deck's ceiling grows by that slide,
so no title has to list most of a block's topics. A block of one
project prints no project name over its figure: on a snapshot that name is the Sentl project's, an ISO date included. Sources count
over all the block's answers, so one base serves the whole deck.

**The text.** `check` runs on `reports/<date>.deck.json`. It reads the structure (who asks, the question and one real
question per block, one answer per block, one to five actions (fewer than three when the evidence slides allow fewer), each with a class, a block, an evidence slide and a reason
carrying a figure, and `found.block`, the block the found title is about, which the first action must share: two readers
asked why the first action was about one topic when the title spoke of another), the length of each text against what its slide holds (`LIMITS`) and in words (`WORD_LIMITS`: a title 20, a found answer and a read 25, an action's what and why 20 each), each content slide at 230 words at most (`SLIDE_WORDS`, the code's words included, the footer, the cover and the list of questions left out) the writer's texts on the summary (its title, the found answers and the first action's what) at 70 together (`SUMMARY_WORDS`: the labels and figures the code draws there grow with the projects, about 50 words for three groups and near 80 for two projects in two blocks, so they are not counted, and the room is what three groups left of the 120 words that counted them; the estimate of the slide's height keeps it on its page), a figure said more than twice on the summary, a found answer giving the figure the summary draws beside it or what it leaves of its total, each excerpt against the answers of its
own question and assistant, the figures against the period and the figures the deck draws, and the leaks below.
A count in the period's figures may still be the wrong one, so a count beside a name is held to that name: a site or a page on
the period, a block, a slide's questions, a topic or one question, for one assistant when the sentence says so; a competitor on
its figures, rows and questions. Such a count needs no place in the period's figures, and the refusal prints the counts the name
has, so that any writer can correct it. A site's count beside a page is refused, and a count beside a site needs its base,
except after the site said to be cited most ("by 25 answers"), where it must be one of that site's counts. A
grounding redirect hides the page, so a page's count is a range. A site said to be cited most comes first, alone, among the sites
the sentence speaks of. A bare name ties a count only through brackets or a page, because "citare" also means naming in the text.
What a count of a word in the answers says, and a count written in words, stay with the reader and the audit.
A count in a slide's text on as many answers as a row its chart draws must be one that chart draws: "all 14" beside a row
drawn at 8 of 14 was accepted because 14 of 14 was a figure elsewhere in the period. A facts row counts the answers stating
any fact of its question that held on their runs' days, so a question holding two facts on one of those days is refused:
the row could be drawn as carried on a claim no answer states. Two facts whose days do not overlap pass, and the row
names each fact that held on its answers' days.
It keeps the reader in mind where a rule can: a figure over a chart must be on that chart; a title holds at most two figures;
the first slides repeat a figure at most twice; a presence figure comes with a competitor, and a subject among the first two
is not played down; words of the study, project names and a topic as the subject of a sentence are refused; "none" and "all"
pass only beside the count that says so. It keeps an action answerable: its reason is on its own slide and rests on more than one
answer, since one answer in a hundred can come from a document years old, it names a site cited by at least five answers, and one in twenty, on that slide's questions, it does not dictate what the study does not record, and one action at
least is on the subject's own pages, since those are the only ones the reader controls. The sources slide prints beside each site the answers citing it and, beside a site an action names on the questions without the name, how many of them name the subject: the reason for acting
on a site is that count, and a sentence on what the site publishes was a guess the audit kept finding false. The slide
also says which sites the actions are about, each with the number of every action naming it ("avenello.example (azioni 1
e 3)": a site keeping its first action's number alone read as concerning that action only, M39 T17), and groups the review
sites (`REVIEW_SITES`, read from the site's name) on one line with the answers citing any of them. It asks nobody why a
site has no action: a rule asking that made writers explain, site by site, sites the reader was never going to act on.
The column of answers citing competitors' pages, and its count in the figures file, stand only when a foil in
`study.json` carries `domains`: without them no cited site can be told a competitor's, and the column printed "0 of 120" beside a
competitor's site listed among the other sites (M39 T17). `deck` names the foils without domains, whose sites count
among the third parties.
The deck prints beside an action on a third
party how many answers cite the site, and on the action's slide the page they cite most, because a reader asked to write to a
site needs to know why that site and about which page. The figures file lists the other pages cited most, so the writer can
name a page and not guess what a site covers. An action on a third party also carries `pages`, the record of the page once opened:
the providers it lists, or the wrong figure it shows. Many pages the assistants cite are a seller's own catalogue, where nobody else
gets listed, and only opening them tells: a rule asking the writer to open them was ignored, so `check` requires the record, refuses
a page listing fewer than two others, and the deck prints it. A correction needs a page read to show the wrong figure, on the
subject's own site too: answers with an old figure cite pages that hold no figure at all. The deck prints the actions in the
writer's order, which ranks them by the answers and the part of the reader's purpose each moves, and marks each, from the
domains its `what` names, as work on the subject's own pages or a request to a third party: sorting the own pages first had
put the largest gap of one study, 0 answers of 18, third. The labels the code draws say what their numbers count: the sources
slide is headed by how many answers cite each source; a note under its table says that an answer can cite more than one kind
of source when its columns overlap, since they then add up past the answers citing; a cell under a count of answers with
nothing to count prints 0, never a word. The cover's total names the answers to the questions without the subject's name
and to those about it, which the next slide counts apart. A name close to the subject's on the chart of names says how many
answers it has more or fewer. Beside an action, a site's count takes the base of the action's reason when that reason gives
the site a count on one row of its slide, and names the row; otherwise it counts the slide's questions. A third party's site
whose name is the subject's or an alias, and which `study.json` does not own, is labelled as another organisation of that
name. The method table says how many times each project's questions were asked in the period, beside how often they are
scheduled; a snapshot's row says it has no schedule. Slide 2 gives each block's question, its count and one question asked, then says once how the questions are
asked and to which assistants (each question asked once when every project ran once, one round) and, only when the
description or facts block draws it, how an answer is rated (favourable, neutral, unfavourable); the method slide does not
repeat it. A competitor's count leaving out the questions that name it is said on the method slide, as is the fact that
the questions about the subject were not asked about the competitors; the line under the first presence chart gives the
answers naming each name, the subject's position and the names it could swap with. Evidence slides drawing their questions
number them, and an excerpt of one is captioned with its number; the action under them prints its what and its page, and the
count of the site it names stands once, on the actions slide, unless its reason already gives it. The summary draws no
chart: a row per group with its label, its figure in large type and its sentence, the row of a deck with one block larger. A
block drawing a figure per project puts each project's name on a line of its own above its figure, under a caption without
the subject, which the row's label gives; the summary then draws its rows tighter and its figures column at the width of
those captions (M39 T16: beside its figure a project's name wrapped, and a row of two figures stood 212 px tall beside a
found answer of 57). A slide drawing one row holds up to three excerpts, each
from a different assistant; any other slide holds two. A question with fewer than three answers counts in its topic and in the list of
questions, and draws no row and no excerpt: one answer of two is no finding. The description question with the most unfavourable answers
is drawn as a row of its own on an evidence slide, with an excerpt of one of those answers on that slide, and the excerpts
come from more than one assistant: a deck quoting only the good answers hides what the reader has to fix, and a question on
public controversies, 12 of its 18 answers unfavourable, folded into its topic with no excerpt, read as a topic with nothing
to say. An amount
in a sentence is a recorded fact or stands in an excerpt of its slide, and a doubt comes from an answer not rated favourable, or the
rating printed beside it contradicts it. An
excerpt that starts or ends inside a sentence needs a `[…]`, because a part of a sentence can say what the sentence does not; a sentence starts after a stop, a list marker or a Markdown rule (`---`). Passing records the deck in `history/reports.json` as `deck` in the entry of its date, written again from the period the deck read, beside the `file` of a long report an earlier version wrote while that report is in the folder.

**Leaks, excerpts and numbers.** Question keys, model ids and file names are distinctive strings and are refused anywhere
in the deck's text. A Sentl id of the study is an integer that looks like a count, so it is refused only where a word names
it (`run`, `id`, `#`, and the words for project, question and dimension in the deck's language); dimension and project
keys are ordinary words and are not checked. A credit figure is a number next to the word for credit. An excerpt may skip
text with `[…]`; each piece, after the normalization of §Matching (dashes folded to a hyphen as well) and with Markdown
emphasis and citation markers such as `[1]` dropped, must be found in one answer, in order, and a failure says where the
excerpt stops matching its closest answer. A decimal uses the language's separator (a point in English, a comma in
Italian) and has one decimal; a percentage is whole. Text inside «» that quotes a question, a fact term of the study or an
answer, and the assistants' public names (which can carry a version number), are not read as figures.

**The reader's test.** `check` knows whether a sentence is allowed, never whether it is understood. The playbook ends with a
fresh reader who sees only the PDF's text and must say, from the first four slides, what was done, what the numbers count,
whether the main result is good and against whom, and what to do first and why. A deck that fails is rewritten, not handed over.

**Reading a page.** `monitor.py page` (`livepage.py`) parses a page's HTML and prints its text, with attributes such as tooltips, closed
answers, title and description. A web tool returns what a reader sees at first, and two actions asked for what the page held in a
tooltip and in a closed FAQ. It uses no browser on purpose: chromium needs its sandbox to open a third party's page, and a machine
without one would run the site's scripts unprotected, while the HTML already holds what was missed. Only http and https pass,
since the addresses come from what assistants cite. A page built entirely by scripts is refused and left to the web tool.

**The audit.** A reader finds what is not understood, never what is false: a title generalising past a row of its own chart reads
well and passes `check`, since no pattern tells a true sentence from a false one. So the playbook ends with a second fresh agent,
given the deck's text, the figures, the study and a search over the answers, who reports only what is false, overstated or left
out. It can run alone on a deck that passes, so a fault found late costs one sentence and not a new deck. The same writer that wrote a sentence audits it
less well than a stronger model does, so `history/deck/D.audit.md` lets the operator run the audit elsewhere and hand the writer the report.

**The pages.** 13.333 x 7.5 inches. A slide has a minimum height and no fixed one, so too much text runs onto a new
page, the page count differs from the slide count, and `pdf` refuses it and names the slide. That came after `check`
had passed, so `check` also estimates each slide's height (`fit.py`): it parses the slide's HTML, applies the deck's style
sheet over the browser's own rules, and lays the boxes out as the browser does (blocks with collapsed margins, flex rows
and columns, grids, tables with fixed and automatic column widths, balanced columns), wrapping text in Arial's advance
widths, which Liberation Sans and Helvetica share. A box's padding and border count beside its width: a fixed table's
cell and a growing flex item take them before the room left is shared. A line breaks at a space and where Chrome breaks
between two characters (after a hyphen or a dash before a letter, on both sides of an em dash and of an inline block),
never inside a minus sign's number. Line heights are read as a theme may set them: a number, a length, a percentage, `em`,
`rem` or `normal`, which is Liberation Sans's ascent, descent and gap; a value the estimate cannot read (`var()`,
`calc()`) leaves the inherited one standing. On the test fixture's slides and on trial decks it lands within half a pixel
of Chrome printing in Liberation Sans; a browser window with a scrollbar lays the page out 15 px narrower than it prints,
so it is read at 1280 px without one. A slide over 720 px is refused with the texts the writer can shorten; the lists of questions are flowed by the code and left out, and a summary still over its page with each of the writer's texts cut to
one word is the code's to fix: "the figures the code draws on slide 3 run over the page by themselves: report it". Inter, SF and Segoe UI come first in the font stack
and are wider, so a host that has them can still run over: `pdf` does not run the estimate, and its page count is
the final word. The theme of
§Theme applies. wkhtmltopdf is not used: it does not read flex or grid. A browser prints with its sandbox or not at all. Where the system restricts unprivileged user namespaces (AppArmor on Ubuntu 23.10 and
later) and the only browser has no profile that allows them, its print fails with "No usable sandbox". The next engine is
tried, and when none prints, `pdf` exits 1, naming the cause and what to install. `doctor` prints which engine prints a
test page here.

**Later editions.** `reports/<date>.deck.json` keeps each action with its `read_next` figure, for the next deck to read
them; they are not printed.

## The quick deck

`report/QUICK.md` turns the same period into a shorter deck (DEVPLAN M33, M38), for a reader who wants to know what the
assistants say topic by topic, or a first look while the full deck waits. `deck --quick` writes the figures file, with a
section of its own, and `reports/<date>.quick.json` (schema `sentl-monitor/quick@2`; a `quick@1` file gains the summary
and the actions in place, its slides kept): a summary, one slide per project of the period, split evenly when a project
has more than six topics, one row per topic with answers, and one to three suggested actions. The code draws the cover,
the summary's figures (per project, its rows added up: the answers naming the subject and the favourable answers,
`quick._headlines`; with several projects the favourable answers' caption leaves out the subject, which under a project
named after a part of it read as the whole subject's figure, while presence keeps "answers naming <subject>", M39 T17),
each row's figure (answers naming the subject, x of y, beside the competitor named most, or the competitors named in
the study's order on a provisional bucket, for questions that name no subject; favourable x of y with the neutral and unfavourable answers otherwise; both when a topic
has both kinds), the actions table and a last slide with the eight sites cited most on each kind of question and how the
answers were read. The writer fills the summary's title and one sentence per project, each slide's question and title,
each row's sentence and excerpt, and each action's what and why.

The quick deck reads no page, so its actions are the reader's own work (the operator's choice of 2026-11-16): an action
works on the subject's own pages, or starts with what the reader checks and names a site the answers cite; a request to a
third party (`quick.REQUEST`), a site the subject does not own outside a check, a check of a site no answer cites, a
competitor's site and an action naming no site are refused, and each `why` gives a count a row of the deck draws. The
actions table marks each as work on the subject's pages or a check.

`check` on a `.quick.json` reads the slides and rows against the period, the lengths (the summary's title at most 20 words, a project's sentence and a row's sentence at most 25 and an action's what and why at most 20, the summary's title and sentences at `SUMMARY_WORDS` together, the names and figures the code draws not counted; a row's sentence with no count its row draws, a project's sentence without the figure the summary draws beside it nor the title of the project's slide), the actions above, each excerpt against that
assistant's answers to a question of the row's topic, with any cut inside a sentence marked, the figures against the
period's (`_allowed_figures`, the counts tied to a site or a competitor, all-or-nothing words), the words of the study
and of the machine, and each slide's height. A quick deck that passes records its period (`history/reports.json`, above). It is never the
earlier edition of a full deck, which compares its own actions. `pdf --quick` prints `reports/<date>.quick.html` and
`.pdf`, one page per slide, and the copy to send under the quick deck's kind.

## Scheduling

Two clocks run independently. Sentl runs the measurement: the project's `schedule_frequency`
(`daily`, `weekly`, `monthly`) once `setup` activates it. The host runs `report`:

- **A local scheduler** (cron, launchd, a systemd timer) starts a headless assistant in the
  study folder with the `report` route. The Sentl MCP connection uses the token method,
  because OAuth needs a browser and a login unused for 30 days must be repeated.
- **An assistant's own scheduler** (a scheduled cloud agent) needs the study folder to
  persist between runs: keep it in a private repository the routine commits to.

`report` is idempotent: run twice on the same runs, it writes one deck and then
`nothing_new`. Unattended, it asks no question and treats every gate as described in the
`report` stage; the deck's `check` runs with `--unattended`, and the reader's test and the audit
are left to the operator. `pending` ends an invocation with no new run before anything else is
read from Sentl; `report/REPORT.md` ("Unattended mode") lists the Sentl tools it may call, all of
them read-only.

## Hosts without a lasting folder

On claude.ai and ChatGPT the scripts run in a sandbox whose files are deleted when the
conversation ends; `monitor.py doctor`, the first command of every conversation, reports it.
There the study travels between conversations as a pack: one zip the user downloads at the end
of a route and attaches to the next conversation, or keeps in the Project's files where the
host has Projects, replacing the previous pack. A conversation unpacks the pack with the latest
date before its next command and packs the study again once the deck's last `check` and `pdf`
have run (in `adopt`, once the operator's answers are written; in `snapshot`, after `close`);
`pdf`, once the deck prints in a sandbox, prints a reminder naming `monitor.py pack` and the deck's copy to send. The deck's copy to send, in
`reports/share/`, and the pack are copied to the folder the host offers for download. Claude Code, opencode and Codex keep the folder on disk and pack only to move or
archive a study.

### The pack

`monitor.py pack --study S [--full] [--out FILE|FOLDER]` writes
`<study folder name>-<last final report date>.sentl-pack.zip`, or
`<study folder name>.sentl-pack.zip` before the first final report, next to the study folder;
`--out` names the zip or the folder to write it in. It holds `manifest.json` and the state the
next report reads:

| Held | What the next report reads it for |
|---|---|
| `study.json`, `sentl.json` | the operator's answers and the ids |
| `search-demand.json`, when the study has one | `validate` checks each question's Google suggestion against it |
| `history/versions/` | `ingest` matches each run against the version in force when it started; `detect` compares with the latest |
| `history/reports.json`, `history/unavailable.json`, `history/ended.json`, `history/last-report.json` | the cut after the latest report's last run and the report order; the runs to request again; the runs ended with no results, which the next period names; the last outcome |
| the period files of the latest four dates among the reports and the rebuilt periods (`period.REBUILT`), the latest report's among them | the period before, which the next period's design changes and cited domains are set against; the cell table of the bucket before and the series, for the next period's record |
| the deck the entry names, `reports/<date>.deck.json` or `.quick.json`, of each entry whose deck passed `check` | the next deck's second edition, which reads only a full deck |
| the deck of the latest entry when it has not passed `check` (an unattended draft), and `history/material/<date>.md` of its period | fixing the draft after `unpack`: `deck` builds its figures file from the material, which a slim pack cannot build again |
| the runs of the latest report's period, as `reports.json` and its period file list them, those it left out under the judged floor included, and every run started after its last run | the previous period's answers (episodes, presence sources) and the runs of the next period |

Before the first final report the pack holds every run, since the first report rebuilds the
earlier periods from them. `--full` holds every run and every period file, to move a study to
a CLI host or archive it. `inbox/`, `reports/` other than the decks above, and `history/material/` other than
the draft's are never packed: the inbox and the material are built again, and each deck's PDF is downloaded on its own. A pack
without `--full` serves the next report. Building the latest report's period again from it
needs the runs of the period before it, or the runs the periods before a first report are
rebuilt from, which only `--full` holds. `period` refuses to
build such a period again (exit 2) when a run it reads, or a rebuilt period it would replace
lists, is missing from `history/runs/`, and says to unpack a pack written with `--full`. The
deck's `check` reads the runs of its own period only, which the pack holds for the latest period. A pack
holding 30 runs is about 2.4 MB.

The manifest:

```json
{
  "schema": "sentl-monitor/pack@1",
  "skill_version": "0.1.0",
  "full": false,
  "last_report": "2026-11-30",
  "final_reports": 2,
  "projects": [{"key": "brand", "project_id": 501}],
  "files": [{"path": "history/reports.json", "size": 1234, "sha256": "<64 hex digits>"}]
}
```

`last_report` is the date of the latest final report, or null. `pack` refuses (exit 2) a state
`unpack` would refuse, a file over 50 MB or more than 200 MB in all, naming the largest files. The zip follows the rules of
`tools/build_zip.py`: entries sorted, dated 1980-01-01, 0644 for a file and 0755 for a folder,
so two packs of one folder are identical byte for byte; the manifest holds no creation time for
the same reason.

`monitor.py unpack --study S PACK` checks the whole pack and the target before it writes a
file. It refuses, with exit 2: an entry that is a link, an absolute path (a drive letter
included), or holds `..`, a backslash or an empty part; an entry held twice; a file the
manifest does not list, or a listed file the zip lacks; a path a pack never holds (anything but
the state files, the versions and runs of the manifest's projects, and the period files); a
file declared over 50 MB, or more than 200 MB declared in all; a file whose size in the zip,
size read or sha256 differs from the manifest, read in chunks; a target where a part of a path
is a link, a file stands where a folder goes, or a folder where a file goes; a target that holds
files and no `sentl.json`; a study folder whose `sentl.json` binds a project the pack does not
hold; a pack whose last final report is older than the folder's. A manifest schema other than
`sentl-monitor/pack@1` is exit 5: a later version of the skill wrote the pack. A folder the pack
writes into, or the nearest existing folder above one it creates, that cannot be written is
refused with exit 2 too, before any file moves. The files are then written to a hidden staging
folder inside the target, on the target's file system, each created new without following a
link, and moved into place one by one; a file they replace is first moved aside into the staging
folder. On any failure the files moved aside are put back, the new files and folders are removed
(the target too, when the unpack created it), and the staging folder is removed: the target is as
it was, and the command exits 6. Unpacking leaves the folder's other files as they are; it prints the latest final period's date, the runs
held per project, and that the next period covers the runs started after the last run of that
period.

## Theme

`monitor.py pdf` renders the deck's page with `sentlmon/theme.py`. The page's rules read `--sl-*` variables only; a
theme sets the variables and the logo (an `<img>` with a data URI, on the cover and in each slide's foot), and never the structure.
Resolution, first hit wins: `--theme <file>`; the `theme` key of `study.json`; `theme.json` or `theme.css`
in the study folder; `theme.json` or `theme.css` in `$XDG_CONFIG_HOME/sentl-monitor` (default
`~/.config/sentl-monitor`); the built-in Sentl theme. A JSON theme is read over the built-in one, so what it
leaves out stays Sentl's; a CSS theme is appended after the page's own rules. Values that could leave the
stylesheet (`;`, braces, `<`) are refused. A logo that cannot be read falls back to Sentl's mark and the
command prints why. The page needs no network: the font is a stack and `font_url` is a link only when the
user sets it. `reports/share/` receives the themed PDF.

Where the built-in values come from (read 2026-10-29):

| Value | Source |
|---|---|
| Orange `#FF850D` (`--sl-primary`) | `--primary` in the `:root` of https://sentl.ai |
| Deep orange `#B85C00` (`--sl-deep`, text on white) | `--primary-deep` of https://sentl.ai |
| Text `#2C2C31` | the dark background of https://sentl.ai (`--app-bg`) |
| Mark | https://sentl.ai/brand/mark-sentl.webp, 61 x 70, lossless webp with alpha; `assets/sentl-mark.webp` is the file as fetched, `assets/sentl-mark.png` the same image as PNG so that every PDF engine reads it |
| Font | the site's system sans stack (`-apple-system`, Segoe UI, Roboto, Helvetica Neue, Arial) with Inter, the face https://app.sentl.ai/fonts/filament/filament/inter/index.css loads, used only where it is installed |
| Muted `#4B5563`, line `#E2E5EB`, tint `#FFF3E3` | chosen for a white page; Sentl publishes none for print |

## Failure and degradation

| Situation | What the skill does |
|---|---|
| MCP server not connected, or 401 | stops and prints the connection steps for the operator's client |
| Role User in the organization | `brief`, `design`, `adopt`, `report` work; `setup` stops and names the role it needs |
| Insufficient credits or inactive subscription | `setup` shows the estimate and Sentl's message; no run starts |
| A run already open on the project | `setup` follows it and starts nothing |
| Run failed, or below 90% judged | left out of the period; listed to the operator |
| Run status not seen before | `runs` lists it apart from the runs not final yet and does not fetch it; `ingest` refuses its results (exit 5); listed to the operator |
| A Sentl response without a field the skill reads, or with another type or range | refused (exit 5) naming the tool and the field; nothing written; the operator is told, and the skill needs an update |
| A saved file that holds another tool's response, or a file missing or unreadable | refused (exit 2) naming the tool it looks like; the assistant saves the right response |
| Sentl answers "An internal server error occurred." | the tool is called once more; then run results are recorded as unavailable, and any other tool stops the route |
| Run listing whose `total` exceeds the runs read | refused with exit 2, naming the page to read |
| Run listing saved without `total`, whose oldest run started after the window's start | `runs` warns that the listing may be cut or the project has no earlier run; the operator is told |
| A run ended `failed` or `stalled` | not fetched with the completed runs, left out of the period, listed to the operator with Sentl's error; its results are fetched to record it in `history/ended.json`, and the period its start falls in names it with the weeks left without a completed run; unattended, `nothing_new` counts it |
| Unexpected error in `monitor.py` | exit 6 with a one-line message; `--debug` prints the traceback |
| Run results returned as a server error | recorded in `history/unavailable.json`, listed to the operator, requested again at every invocation; blocks neither a report nor a write |
| A pack changed after it was written, holding a link or a path outside the study folder, over the size caps, older than the folder's last report, or of another study's projects; a target that is not an empty folder or a study folder | `unpack` refuses it (exit 2) and writes nothing; the operator is told why |
| A folder the unpack writes into that cannot be written | `unpack` refuses it (exit 2) before any file moves |
| A write or a move that fails while unpacking | the files moved aside are put back, the new files and folders and the staging folder are removed, and the study folder is left as it was (exit 6) |
| A state over the size caps | `pack` refuses it (exit 2), naming the largest files |
| A period built again in a folder unpacked from a pack without `--full` | `period` refuses it (exit 2) when a run it reads is missing, and says to unpack a pack written with `--full` |
| A pack whose manifest schema the skill does not read | `unpack` refuses it (exit 5): a later version wrote it, and the skill needs an update |
| Run `completed_with_warnings` with enough judged answers | included; unscored answers excluded and counted in coverage |
| Unscored answer | `score` and `sentiment` set to `null` (Sentl returns `neutral` on it) |
| Response with no answer | not judged, counted against coverage, left out of presence |
| Saved project lacks a text of its latest run | `adopt` or `bind` refuses it; the assistant saves the response again |
| Run results too large for the assistant's tool output | read from the file the host saved; a truncated response is refused by `ingest` |
| Project edited in the Sentl web panel | `detect` records a `detected` version; runs started inside its window are matched against both versions; unmatched responses listed |
| Model no longer in `list-ai-models` | the report writes its name from the id (provider and model); `setup` refuses to save it |
| Google autocomplete blocked or rate-limited | missing prefixes listed, exit 1; the step is re-run; the brief does not pass its gate with themes lacking search data unless the operator waives it |
| Keyword-data source rate-limited | waits and retries as the server says |
| Keyword-data quota exhausted | stops; themes without volumes show none, and no total mixes themes with and without |
| No keyword-data source | autocomplete only; the no-volume statement in the brief and in `demand summary` |
| `check` fails | interactive: the agent fixes the deck; unattended: the period is recorded as a draft |
| Facts older than 90 days | listed to the operator after the report; the report is unaffected |
| Snapshot run still open when the session ends | the next `snapshot` invocation in the folder follows the same run and starts nothing |
| Snapshot left in the account | kept, or deleted with `delete-snapshot-tool` on the operator's go; it takes no project slot |
| Plan's project limit reached | `create-project-tool` answers `project_limit_reached`: nothing is created; the operator names a project to archive, or the study runs as a snapshot |
| A queued run ends `stalled` | not charged; `trigger-run-tool` once more on the operator's go. A second `trigger-run-tool` while a run is queued starts a second run |

## Tests

`bash tests/test_all.sh` runs the shell suites and the Python unit tier (`tests/python`). The live tier
(`tests/live`) reads a real Sentl project and runs only with `RUN_LIVE=1`.

**Golden studies.** `tests/python/goldens.py` builds a fictional study whose project runs once a week for twelve
weeks, adopted after week 6 with the earlier runs as its history and reported monthly. At each report date, the
Saturdays after weeks 6 and 12, it goes through the commands a report runs: `detect` on the project as Sentl returns it
that day, `ingest` of the runs since the last report, `period`, and the deck's `check`, which records the period. One
assistant's score on one question alternates from week to week in every case. Each case adds one change:

| Case | Change |
|---|---|
| `model-replaced` | one assistant replaced by another of the same vendor, which scores higher |
| `rubric-edited` | one question's rubric made stricter in Sentl, and its scores fall |
| `stalled-week` | the run of week 5 ends `stalled` |
| `one-run-first-period` | the project's first run is week 6's, so the first period holds one run |
| `fact-turning-wrong` | one assistant states a fact's outdated term, with the score it gave the current one |
| `namesake-rising` | one assistant's answers describe a namesake; in weeks 8 and 10 the other names the subject by its distinctive name beside the namesake's marks, two mixed answers |
| `source-one-week` | both assistants cite one more page in week 9 only |

`tests/goldens/<case>.json` holds what the two period files must contain: each dotted path the case lists
(`Case.paths`) with its value, one per line, `<absent>` where the period holds nothing. A case lists only the paths
whose value is the right reading of its change; the readings the current version gets wrong are left out, and the
milestone that fixes them adds its paths. `tests/python/test_goldens.py` builds each case and compares. A golden file is
written only on request, after reading the difference: `python3 tests/python/goldens.py --write <case>` (or `all`).

**Held-out run.** `python3 tests/heldout/run.py --studies <folder> --out <folder>` builds again, with the current version,
the periods of study folders kept outside the repository. Each subfolder of `--studies` holding `study.json` and
`sentl.json` is copied into `--out`, and only the copy is written. On the copy, `period` runs at each date of
`history/reports.json`, in order: the copy's `history/reports.json` starts empty and receives each period's entry as
`check` writes it, with the original status and deck, so each period follows the one built before it. Runs, versions
and ended runs are read by `period` through its own windows and are copied as they are. `--out` must hold neither a
copy of the same name nor a summary, and neither folder may hold the other. The run writes `summary.json` and
`summary.md`: per study and date, the period before, the models and questions of the common cells, each headline with
its interval and label or its provisional run counts, the domains cited new or lost, the design changes, `health`, and what `period` printed or the refusal and its exit code. It reads
neither Sentl nor the network. `tests/python/test_heldout.py` runs it on fictional studies and checks that their
folders stay byte-identical.

## MCP gaps

What the design needs that the Sentl MCP does not offer today, as requests for the Sentl
team. P1 changes how reliable the history is; P2 removes work or a failure mode; P3 is
convenience.

| # | Request | Priority | Without it, the skill |
|---|---|---|---|
| G1 | `question_id`, `dimension_id` and the round number on each response in `get-run-results-tool` | P1 | closed 2026-11-07: `ingest` matches by `question_id`, then by text, then by `dimension_id` and text, and reads `round`; a null id says the question or dimension was deleted |
| G2 | A configuration snapshot per run: researcher models, rounds, and the questions with their text, rubric and instructions as they were when the run started | P1 | reconstructs it from local versions; edits made outside the skill leave a window matched by text |
| G3 | Pagination, filters (dimension, question, model) or a compact mode without answer text in `get-run-results-tool` | P1 | closed 2026-11-07: pages with `page`, `page_size`, `max_chars` and `content_sha256`, joined by `ingest --pages`, and the filter `question_id` |
| G4 | Metadata fields: on the project (purpose, research question, market, language, audience) and on dimensions and questions (theme, origins, framing, pair, persona), or one free JSON `metadata` field on each | P1 | keeps them in the study folder only; someone opening the project in Sentl sees none of the reasoning |
| G5 | The judge's justification for each score | P2 | Sentl returns `judge_report` on each judged answer since 2026-10-31 (seen live); `ingest` stores it on the answer, and M51 reads it to list the judge's disagreements to the operator. Until then the agent reads the answer against the rubric itself and never states the judge's reason |
| G6 | Archive a single question, as dimensions can be archived | P2 | asks the operator to approve a deletion, after ingesting every pending run |
| G7 | `sentiment` set to `null` when the judge did not score the answer | P2 | closed 2026-11-07: documented; the skill still sets it to `null` itself, which changes nothing |
| G8 | `list-runs-tool` filters (since a date, status, limit) and paging, or a total or a has-more field | P2 | closed 2026-11-07: `runs` prints `started_after` for the report's window, reads `total` and `next_page`, refuses a listing with runs missing, and warns on a cut listing only when it was saved without `total` |
| G9 | A market or location setting for the researcher models | P2 | names the market in the question text |
| G10 | Per-dimension and per-question means on each run in `list-runs-tool` | P3 | computes them from the full results |
| G11 | The model's public name on each response | P3 | uses `list-ai-models`, which no longer lists retired models |
| G12 | A run-to-run comparison tool | P3 | compares locally |
| G13 | A notification when a run completes, or a way to list runs completed since a time | P3 | polls on the report's schedule |
| G14 | The run score's definition documented; the "general rule" that `get-project-tool` describes returned or removed from the description | P3 | closed 2026-11-07: documented as the mean of the dimension averages, one decimal, null when nothing was judged; the skill computes it and records Sentl's score beside it |
| G15 | The credits each run consumed, in `list-runs-tool` | P3 | tells the operator `estimate-run-tool`'s figure, never the spend |
| G16 | Archive a project and restore it, or delete it | P2 | closed 2026-10-29: `archive-project-tool`, `undo-project-archive-tool` (ten minutes), `restore-project-tool`, and `delete-snapshot-tool` for a snapshot; `list-projects-tool` returns `kind` and `archived`. The skill archives on the operator's go |
| G17 | The results of every run readable: `get-run-results-tool` returns a server error on some older runs | P2 | records them as unavailable, requests them again at every invocation, and reports without them |
| G18 | Errors that say what failed | P2 | closed 2026-11-07 for the read tools: `error.code` is `not_found`, `invalid_argument` or `internal`; a saved error is refused with exit 2, naming the code and the message. The write tools keep the rule of 2026-10-29 |
| G19 | The run statuses documented, with which are final | P3 | closed 2026-11-07: the nine statuses are read as Sentl documents them, and any other is listed as never seen |
| G20 | The judge model of each run, in `get-run-results-tool` and in the export | P2 | cannot tell a change of judge from a change in the answers; a period compares scores as if one judge gave them all |
| G21 | The project's creation time in `get-project-tool` | P2 | dates a project from its first run or recorded version, so `health` may count as without a run a week the project already existed in, when its first runs stalled before the skill recorded it |
| G22 | The cause of a run that ends `stalled` after the queue timeout | P2 | records the run with Sentl's error, which says only that no worker took it in time; the operator cannot tell a fault on Sentl's side from a setting to change |

## Assumptions

| # | Assumption | Status |
|---|---|---|
| A1 | After a question is edited in Sentl, the results of an earlier run show the text asked at the time. If they showed the current text, earlier runs not yet ingested would be matched to the new wording. | Verified 2026-10-16 on read-only data. Sentl allocates question ids in sequence across an account. In a project whose questions were reworded after its earliest run, the reworded questions kept their ids inside the project's contiguous id range, so they were edited in place, not replaced. Read after the edit, that earliest run returns the earlier texts for those questions, and every later run returns the current ones. So an earlier run's responses carry the wording asked then: inside a detected version's window they match the earlier text, and in a run older than the first recorded version they are `unmatched` (§Matching). |
| A2 | Run statuses other than `completed` and `completed_with_warnings`, and which of them are final. | Documented in the tool descriptions, read 2026-10-24: `queued`, `pending`, `researching`, `running`, `judging` open; `completed`, `completed_with_warnings`, `failed`, `stalled` final. `stalled` seen live on 2026-11-07, with `expected` set, `received` and `judged` 0 and Sentl's error. Seen live on 2026-11-07 (M10, skill 0.6.0): `trigger-run-tool` returns `queued`, then the listing shows `researching` with answers arriving, `judging` with all answers in, and `completed` with every answer judged, within a minute for a run of 12 answers. |
| A3 | With more than one round, each round appears as a separate response with no round number. | Replaced 2026-11-07: each answer carries `round`, from 1, seen live; `ingest` counts rounds by answers only on a response without it. |
| A4 | Sentl's run score is the mean of the dimension means, each the mean of the dimension's judged answers, rounded to one decimal. | Verified 2026-10-16 on 7 runs and documented in the tool descriptions on 2026-10-24. The mean of all judged answers, assumed while designing, differed on one of them (4.05 against a run score of 4.0). |
| A5 | Responses of a model later removed from `list-ai-models` keep its id. | Verified 2026-10-16: older runs carry a model id no longer listed. |
| A6 | `trigger-run-tool` starts a run on a paused project (`is_active: false`), so a snapshot project never needs a schedule. If it does not, `snapshot` activates the project only for the run, on a new go of the operator, and pauses it once the run is open; whether pausing lets an open run complete is not known either. | Verified on 2026-11-07 (M10, skill 0.6.0): a run started on a snapshot that was never active, and completed; the skill set no schedule. Sentl's response gives `schedule_frequency: daily` for a snapshot created through the MCP, which has no schedule. `tests/live/test_snapshot_live.py` checks, on the folder a live snapshot leaves, that a run was ingested for a project that was never active. |
