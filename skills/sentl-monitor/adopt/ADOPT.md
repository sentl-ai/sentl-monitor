# adopt <project>

Takes a project that already exists in Sentl into a study folder, so `report` can build its
periods and their decks. Reads only: no Sentl write, no credit spent.

`<skill>` below is this skill's directory; `$S` is the study folder.

Every `monitor.py` command below can also end with exit 5 or 6. Exit 5: a saved response does
not have the shape the skill reads, and the message names the tool and the field. Sentl changed
what it returns: do not edit the file; stop and tell the operator the tool and the field, since
the skill needs an update before it can adopt the project. Exit 6: an unexpected error; stop, give
the operator the message, and run the same command with `--debug` to show where it failed.

**Sentl's errors.** An error carries a code and a message: tell the operator both as Sentl gave
them. `internal` is called once more. If it fails again on `get-run-results-tool`, go to the next
completed run (step 4); on `list-projects-tool`, `get-project-tool` or `list-runs-tool`, stop and
tell the operator which tool failed and that `adopt` can be run again later. `not_found`: stop and
name the id. `invalid_argument`: stop, the skill needs an update.

## 1. Connection

Call `list-organizations`. No tool, or an authentication error: stop and give the operator
the connection steps from https://app.sentl.ai/mcp/setup. Note the operator's role in each
organization; the User role is enough for this route.

## 2. Study folder

Ask where the study folder is, or propose `./<subject>-study/` in the current directory. It
must not be inside this skill's directory. Then, in every conversation:

```bash
python3 <skill>/scripts/monitor.py doctor --study "$S"
```

Exit 1: the folder cannot be written; choose another. When `doctor` reports a web sandbox, the
host has no lasting folder (SKILL.md), and a project that joins a study already carried as a
pack needs that pack: the one the user attached, or the one kept in the Project's files; with
several packs, the one with the latest date in its name. Unpack it before any other command,
and stop on a refusal, telling the operator why:

```bash
python3 <skill>/scripts/monitor.py unpack --study "$S" <pack>
```

Create `$S/inbox/`. If `$S/study.json` exists, the project joins that study; say so.

## 3. Find the project

Call `list-projects-tool`. Match `<project>` against the names and ids. More than one match,
or none: show the candidates with their organization and ask. Note the project id `P`.

## 4. Save the project and its latest run

1. `get-project-tool` with `P`; save the response to `$S/inbox/project-P.json`.
2. `list-runs-tool` with `P`; save it to `$S/inbox/runs-P.json`, then:

   ```bash
   python3 <skill>/scripts/monitor.py runs --saved "$S/inbox/runs-P.json"
   ```

   It orders the runs by start time, since the listing is not always in that order, and
   names the latest completed run `R` (status `completed` or `completed_with_warnings`), the
   completed runs to try after it, newest first, how many completed runs the project has and
   the dates of the earliest and the latest. It also lists runs not final yet, runs ended with
   no results (`failed`, `stalled`) and any status the skill has never seen: tell the operator.
3. `get-run-results-tool` on `R`; save it to `$S/inbox/run-R.json`, copying the file the host
   wrote when the response was large. If Sentl returns an error for that run twice, try the
   next completed run `runs` listed; if none can be read, go on without a run.

## 5. Adopt

```bash
python3 <skill>/scripts/monitor.py adopt --study "$S" --project "$S/inbox/project-P.json" \
  --run "$S/inbox/run-R.json" --key <short-key>
```

`--key` is a short local name for the project (for example `brand` or `category`); without it
the script uses a slug of the project's name. Leave `--run` out when no run could be read, and
tell the operator that the saved project could not be checked against a run.

Exit 2 saying the saved project lacks texts of the run: the project was not saved exactly.
Call `get-project-tool` again, save it again (copy the host's file if there is one), rerun.
After a second failure, stop and show the operator the texts listed.

**A project that looks like a replacement.** When the output says the new project looks like a
replacement of one already in the study (most of its questions are worded as that project's), ask
the operator which of three answers applies. The skill never answers for them:

- `exclude`: the new project replaces the old one, and the series restarts on the new project.
  Every period dated from the replacement on leaves the old project out, its last runs included; its
  runs and versions stay in `history/`.
- `continue`: the new project replaces the old one and carries on its series, for example because
  the study moved to new assistants and the old project was archived. A period holding runs of both
  counts each question worded the same in both once, with the answers of both pooled, and the deck's
  method slide says which assistants changed and on which date.
- `apart`: the new project replaces nothing. Both are separate series, as for another audience or
  market, and each keeps its own rows.

Then run, with the answer and, for `exclude` and `continue`, the date the new project took over
(today when the operator does not know it), written YYYY-MM-DD:

```bash
python3 <skill>/scripts/monitor.py replace --study "$S" --project <old key> --by <new key> \
  --series exclude|continue|apart --date YYYY-MM-DD
```

The output names the project already in the study first; if the operator says the new one is the
older, swap the two keys. Until an answer is recorded, `period` stops, whatever the two projects'
runs, dates or state in Sentl. A study adopted before 0.14.0 that holds two such projects, for two
audiences say, stops once, at its next `period`, until the operator answers. Running `replace`
again changes the answer and says what changed; build the periods it changes again with `period`.

## 6. Ask the operator what Sentl does not hold

The script prints the fields to fill and their shapes. Ask for them in one message, in the
operator's language, proposing a value wherever the project suggests one (rubrics and judge
instructions often name the subject's competitors and websites). The texts are printed in
the deck as written, so they are written in the deck's language:

- **Research question** (neutral: what is monitored, never one valence of it) and
  **purpose** (what the client will decide with the decks).
- **Who asks**: `generic_consumer`, `personas`, `stakeholders` or `mixed`, with the reason.
  For a business audience, `stakeholders` with the reason ("café owners choosing an oat drink
  for their coffee") reads better than a generic consumer.
- **Who wrote the rubrics and when** (`narrative.criteria`: `by`, `date`).
- **The subject**: label, aliases as answers write them (brand name, product names), owned
  domains. **Foils**: competitors or alternatives, each `{"id", "label", "aliases",
  "domains"}`, if the decks should say who is named before the subject; `domains` are the
  sites the competitor owns, so the deck can say which cited pages it wrote.
- **Where the subject is and its namesakes**: `subject.places` (towns, regions, sites) and
  `subject.namesakes`, other organisations with the subject's name, each `{"label", "places",
  "domains", "products", "listings"}` with at least one marker. Run
  `python3 <skill>/scripts/monitor.py demand namesakes --study "$S"` once the run is ingested: it
  proposes the cited sites named like the subject that it does not own, the pages of other sites
  carrying its name and the places the answers say it is based in. The operator decides which
  are another organisation. Answers that describe one are then counted apart in the decks, and
  the rubrics of the questions naming the subject rate them 1 on the next `setup`.
- **Former names** (`subject.former`, optional): the aliases the subject no longer uses, such
  as a company's name before a merger. They still count as naming the subject; the decks also
  count the answers naming it by them alone and the pages those answers cite.
- **Facts that carry a figure or a name** (a price, a fee, the person in charge), for each
  question whose rubric or judge instructions state one: a `facts` list under that question in
  `study.json`, each `{"fact", "source", "date", "current": [...], "outdated": [...]}`, the
  terms written as answers write them ("2,10 €", "1,90 €"). Propose them from the judge
  instructions and ask the operator for last year's value. `period` then counts the answers
  stating each, and the deck shows how many state today's figure. When the figure changed during
  the runs already in Sentl, record both facts: the earlier with `valid_to`, the day before the
  change, and the later with `valid_from`, the day of the change (`YYYY-MM-DD`). Each run is then
  read against the fact of its day.
- **Market**: `{"country": ISO 3166 code ("GB" for the United Kingdom), "language": ISO 639
  code}`. **Deck language** (`report_language`): `it` or `en`.
- **Report schedule** (`report_every`: `weekly` or `monthly`), how often a report is written.
  The period it reports is a calendar bucket, `bucket` (`week`, ISO from Monday, `month` or
  `quarter`); leave `bucket` out for a month. Propose monthly reports on monthly buckets when
  the project runs weekly or daily, so a period pools several runs. A report covers the latest
  bucket complete on its date, and a weekly schedule on monthly buckets builds nothing until a
  month completes. The first period compares with up to four earlier buckets rebuilt from the
  project's runs; when the project has no run before its bucket, it is the first measurement.
  Say which applies, from the runs listed in step 4.
- **Where each dimension's theme came from**: one or more origins per theme, each a `kind`
  (`client_material`, `client_issue`, `client_analysis`, `search`, `probe`) and a `detail`
  (the document, the conversation, the analysis).

Optional, ask only when the operator has an answer: the score axis (`stance`: 1 against the
subject, 5 for it; `fidelity`: 1 wrong as fact, 5 accurate), and each project's question and
the decision it informs.

Write the answers into `$S/study.json`, changing only those fields; `facts` is added beside a
question's text and rubric. Do not edit the questions, rubrics or ids the script wrote: they
are Sentl's. `deck` lists a foil's `domains` or a fact's terms that are not a list of
strings, and any field still to answer.

## 7. Close

Tell the operator: the study folder's path, the dimensions and questions adopted (archived
dimensions are kept and not reported), how many completed runs the project has, the dates of
the earliest and the latest (from `runs` in step 4), and that `report` builds the first period and its deck: it covers the
latest calendar bucket complete on the report's date and compares with the earlier buckets that have runs, up to four, or,
when no run precedes that bucket, is the first measurement.
Runs older than this adoption are read with no recorded configuration: an answer to a
question worded differently then is left out, and a run with too many of those is left out
of its period; `report` lists them.

On a host without a lasting folder, unless `report` follows in this conversation, pack the
study so the operator's answers are not lost when the conversation ends:

```bash
python3 <skill>/scripts/monitor.py pack --study "$S" --out <folder>
```

`<folder>` is one the host offers files for download from. Offer the pack for download. Tell the
user to keep it and, when the host has Projects, to put it in the Project's files: the first
`report` reads it from there, or from the pack attached to the new conversation.
