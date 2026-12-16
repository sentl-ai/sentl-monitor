# Devplan — sentl-monitor

**Status:** approved 2026-10-16, after a revision the same day that followed a read of Sentl
projects with read-only tools. M1, M2, M2b, M2c, M2d, M2e and M2f done; R0–R4 (release to every Sentl user) approved 2026-10-19, R0, R2 and R4 done; R3a, R3b, R3d, R1 and R5 done; v0.1.0 released 2026-10-19; M3, M4, M5, M6, M7 and M8 done.
Revised 2026-10-24 against Sentl's MCP as its tool descriptions read that day, on the operator's
instruction: M9 (the statuses, ids, filters and error codes Sentl documents today), M10 (a live
snapshot, promoted), R6 (release 0.2.0), R3e re-ordered with claude.ai first, M11 (`compare`, moved
out of M8). Order: M9, M13 (added 2026-10-29), M10, R6, R3e, M11 when a second snapshot of one subject exists. M15 and R6 done 2026-10-29 (v0.2.0 released).
Revised 2026-12-10 after a week-by-week read of six monitored studies and three external reviews of the plan that read produced: M45–M52, in that order. M44's tasks fold into M48 and M50, and the open M43 items are triaged again in M52. M45 done 2026-12-10. M46 done 2026-12-11; its held-out run is the operator's, on private data. M47 done 2026-12-11. M48 done 2026-12-11, released as 0.15.0. M49 done 2026-12-11. M50 done 2026-12-11. M51 done 2026-12-11. M52 done 2026-12-11; M49–M52 released as 0.16.0. M53 added and done 2026-12-12 on the operator's go, after a reader test of a snapshot deck. M54 added and done 2026-12-15 on the operator's go, after a client reader of a monthly deck could not tell from the titles of what changed whether anything had; M53–M54 are version 0.16.1. M55 added 2026-12-15 after a monthly deck went out with an action's pages printed as single letters; M55 done 2026-12-15; version 0.16.2. M56 added and done 2026-12-16 on the operator's go; version 0.16.3. M57 added 2026-12-16 after a partial snapshot run, approved by the operator, done 2026-12-17; version 0.16.4. M58 added 2026-12-17 after a run started before its settings change was bound, approved by the operator the same day, done 2026-12-17; version 0.16.5.
Rescoped 2026-12-11: aggregation at any granularity, comparisons against any range, change markers, round reliability and an aggregate read tool were asked of Sentl the same day. The skill keeps what one report needs: M47 loses `--against` and partial buckets, and its record carries no label until M49.

**Decisions of 2026-10-16:** MIT licence, public repository at
github.com/GuidanceStudio/sentl-monitor; a one-off check of a subject is the `snapshot` route
(M7); from the second report on, a report opens with what changed and closes
with the method sections. After reading Sentl projects with read-only tools: a project's figure is the mean of its
dimension means, as Sentl computes a run's score (A4); the first report on an adopted project
rebuilds the K periods before it from the project's history and compares with them (M2).
Revised later the same day: assumption A1 is settled at the start of M2 on read-only data, a
project whose earliest run predates an in-place edit of its questions, instead of a test run;
no credit is spent.

**Decisions of 2026-10-24:** sentl-monitor is the one Sentl skill and makes no model call; the
standalone snapshot skill is archived (M8). `promote` is a step at the end of `snapshot`, not a
route. The skill reads Sentl as the MCP documents it on the day a milestone is designed, and a gap
the MCP has closed leaves the plan's risks in the milestone that reads the new field (M9). No
route is released before it has run live on the test organization (M10 before R6). The hosts are
tested in the order Sentl's users have them: claude.ai, ChatGPT, Codex, opencode, then the Claude
Code plugin install (R3e). `compare` between two snapshot folders is built when a second snapshot
of one subject exists (M11).


**Decisions of 2026-12-10:**
- Calculations and labels are deterministic code. The agent annotates findings and does not decide whether they exist.
- A period is a calendar bucket, and one comparison record drives both the chart and the prose.
- The unit of inference is the run, not the answer.
- A wrong fact is a finding whatever its trend.
- A cited page is reported as entering or leaving the cited sources, never as the cause of an answer.

**Decision of 2026-12-11:** Sentl, not the skill, aggregates results by week, month, quarter and year, compares any two ranges, marks changes of model, question, rubric, schedule and judge, and measures how much the rounds of a run repeat each other; these were asked of Sentl on 2026-12-11. The skill computes only what one report needs: the report's bucket, the bucket before it, and the label of each headline change. When Sentl's MCP returns aggregates and comparisons, `record` reads them, and the skill's own computation is kept only as a check against them.

## Objective

A skill that designs a monitoring study, sets it up in Sentl through Sentl's MCP server, and
reports on its runs every period, comparing each period with the previous ones. It also runs
a one-off snapshot of a subject on Sentl and leaves no project running afterwards. Sentl is
the only measurement; the skill makes no model calls and needs no key of its own.

## Approach

Route playbooks for the assistant, plus one standard-library script, `scripts/monitor.py`,
for search demand, validation, the arguments sent to Sentl, run ingestion, comparison, the
report's method sections and the report check. The assistant calls the MCP tools and saves
their responses to the study's `inbox/`; the script never calls Sentl, so the skill uses
whatever authentication the host already has and every write stays behind the host's
approval prompt. The first milestone reports on a project that already exists in Sentl, so
the operator gets a report before the design routes exist. Files, schemas and rules are in
`ARCHITECTURE.md`; milestones cite its sections instead of repeating them.

## Risks

- Each response carries `question_id`, `dimension_id` and `round` since Sentl closed gap G1 (tool
  descriptions read 2026-10-24); the skill matches by `question_id` when present and by dimension
  name and text otherwise (runs saved before the ids existed), refuses duplicate texts, and
  ingests every pending run before any write to Sentl. M9 reads `dimension_id` and `round` too.
- Large run results can exceed a host's tool-output limit: `ingest` refuses truncated data.
  Claude Code saves oversize output to a file (a run of 39 answers, about 250,000 characters,
  arrived as complete JSON); every other host reads Sentl's export (R3d) or the checksummed pages
  of `get-run-results-tool`, which closed gap G3.
- The skill's run statuses lag Sentl's: it reads `completed` and `completed_with_warnings` as
  final and `pending`, `queued` and `running` as open, while Sentl documents `researching` and
  `judging` as open and `failed` and `stalled` as final (read 2026-10-24). A run followed through
  `researching` is listed as a status never seen and its results are refused (exit 5), so no live
  snapshot runs before M9.
- An organization's project limit (reputation-sentinel issue #2; three active projects observed
  behind "An internal server error occurred." on `create-project-tool`, unverified): every
  snapshot creates a project, so the preflight counts the organization's projects, and closed
  snapshots are archived in the panel by hand until issue #3 (archive and restore through the
  MCP) or #8 (a snapshot project that closes itself) ships.
- `snapshot`, `resume`, `close`, `promote` and the pages of `get-run-results-tool` have run only
  on fixtures, and assumption A6 is unverified: M10 runs them live before 0.2.0.
- The connectors to Sentl's MCP configured in the claude.ai account (production and staging)
  answered 404, no MCP endpoint at the URL, on 2026-10-24, while a direct HTTP connection to
  https://app.sentl.ai/mcp worked from this machine; R3e's claude.ai run starts by checking the
  connector's URL against the setup page.
- Small MCP responses arrive inline and reach `inbox/` only through the assistant writing them
  out, which can alter a character: matching normalizes quotes and whitespace, `adopt` and
  `bind` cross-check the saved project against the latest run, and `payload` never sends a
  text that differs from Sentl's only by normalization (ARCHITECTURE.md §Responses saved by
  the assistant).
- Sentl returns a server error on the results of some older runs (gap G17): they are recorded
  as unavailable, retried, and never block a report or a write.
- One answer per question and model is noisy: periods pool runs, a change is called only
  outside the range of earlier periods, and unstable pairs are reported.
- Insights are written by the host assistant: `monitor.py check` verifies quotes, figures and
  section order before a report is final.
- No MCP tool archives or deletes a project (gap G16): the `snapshot` route pauses its
  project and the operator archives it in the Sentl web panel by hand.
- A manual run on a paused project is assumed to start (assumption A6) and stays unverified until a
  live snapshot runs; the `snapshot` playbook says what to do when `trigger-run-tool` is refused.
- The repository is public: fixtures and examples use fictional subjects, study and snapshot
  folders are ignored, and no file names a client, an organization or a machine path.

## Phases

### Phase A — Report on an existing project
- M1: Report on one run of an existing Sentl project — useful on its own, with no design route.
- M2: Compare each report period with the previous ones — the periodic part of monitoring.
- M2b: Explain each figure with its facts, sources and readings — what the client needs to know to correct an answer.

### Phase B — Design a study
- M3: Build the theme inventory and collect search demand — steps 1–2 of the operator's process.
- M4: Design dimensions, questions and rubrics from the themes — steps 3–5.

### Phase C — Run it in Sentl, on a schedule
- M5: Create and update the Sentl projects through the MCP — step 6, without retyping.
- M6: Report unattended on a schedule — reports arrive without the operator starting them.

### Phase D — One-off snapshot
- M7: Run a one-off snapshot on Sentl — a quick check of a subject, with no project left running. Depends on M1, M4 and M5.

### Phase E — One Sentl skill
- M8: One Sentl skill: set up, snapshot, status zero — `promote` turns a snapshot into a monitored study.
- M9: Read Sentl as its MCP documents it today — the nine run statuses, the ids on each response, the run-list filters, the error codes.
- M10: A live snapshot, and a project that follows it — the routes of Phases D and E run on Sentl. Done 2026-11-07 on 0.6.0.
- M11: `compare` two snapshots of one subject — built when a second snapshot of one subject exists.
- M27: Personas from evidence, and Google suggestions in the snapshot — who asks, built in `brief` and carried to every question. Done 2026-11-09.

### Phase F — Release to every Sentl user
- R0, R1, R2, R4, R5, R3a, R3b, R3d: done; 0.1.0 released 2026-10-19 with `adopt` and `report`.
- R6: Release 0.2.0 — the routes of Phases B to E in the zip Sentl users download.
- R7: Release 0.3.0 — the deck route in the zip Sentl users download. Done 2026-11-05.
- R8: Release 0.7.0 — M27 in the zip Sentl users download. Done 2026-11-09.
- M28: Fixes from a three-project period deck — no print without the browser sandbox, a question kept when Sentl dates its change, facts matched on digits, labels with their base. Done 2026-11-10.
- R9: Release 0.7.1 — M28 in the zip. Done 2026-11-10.
- M29: Redo a report of the same date, and catch an overflowing slide before the PDF — written, waits for the operator's go.
- R3e: Each host tested before the README says it is supported — claude.ai first; the announcement to Sentl users waits for it.

## Out of scope

- Model calls, OpenRouter, any key or token handled by the skill.
- Rendering: outputs are Markdown; PDF, slides and HTML are the operator's choice of tool.
- Scripts calling the Sentl endpoint directly.
- A batch mode that runs a snapshot for each subject of a list, and a PDF of the snapshot report.
- Sentl-side work: reputation-sentinel issues #2 (the limits the MCP does not state), #3 (archive
  and restore a project), #7 (no score from a truncated verdict) and #8 (a snapshot project that
  closes itself). The skill reads what ships, in a milestone opened then.

---

## M1: Report on one run of an existing Sentl project ✅

**Why:** The operator has Sentl projects and no written report on them; a report on one run is useful before any design route exists.

**Approach:** Router `sentl-monitor/SKILL.md`, playbooks `adopt/ADOPT.md` and `report/REPORT.md`, and the `monitor.py` commands `adopt`, `ingest`, `period`, `method` and `check`, as ARCHITECTURE.md §`adopt` and §`report` describe; here `period` covers the project's latest completed run, without comparison, so `method` lays out the first-report order of §The report. Fixtures follow the field names read from Sentl on 2026-10-16 (`judge_score`, `reputation_score`, sources with `url` and `title` only), with fictional content. `check` applies the rules listed under §The report. Report headings in `en` and `it`. `install.sh` takes `--force`, `--check` and `--dest`, and the test tiers (`tests/test_all.sh`, bash contracts, `tests/python/`, opt-in `tests/live/` with `RUN_LIVE=1`) land here, with the deny-list test the repository's CLAUDE.md requires.

**Tasks:**
- [x] Test: unit — deny-list: tracked files carry no name from a list kept as sha256 digests, no token-shaped string and no home-directory path
- [x] Test: unit — `adopt` maps a fictional `get-project-tool` fixture to `study.json` (with `report_every`) and `sentl.json`; refuses a saved project missing a question text of the latest run; matches across typographic quotes
- [x] Test: unit — `ingest`: text matching, `unmatched` rows, unscored answer with `neutral` sentiment set to null, `answer: null` counted against coverage and out of presence, a status not seen before treated as not final, a server error recorded in `unavailable.json`, truncated input refused
- [x] Test: unit — `period`: dimension mean, project mean as the mean of dimension means, coverage, presence, domains, owned split on a fictional run; Sentl's score recorded beside it
- [x] Test: unit — `method` writes the five method sections, the adopted-study `themes` line, and lays out the first-report order
- [x] Test: unit — `check` refuses a paraphrased quote, a quote split with `[…]` across two answers, an unknown figure with a decimal point or comma, an id after `run`, a key, a credit figure, a missing dimension, a section out of order; accepts integers that are counts or dates
- [x] Test: bash — layout, `SKILL.md` frontmatter and routes, `install.sh --dest` install and `--check` drift
- [x] Implement the two playbooks, the five `monitor.py` commands and `install.sh`
- [x] Test: live — adopt a real project, report its latest run with read-only tools; the study folder stays outside the repository and the project is named by an environment variable
- [x] Commit

**Done when:** the suite is green and a report on a real project's latest run passes `check` in the first-report order of ARCHITECTURE.md §The report.

**Deviations:**
- `monitor.py` dispatches to a `scripts/sentlmon/` package; run snapshots store their `plan` and no mention or owned flags, which `period` computes from the study as it stands.
- A run read from Sentl showed one assistant's sources are grounding redirects (the domain comes from the title) and public model names carry version numbers (`period` records the names for `check`).
- `check` scopes each dimension's figures to that dimension, verifies "N of M" answer counts and the decimal separator, and refuses question keys only: dimension and project keys are ordinary words.
- A first report covers the latest run only, whatever `report_every` says; pooling arrives with M2.
- `install.sh` refuses a non-empty destination that is not a sentl-monitor install, since it replaces it with `rm -rf`.

## M2: Compare each report period with the previous ones ✅

**Why:** A periodic report must say what moved since the last one, and keep comparing when questions, criteria or models change.

**Approach:** Starts by settling assumption A1, because the handling of edits made in the Sentl web panel depends on it, on read-only data: a project whose earliest run was read after some of its questions were reworded. Question ids are allocated in sequence across the account, so the reworded questions keeping their ids places the edit in place; the earlier run returning the earlier texts settles A1. `report` saves `get-project-tool` at every invocation and records a `detected` version in `history/versions/` on a difference. `monitor.py period` pools the runs since the previous report and compares them with the previous period by ARCHITECTURE.md §Comparability and §What counts as a change; on the first report of a project with earlier runs it rebuilds the K periods before it (§Periods). The `changes` section is written from its output; `history/reports.json` indexes the reports and sets the order: the first report in the first-report order, every later one with `changes` and `findings` first and the five method sections after them, complete.

**Tasks:**
- [x] Settle assumption A1 on a project's run that predates an in-place edit of its questions, read with read-only tools; record the result and the evidence, with no account data, in ARCHITECTURE.md §Assumptions and, if it is false, the new-baseline rule in §Comparability
- [x] Test: unit — pooling four weekly runs into one period; deltas on models present in both periods, including a model absent from `list-ai-models` (A5) and rounds pooled as repeated responses (A3)
- [x] Test: unit — each §Comparability row: reworded, new intent, criteria, model added, dimension archived
- [x] Test: unit — range rule with 1, 2 and 4 previous periods; verdict bands with means on their edges (2.45, 2.5, 3.49, 3.5); new and lost domains
- [x] Test: unit — a detected edit creates a version; responses inside its window match the previous text
- [x] Test: unit — rebuilt periods: an adopted project with ten weeks of runs and a monthly cadence gets the K earlier periods with `rebuilt: true` and no report; runs before the adopt version have `version: null` and `expected` from their responses; an unavailable run is left out and listed
- [x] Test: unit — section order follows `reports.json`: the first report, rebuilt periods or not, in the first-report order with a `changes` section that compares when periods were rebuilt; later reports open with `changes` and `findings` and the method sections follow with the same content as in a first report; `check` refuses a later report in the first-report order, and the reverse
- [x] Implement versions, the comparison and the rebuilt periods in `period`, the `changes` section, the later-report order, `reports.json`; update `REPORT.md` and `ADOPT.md`
- [x] Commit

**Done when:** A1 is recorded as verified or refuted; three consecutive reports on a fictional history produce the expected `changes` section, including a reworded question, a criteria change and an added model, the first in the first-report order and the second and third opening with `changes` and closing with the method sections; a fictional adopted project's first report compares with its rebuilt periods.

**Deviations:**
- `period` refuses a study without `report_every`; versions gain `seen_at` and a `dimension_renamed` change; `monitor.py detect` (`--dry-run`, `--new-intent`) records detected versions.
- Inside a window a run takes the version matching its models, rounds and asked questions; on a criteria-only tie the changed questions are dropped from that run (`criteria_unknown`).
- Each period takes its questions and wording from its runs' latest version; the scoring section still shows the rubric from `study.json`, since a version holds only its hash.
- `check` keys findings by project and dimension, records a passing report as final in `reports.json`, and in `changes` accepts the previous period's quotes and comparison figures; the material prints figures as `check` rounds them.
- Open: an unavailable run is listed in every period's output, since its start time is not stored.

## M2b: Explain each figure with its facts, sources and readings ✅

**Why:** A dimension mean says how favourable the answers are, not why a figure moved or what the client should correct. The points a client acts on lie outside the means: an outdated fact quoted in most answers, and the pages that carry it; a few days in which the current fact prevailed, averaged away by a weekly mean; a score drop caused by an assistant that stopped finding the sources a question asks for, not by negative answers; rounds of one run that cite the same sources and are one reading, not three; comparison pages written by competitors; the pages that brought the subject into an answer it was absent from. `period` computes none of these, so a report written from its material cannot state them.

**Approach:** Each insight is a figure in the period file, so `check` verifies it like any other, and an entry in the period's material, so the findings are written from it. Depends on M2 (periods and comparison).
- **Fact currency.** A question's `facts` entry gains optional `current` and `outdated` term lists (ARCHITECTURE.md §`study.json`). `period` counts, per question, model and run, the answers stating a current term, an outdated one, or both, folded like aliases.
- **Sources behind a fact or a score.** Per question, for the answers stating only an outdated term, those stating a current one, those scored 1–2 and those scored 4–5: the five domains cited by most answers of the group, each with its share in that group and in the opposite one. It replaces a selection by difference between the two shares, which listed twenty or more domains per question and picked up sites cited by one assistant only.
- **Readings.** Rounds of a question–model pair in one run that cite the same list of sources are one reading. Each cell records `readings` beside `received`; the report states the readings a presence figure rests on when they are fewer than the answers.
- **Episodes.** A question's mean or a fact's current share that lies outside the range of the runs before it, in this period and the previous one and at least five of them, for at least three consecutive runs is an episode, with its first and last date; it closes at the first value back inside that range. A first period with no previous one is read against its own earlier runs, so a first monthly report still shows a movement inside the month.
- **Presence per run.** For each question whose answers do not name the subject in the text, the presence in each run of the period, so a finding can say in which readings the subject was named and in which it was not.
- **Missing evidence.** Answers in which the assistant says it found no source of the kind the question asks for are found by a phrase list per market language. `period` gives each question–model pair's mean with and without them, so a drop they account for is reported as missing evidence, not as a change in what is said.
- **Who wrote the sources.** `foils` gain optional `domains`. Each cited domain is owned, a foil's, or third party; per dimension, the share of answers citing a foil's pages and the foil pages cited most.
- **Presence changes.** For each question whose presence changed, the domains cited by the answers naming the subject in this period and by no answer in the previous one, and the reverse.
- **`report/INSIGHTS.md`.** One entry per insight: what it shows, the period figures it rests on, how a finding states it, its limit, with examples on the fictional oat-drink brand. `REPORT.md` points the findings and changes steps to it.
- **`adopt`** asks for the foils' domains and for the current and outdated terms of the facts that carry a figure or a name (prices, fees, people in charge).

**Tasks:**
- [x] Test: unit — fact currency: current, outdated and both, per model and per run, terms folded like aliases
- [x] Test: unit — sources behind an outdated fact and behind low scores: the five domains cited by most answers of each group, ties broken by name, each with its share in the opposite group
- [x] Test: unit — readings: three rounds with one source list are one reading, three different lists are three
- [x] Test: unit — episodes: three consecutive daily values outside the range of the earlier runs open one, two do not, fewer than five earlier runs open none; one that returns inside the range is closed with its dates; a first period is read against its own earlier runs
- [x] Test: unit — presence per run on an unbranded question: named in the last two of four weekly runs
- [x] Test: unit — missing evidence: phrase match in `en` and `it`; a pair's mean with and without the matched answers
- [x] Test: unit — domains split into owned, foil and third party; foil share per dimension
- [x] Test: unit — a presence change lists the domains new and lost in the answers naming the subject
- [x] Test: unit — `check` accepts each new figure taken from the period file and refuses one that is not in it
- [x] Implement in `period`, `adopt` and `check`; write `report/INSIGHTS.md`; update `REPORT.md`, `ADOPT.md` and ARCHITECTURE.md
- [x] Test: unit — `purpose` states each project's questions, assistants and how often they are asked when the projects of a study differ
- [x] Test: unit — `themes` lists together the dimensions that share an origin, the origin written once
- [x] Test: unit — `scoring` states a rubric shared by several questions once, for those questions, with all five anchors
- [x] Implement the three in `method`
- [x] Test: unit — a summary section: after the method sections in a first report, first in a later one; `check` refuses it with its marker left, with a figure that is not the period's, or with an excerpt
- [x] Implement the summary in `method` and `check`; a `REPORT.md` step to write it last, three to five plain sentences, each with its figure; ARCHITECTURE.md §Sections and §Order
- [x] Test: live — the first report on a real adopted project with several weeks of runs states the insights its history contains; the project is named by an environment variable
- [x] Commit

**Done when:** on a fictional history built to contain each pattern, the period's material lists every insight above with its figures, a report that states them passes `check`, and a first report on a live project passes `check` with them.

**Deviations:**
- Sources behind a fact or a score: the five domains cited by most answers of each group, listed only when both groups of a pair cite a source; the selection by difference listed twenty or more domains and picked up one assistant's homonym sites.
- An episode stays on one side of the range (a jump across ends it as a switch) and uses the assistants every run of its series has; missing-evidence phrases are anchored on the assistant's own search and exclude third-person subjects.
- Added during the milestone: one `purpose` line per project when settings differ, shared origins and shared rubrics stated once, and an `In short` summary section.
- `check` keys findings by project and dimension, reads a fact term inside «» as text, and verifies a count before a verb of citing.
- Suite run under Python 3.14 and 3.11; 3.10 is not installed on the development machine.

## M2c: A first report on a monitor younger than its report interval compares the two halves of its period ✅

**Why:** A monitor started less than one `report_every` interval before its first report has no earlier interval to rebuild, so its `changes` section says this is the first measurement. A client shown the first readings when the monitor started reads the first periodic report for what moved since then, and a first monthly report on three and a half weeks of runs can hold a fact whose current value rose and fell, an assistant whose score on a question dropped a point, or unbranded questions that gained and lost the subject, while its `changes` section says "first measurement".

**Approach:** Applies only to a first report with no run before the period's interval, the case where `period` now tells the operator there is no earlier period. When the period's runs span at least 14 days, `period` splits them at the midpoint between the first run's start and the report's date and compares the second half with the first by ARCHITECTURE.md §What counts as a change, with the thresholds for a single previous period (0.5 points, 20 percentage points): dimension, project and question means, verdicts, presence per question, fact currency, new and lost domains. A half is a period built like a rebuilt one, `"half": "first"` or `"second"`, written to `history/periods/` and given no report; building the first report again replaces both. The `changes` section names the two halves and their dates, and when a change has an episode (M2b) it states the episode's first date. The episodes, fact currency and presence per run for the findings still read the whole period. Under 14 days the section stays the first measurement. Later reports compare with the whole first period, never with its halves.

**Tasks:**
- [x] Test: unit — a first report on a fictional monitor started 24 days before it: two halves split at the midpoint, compared with the single-previous-period thresholds, a dimension that moves by 0.5 and one that moves by 0.4, a question that gains the subject by 20 points and one by 10, a fact whose current share moves; under 14 days the first measurement; with an earlier interval the rebuilt periods, unchanged
- [x] Test: unit — the `changes` section names the halves and their dates, and states an episode's first date beside the change it explains; `check` refuses a halves report whose section names no halves, and accepts the figures of both halves
- [x] Test: unit — the second report compares with the whole first period; the halves are not read as earlier periods
- [x] Implement in `period`, `compare` and `check`; update `REPORT.md`, `ADOPT.md` §1 and §7 and ARCHITECTURE.md §Periods
- [x] Test, then implement: the halves split at the midpoint between the first run's start and the end of the report's date
- [x] Test, then implement: a verdict change is listed only when the pair's mean also moves by the change threshold (0.3 points, 0.5 with a single previous period), in every comparison; `change_rule` (en, it) and ARCHITECTURE.md §What counts as a change updated
- [x] Test, then implement: the new and lost domains, and the domains of a presence change, ranked by the answers citing them, five per list, ties broken by name; "1 answer" in the material
- [x] Test, then implement: the line naming the halves states each project's runs and answers in each half, and `check` still requires it; the material's halves header gives dates
- [x] The project mean and fact currency stay compared in every comparison
- [x] Review fix, test first: an episode stands beside a change only on the side of its move and running in the later side of the comparison
- [x] Review fix, test first: the halves split the whole period's kept runs by time, so a criteria change drops its old answers from both halves
- [x] Review fix, test first: a project with runs in one half only is not compared and is stated; with no project in both halves the report is the first measurement
- [x] Review fix, test first: on a halves report the material says first and second half where a later report says previous and this period
- [x] Review fix, test first: every design change dated inside the period is stated on a halves report, inside the first half and across the split included
- [x] Review fix, test first: README says what the halves can date with weekly runs; ARCHITECTURE.md says the domain cap is five per list across all dimensions and projects
- [x] Review fix, test first: Italian date phrases elide before 8 and 11 and write the first of the month as 1°, through one helper
- [x] Review fix, test first: `check` refuses a report whose half file is missing; `period` deletes only the halves of the date it builds
- [x] Second review, test first: a dimension the earlier side never asked is new, with its design line; only one whose questions the earlier side dropped is a new baseline
- [x] Second review, test first: a dimension archived inside the first half is stated on a halves report
- [x] Second review, test first: on a halves report, assistants added or removed come from the recorded versions, and from half against half for runs older than every version
- [x] Second review, test first: the assistants a halves comparison rests on are said to be present in both halves
- [x] Second review, test first: the material's halves metric lines name the halves, "1 run" in the counts, episodes timed against the split instant, an episode note printed once under its question
- [x] Test: live — a live project's first report: its `changes` section compares the two halves and passes `check`
- [x] Commit

**Done when:** a fictional monitor three and a half weeks old gets a first report whose `changes` section compares the second half with the first and passes `check`; a live project's first report does the same.

**Deviations:**
- After the first dry run: the split is the midpoint to the end of the report's date; a verdict change needs the pair's mean to move by the change step, in every comparison; the new and lost domains and a presence change's domains keep the five cited by most answers per list; the halves line states each project's runs and answers; the project mean and fact currency stay compared in every comparison (`comparison.projects`, a question's `current_share` on presence's thresholds).
- Reviews of the diff: the halves split the period's kept runs by time and compare per project (a project in one half only is stated and not compared; with none in both, the first measurement); they state every design change made inside the period, a dimension archived inside the first half included, assistants from the versions `detect` recorded and half against half for runs older than every version; an episode stands beside a change only on its side and when its last run starts after the split, once, under its question; a dimension whose questions the earlier side dropped for a criteria change is a new baseline, one it never asked is new.
- The halves are `<date>.first.json` and `<date>.second.json`, replaced only when that date is built; `check` refuses (exit 2) a report whose half file is missing; the comparison keeps `previous` null and gains `halves`; episodes gain `first_at` and `last_at`.
- The halves get their own changes marker, and `check` requires the line `method` wrote naming them; Italian dated sentences elide before 8 and 11 and write the first of the month as 1° through one helper (`i18n.phrase`); ADOPT.md §1 is the connection step, so its §6 cadence bullet was updated with §7.
- Existing tests updated for the new behaviour: `test_three_reports` asserts the halves line, `test_insights_period` fills the new marker, `test_rebuild` keeps its no-earlier-period case with two weeks of runs, `test_method` pins the title with 1°.
- Open: a dimension added inside the first half is compared between the halves and stated only by its questions' creation line, not as a dimension added.

## M2d: Export each report's figures as chart tables for a deck ✅

**Why:** a report is often presented as a deck, and the figures a deck shows as charts (a dimension profile in two periods, a fact's current share run by run, the subject's presence run by run, the sources behind a fact, the score by assistant) are in the period files, partly not in the report. Copying them by hand each month is slow and lets a figure drift from the checked one.

**Approach:** `monitor.py charts --study S --date D` reads the period file of `D` (and its comparison, or its halves) and writes `reports/D.charts.md`: one `:::chart` block per chart in md2's syntax (a Markdown table under a `:::chart <type>` line), each with a heading saying what it shows and the period or halves it covers, figures rounded as `check` rounds them. Charts:
- **Profile:** per project, a `radar` of the dimension means, one series per period compared (the previous period and this one, or the two halves; one series on a first measurement), and a `bar` with the same values.
- **Fact currency by run:** per question with `current` terms, a `line` of the share of the answers stating a current term, one point per run.
- **Presence by run:** per question whose answers do not name the subject in the text, a `column` of the share of answers naming it, one column per run.
- **Sources behind a fact or a score:** per pair of groups the material lists, a `bar` with two series, the share of each group citing each of the five domains.
- **By assistant:** per project with more than one assistant, a `bar` of each dimension's mean by assistant.
A chart with no data is left out and listed on stdout. The file is for the operator's deck; the report does not include it. `REPORT.md` gains a last optional step pointing to it; README and ARCHITECTURE.md describe it.

**Tasks:**
- [x] Test: unit — on a fictional study with two periods: the radar and bar of each project carry both periods' dimension means; on a halves report the two halves; on a first measurement one series
- [x] Test: unit — the line of a fact's current share has one point per run with the period file's values; the presence columns one per run; the sources bars the five domains with both groups' shares; the assistant bars one series per assistant
- [x] Test: unit — every value in the file equals the period file's figure as `check` rounds it; a chart with no data is omitted and listed; the output parses as md2 `:::chart` blocks (type line, table, closing `:::`)
- [x] Implement `monitor.py charts`; `REPORT.md` optional last step; README; ARCHITECTURE.md
- [x] Test: live — a live study's chart file for its latest report holds a profile radar per project and the fact-currency line
- [x] Review fix: a fact line with a 0% run is drawn on a raised axis by md2 (zeros pushed to the floor); fix md2's line axis to include 0, or emit a column (fixed in md2; `line` kept)
- [x] Review fix: a by-run chart with one run is empty in md2 (N−1 segments); omit and list it, or draw a column
- [x] Review fix: two runs on the same day get the same label; add the time when a day repeats
- [x] Review fix: the profile series are comparison means on shared assistants and questions; the heading names them when they differ from the period's figures; unit test for that case
- [x] Review fix: the live test expects a radar per project with 3–12 dimensions asked, the code draws one for 3–12 with a value; align; its md2 check counts chart divs only
- [x] Review fix: headings use the project's own run span, not the whole period's; collapse whitespace in titles
- [x] Re-review fix, test first: series labels use the bounds the report prints (halves, previous period, period), a project's own run days only in its heading; the live test expects a line where the fact is stated in two runs or more; a line left out says in how many runs the fact is stated; singular notes for one assistant or one question; same-day times in UTC
- [x] Commit

**Done when:** `monitor.py charts` on a live study writes a chart file whose figures match its period file, and md2 renders every block in it.

**Deviations:**
- The profile's two series are each compared dimension's comparison `mean` (`previous`, `now`), on the questions and assistants both sides share, so they match the changes section; a dimension not compared is left out and listed; when that basis differs from either side's own (an assistant added or removed, a question not comparable), the heading names the assistants and the questions left out.
- Sources: one bar per pair of groups, rows the union of the two groups' five domains (up to ten), each with both groups' shares.
- md2 reads an empty cell as 0, so rows without a value (a run with no answer stating the fact, a dimension without a figure) are left out and listed, like a chart with no data; a chart by run needs two runs with a value (stdout says in how many the fact is stated) and the radar 3 to 12 dimensions, otherwise it is left out and listed (the bar keeps the dimensions).
- Series carry the bounds the report prints (the period, the previous period, the two halves); a project whose runs start or end on other days has its own first and last run days after its name in the headings; run labels are the start day in UTC, with the UTC start time where two runs share a day; the basis notes are singular for one assistant or one question.
- Headings, titles and series labels are in the report's language (`i18n.CHARTS`); the command's own output is in English, for the operator.

## M2e: The comparison keys each dimension by its project ✅

**Why:** found while executing M2d: `compare.py` keys the comparison's dimensions by dimension key alone, so when two projects of a study share a key, one overwrites the other and the first project's dimension is reported as not compared, in the changes section and in the charts.

**Approach:** key the comparison's dimensions, verdicts and presence changes by project and dimension key, as `check` already keys findings; read them so in `period`'s material, `check` and `charts`.

**Tasks:**
- [x] Test: unit — two projects sharing a dimension key are both compared, in the material, `check` and the charts
- [x] Implement in `compare.py`, `period.py`, `check.py`, `charts.py`; ARCHITECTURE.md
- [x] Commit

**Done when:** a fictional study whose two projects share a dimension key gets both dimensions compared.

**Deviations:**
- `adopt` and `detect` already keep dimension keys unique across a study; two projects share one only when a dimension archived at adoption is restored after another project took its key, and the test builds that path. Its question keys are shared too, so the material reads question texts by project as well.
- The comparison's `dimensions` are `{project: {dimension key: entry}}`, schema `period@2`; `check` and `charts` read a `period@1` file (keyed by dimension alone, each entry naming its project) through `compare.dimension_entries`, so earlier period files are read, not rebuilt.
- The material names a dimension with its project only when another project shares its key or name, so a study whose projects share no dimension key or name gets the same material; design changes take dimension names from their own project, without it.
- Open: in the collision case themes stay keyed by dimension key across the study (`method`, `adopt`, `detect`), so the restored dimension shows the other project's theme; a collision implies names with the same slug, so the impact is small.
- Tests reading the comparison's raw shape now read it per project (9 files), and `test_period` expects `period@2`.

## M2f: An episode's close is one run, not the state after it ✅

**Why:** `INSIGHTS.md`'s example wrote an episode's close as a span ("from 9 October they were back inside that range"), so a finding written after it can say that the current fact prevailed "only" during the episode while later runs of the period state it in half or all of the answers. The close is the first run back inside the range; the runs after it are not described by it.

**Approach:** `INSIGHTS.md`'s example states the close as one date ("on 9 October it was back inside that range") and the rule says the runs after the close are read from the by-run figures, and that "only" is not written about an episode when a later run of the period lies on the same side. `period`'s material prints, under each closed episode, the later runs of the period that lie on the episode's side, with their values, so the finding can state them. `check` refuses "only" (and "solo" in Italian) in a sentence that names a closed episode's dates when the material lists such a later run.

**Tasks:**
- [x] Test: unit — the material lists, under a closed episode, the later runs on its side with their values; none when there is none
- [x] Test: unit — `check` refuses "only"/"solo" beside a closed episode's dates when a later run lies on its side, and accepts it when none does
- [x] Implement in `period.py` and `check.py`; `INSIGHTS.md` example and rule; `REPORT.md` step 7
- [x] Commit

**Done when:** on a fictional history with an episode and a later run on its side, the material lists that run and `check` refuses a finding that says the measure was high only during the episode.

**Deviations:**
- A closed episode always carries `later` (the runs after its last run on its side of `range`, each `date` and `value`; `[]` when none); a switch-ended one carries none. The later values are citable figures, and `check` refuses (exit 2) a period whose closed episodes lack the key, built before this milestone.
- The rule reads a clause rather than a sentence: a word for "only" (only, solely, exclusively, just; solo, soltanto, solamente, unicamente, esclusivamente) before the episode's span or its first, last or close date, with no `, ; : . ! ?` between them and the date within about 40 characters; quoted text is not read and a paragraph's lines are joined first.
- "Only" is accepted when the sentence names every later run of the episode; a finding is read against its own dimension's episodes, the summary and the changes against all of them.
- Left for a later item, from the review: "just" or "solo" followed by a number ("just 3 of 12") is refused although it makes no claim about the episode; a decimal comma or point ends the clause, so "only to 4.5 from 14 to 16 October" passes; the 40-character reach misses longer clauses; a «» quote holding a full stop is split before it is stripped; later runs named as "21 and 24 October" are not all read; a span in another month is refused.

## R0: The deny-list lives outside the repository ✅

**Why:** `tests/python/test_no_real_names.py` keeps the denied names as unsalted sha256 digests of lowercased words. A guess can be tested against them in seconds, so the public history discloses the names it protects. Every commit also carries the author's personal email. The history is rewritten while the repository stays public, and the email replaced by the GitHub noreply address.

**Approach:** the test reads the digests from a file outside the repository, named by `SKILL_DENYLIST` or, when unset, `~/.config/skill-denylist/digests.txt`; a line is either a 64-character digest or a name, normalised and hashed as before; `#` starts a comment. With no file the name check is skipped and the token and path checks still run. The digests move to that file. `git filter-repo` removes every digest the file ever held from all commits and maps the author email to the noreply address; main is force-pushed. The repository's CLAUDE.md states that the list is never committed, in any form.

**Tasks:**
- [x] Test: unit — the name check reads digests and names from the file `SKILL_DENYLIST` names, reports a hit as `path:line`, and is skipped when the file is missing while the token and path checks still run
- [x] Implement in `test_no_real_names.py`; move the digests to the local file; CLAUDE.md rule
- [x] Rewrite the history: digests removed from every commit, author email mapped to the noreply address; force-push main; a fresh clone holds none of the digests and no personal email
- [x] Commit

**Done when:** a fresh clone of the public repository contains none of the digests and no personal email in any commit, and the test still fails on a planted denied name when the local file exists.

## R1: The README describes what works, for someone who has never seen the skill ✅

**Why:** the README presents the planned routes (`brief`, `design`, `setup`, `snapshot`, scheduled reports) as working, and a newcomer cannot get from it to a first report. DEVPLAN.md, CLAUDE.md and the README point to skills that are not public.

**Approach:** the README opens with what works (`adopt`, `report`, `charts`) and its walk-through goes adopt → report on a fictional study; the planned routes move under "Planned". It adds prerequisites (Python 3.10+, with the macOS note; the Sentl MCP server), the answers `adopt` asks for, a sample report on the fictional subject, what each exit code means and what to do, how to update and uninstall, a version and a CHANGELOG, contribution and support. Notes about live studies, operator approvals and private skills leave the public files.

**Tasks:**
- [x] Test: bash — the README's routes table lists only routes whose playbook exists, outside "Planned"; every `monitor.py` command the README shows is in `monitor.py --help`
- [x] Test: unit — the sample report passes `check` against a study rebuilt from the test fixtures
- [x] Sample report in `examples/`, generated by the pipeline on the fictional fixtures (adopt → ingest → period → method, findings and summary written as REPORT.md says, `check` passing)
- [x] README restructured for a newcomer; CHANGELOG.md with 0.1.0
- [x] Public files cleaned: no live study, internal approval, other repository's milestone id or private skill in DEVPLAN.md, ARCHITECTURE.md, CLAUDE.md or the README
- [x] Review fixes, test first: fact terms, an episode's dates and missing-evidence answers in code and tests moved to the fictional oat-drink world; the private-skill grep dropped; README (release link, `claude mcp add --scope user`, skill paths, server name, `install.sh` first, md2 linked, no report on Codex, claude.ai and ChatGPT until Sentl offers a run export); the sample's dimensions section without the repeated theme name; CLAUDE.md, ARCHITECTURE.md, CHANGELOG wording
- [x] Commit

**Done when:** a reader with a Sentl account and an assistant can go from the README alone to a first report, and no public file names a private skill or a live study.

**Deviations:**
- The sample is an English report on a fictional project built in `tests/python/sample_study.py` from the fixtures' universe (Avenello, Avoria, `.example` domains, Acme Chat and Orbit Reason), not the Italian fixture projects, so a newcomer can read every excerpt: three dimensions (a fact with a current and an outdated value, a question naming no brand with a competitor, a steady one), 14 daily runs of three rounds, weekly cadence. Its first report compares with a week rebuilt from the earlier runs and shows fact currency, episodes, the sources behind the fact and the score, readings, presence by run, who wrote the sources, two verdict changes and a new domain; it has no missing-evidence insight. `python3 tests/python/sample_study.py <folder>` builds the study to rewrite the sample.
- The sample's `check` runs in a unit test (`test_sample_report.py`), since the study is rebuilt from the Python fixtures; the test also requires `examples/avenello-report-2026-10-14.charts.md` to equal what `charts` writes. A changed quote in the sample fails it (checked by mutation).
- The bash checks in `test_structure.sh`: the routes table outside "Planned" lists exactly the routes with a playbook; a `sentl-monitor <route>` in a code span outside "Planned" has a playbook; every `monitor.py` command and option shown in a code span or after `python3` is in `--help` (an unknown command, an unknown option, a planned route in the table and a planned route invoked each fail, checked by mutation); the sample links exist; the new sections, an exit-code row for 0–6 and 130, and a CHANGELOG entry for 0.1.0. After review the check for private skill names was dropped: the deny-list file outside the repository guards them.
- The R3a support table moved from "Install" to "What works today", and `--uninstall` to "Update and uninstall"; `test_structure.sh` reads them there, with `claude plugin update` and `claude plugin uninstall`, whose forms their `--help` confirms. `test_halves.DocsTest` anchored on the old walk-through; it now requires "daily" in every README sentence that dates a movement.
- Removed from the README: the costs and keyword-data sections (planned routes only), the relation to other skills, the planned files in the layout. "Who it is for" is in the opening paragraph. The claude.ai row says the zip is built to claude.ai's skill limits, since no install there is recorded.
- Cleaned: DEVPLAN.md (decisions, phase D, out of scope, M1, M2, M2b, M2c, M2d, M2f, R0, R2, R3, R3b, R3c, R3d, M3, M4, M7), ARCHITECTURE.md (the catalogue's origin, the pack size, A1, A3, and two matching examples replaced by other fictional values that the code handles the same way), CLAUDE.md (related skills removed, forge-flow's repository named) and INSIGHTS.md's missing-evidence example. The status line is unchanged. Left as they are: the live test tier's descriptions and the skill's own rule that writes need the operator's go.
- Review fixes, test first. Code and tests: the fact terms in `test_insights.py` and `insights.py` are oat-drink prices (£2, £2.10, €1, €1,99); the span tests' episode runs 2–8 October, closed on the 9th, with later runs on the 11th and 15th, as `check.py`'s comments and INSIGHTS.md's example now do (6–8 October, closed on the 9th, later runs on the 11th and 15th); the missing-evidence phrases in English and Italian, the product sentences beside them and the Italian fixture `NO_DATA` speak of oat sourcing, lab tests, cartons and Avenello's plant, each hitting the same patterns as the sentence it replaced; `test_insights_history` moves the current price to 8–10 October and the missing evidence to 12 October, and its dates were checked against the period file; ADOPT.md's business-audience example is café owners. A grep for the reviewer's list of strings finds none.
- Review fixes, generator: a theme whose label is its dimension's name (every adopted study) is written as its origins alone, "**Nutrition**, from issues the client raised.", in English and Italian (`from_origins`); the sample report was regenerated and passes `check`.
- Review fixes, docs: README `claude mcp add --scope user`, `install.sh` first for Claude Code, each install's skill folder (the plugin's from `claude plugin list --json`) and the commands written with it, the server name as Sentl's setup page gives it and the tools found by suffix, a sentence per host on no report until Sentl offers a run export, the release link working once v0.1.0 is released, "Every assistant at once" split from "Check the install", md2 linked in README and CHANGELOG; CLAUDE.md states what works and what is planned and the deny-list rule; ARCHITECTURE.md says `catalogue.md` arrives with M4; the status line no longer counts the live projects read. `test_structure.sh` checks each README item.
- Open: `method` lowercases an origin's label inside a sentence, so a dimension from Google searches reads "(google searches)", as in the sample report.
- Counts, under Python 3.14 (whole suite) and 3.11 (unit tier): unit 470 → 475, structure 55 → 92, skill 94, install 119, package 85, the package suite on a committed copy of the working tree.

## R5: A theme's origins keep their capitals mid-sentence ✅

**Why:** the dimensions section names each theme's origins inside a sentence, and `method` lowercases the whole label, so a report reads "from google searches" or "da ricerche su google".

**Approach:** `i18n.ORIGINS_INLINE` holds the mid-sentence form of each origin in each report language, with proper nouns kept ("Google searches", "ricerche su Google"); `method` uses it instead of lowercasing the heading form. The sample report's line is corrected to match.

**Tasks:**
- [x] Test: unit — a theme found through Google searches reads "Google searches" in English and "ricerche su Google" in Italian in the dimensions section; every origin kind has an inline form in every language
- [x] Implement in `i18n.py` and `method.py`; sample report
- [x] Commit

**Done when:** no report writes a proper noun of an origin in lower case.

## R2: Sentl's responses are checked against what the skill expects ✅

**Why:** read-only probes showed that a change on Sentl's side gives wrong figures with exit 0 (scores on another scale, renamed sources or rubric fields) or a Python traceback with exit 1, the code that means `check` found problems. The run listing has no paging and no script reads it.

**Approach:** one module states the fields, types and ranges the skill reads from each Sentl tool (scores 1–5 or null, the known statuses, sources as url and title); `adopt`, `detect` and `ingest` refuse a response that does not match, naming the field, with exit 5. Any other unexpected error exits 6 with a one-line message. A new `monitor.py runs` reads the saved run listing, prints the runs to fetch for the report, and warns when the oldest listed run is newer than the window's start. An unknown status is reported as such, apart from runs not final yet. A question or dimension whose id changed but whose text is identical to a retired one is linked to it. The playbooks say what to do when Sentl answers with an internal error.

**Tasks:**
- [x] Test: unit — each probed change (score scale, renamed field, wrong type, missing timestamp, unknown status) exits 5 naming the field; an unexpected error exits 6
- [x] Test: unit — `runs` lists the runs of the window and warns on a listing that does not reach its start; a renumbered question with identical text keeps its comparison
- [x] Implement; playbooks and SKILL.md exit codes
- [x] Review fixes, test first: a partial or missing rubric accepted; a timestamp without a zone read as UTC; another tool's file and a missing file exit 2; `runs` lists only the window's open and unseen runs; the adopt fallback list without the latest run; copied fields not type-checked; Ctrl-C exits 130 and `--debug` works before the command; never-seen statuses worded as listed apart
- [x] Dry run on a copy of a live study: re-ingested runs give period files and a check result identical to HEAD's
- [x] Commit

**Done when:** none of the probed changes produces a report or a traceback.

**Deviations:**
- `runs` without `--project` names the latest completed run by start time, and the ones to try after it, for `adopt`; it needs no study folder. ADOPT.md step 4 uses it.
- The schema reads `pending`, `queued` and `running` as not final yet; none was seen live (A2). `ingest` refuses any other status with exit 5, where it exited 3; `runs` lists it as never seen and does not fetch the run. The results of a run not final yet are read for `id` and `status` only.
- `period` and `method` also check the saved `list-ai-models` response (exit 5).
- A file holding another tool's response (that tool's top-level key) exits 2 naming the tool, and so does a missing or unreadable file, where both exited 6 or 5 before review; exit 5 is for the right tool's response in a shape the skill does not read.
- `runs` requests again every unavailable run the listing shows as completed, inside the window or not, as ARCHITECTURE.md §Where state lives says, and points to a run already saved in `inbox/`. Its warning cannot tell a cut listing from a project with no earlier run, so it names both; a first report on a project younger than five intervals always gets it. Runs not final yet and statuses never seen are listed only inside the report's window, or with no start time; the adopt view's fallback list starts after the latest run.
- Renumbering is read against the latest version only: a dimension is linked by its name to one whose id is gone, then a question by its normalized text to one of the same dimension whose id is gone. `renumbered` and `dimension_renumbered` are recorded in the version, so the binding takes the new ids, and not in the lineage. A question moved to another dimension under a new id stays created and retired.
- A rubric may be null, empty or partial, each anchor a text or null, since Sentl does not require the anchors; a list or a key outside 1–5 is refused. `method` prints a null anchor as empty, and a null `label` is stored as empty. `label` may be null and `additional_instructions` absent.
- `parse_time` reads a time without a time zone as UTC, so `runs` and `ingest` no longer exit 6 on one. This takes over R4's item on naive timestamps; R4's text is left as it is.
- Fields the skill only copies into the run snapshot (`trigger`, `finished_at`, `error`, `sentiment`) take any value; a source's `title` is optional, and `sources: null` is read as no source.
- `--debug` is accepted before or after the command; `SENTL_MONITOR_DEBUG=1` does the same. Ctrl-C exits 130 with one line. ARCHITECTURE.md gains §Responses from Sentl and gaps G18 (errors that say what failed) and G19 (run statuses documented); README's command list names `runs`.
- Suite run under Python 3.14 and 3.11: 326 tests before, 389 after.
- Dry run on a copy of a live study, deleted afterwards: its saved runs re-ingested, `period` for its report date and `check` give period files, material and check output byte-identical to HEAD's and to the study's own period files; the saved project, listing and models files pass the schema.
- Open: `get-project-tool` returns `organization` as an object (`id`, `slug`, `name`), which `adopt` copies into `study.json` and `sentl.json` as it is, where ARCHITECTURE.md shows the slug; the schema does not read it.

## R3: Every host: Claude Code, opencode, Codex, claude.ai and ChatGPT

**Why:** the skill relies on Claude Code saving large tool results to a file; it is to be installable and usable in Claude Code, opencode, Codex and above all the claude.ai and ChatGPT web clients, where results are not saved to a file and the sandbox does not keep files between conversations. A run of 39 answers is about 250,000 characters; a monthly report reads 4 to 150 runs, more than a web conversation holds.

**Approach:** split in parts: R3a distribution and install, R3b the study carried as a pack on web clients, R3d the data paths that need Sentl's changes, R3e host verification. R3c, a read-only fetch from the script with a token, was declined: the scripts keep calling no Sentl endpoint, and Codex waits for R3d. R3a and R3b need nothing from Sentl; R3d waits for Sentl's read-side changes, requested on 2026-10-19.

**Tasks:**
- [x] Design
- [ ] R3a, R3b, R3d, R3e done

**Done when:** every host in the README's support table is backed by a recorded run on the released version.

## R3a: Install on every host from one repository and one zip ✅

**Why:** claude.ai refuses a description over 200 characters, the Claude Code plugin format expects skills under `skills/`, Codex and opencode read `~/.agents/skills`, and web users install from a zip.

**Approach:** the payload moves to `skills/sentl-monitor/` (after R2 lands). SKILL.md gets a 165-character description, the routes and trigger phrases in a `## When to use` section, `license`, `compatibility` naming the hosts, `metadata.version` as the one version source. `tools/build_zip.py` builds `dist/sentl-monitor.zip` from the tracked payload files, deterministic, with the skill folder at its root and LICENSE inside; `release.yml` attaches it and its sha256 to each GitHub release under fixed names. `.claude-plugin/marketplace.json` and `plugin.json` (skill only); `agents/openai.yaml` with the display fields and the Sentl MCP dependency. `install.sh --host claude|agents`, detection of installed hosts, `--uninstall`, no more `~/.config/opencode/skills`. `monitor.py doctor` and `--version`. README install section per host and a support table that names a host only after a recorded run (R3e).

**Tasks:**
- [x] Test: bash — frontmatter: name equals the folder and matches the spec, description ≤ 200 with no `<` or `>`, compatibility ≤ 500, version present; LICENSE in the payload equals the root one
- [x] Test: bash — `build_zip.py`: one root folder `sentl-monitor/`, no `__pycache__`, `.pyc` or test file, two builds byte-identical, a frontmatter over a limit refused; the extracted copy runs `monitor.py --help` and `doctor`
- [x] Test: bash — `install.sh --host claude`, `--host agents`, detection with fake hosts in a temporary HOME, refusal with none detected, `--check` listing every install and its version, `--uninstall`, an old `~/.config/opencode/skills` install removed after the prompt
- [x] Test: bash — marketplace and plugin JSON parse, name and version equal SKILL.md's; `claude plugin validate .` when `claude` is on PATH
- [x] Test: unit — `doctor` reports Python version, a writable study folder, a sandbox path as not lasting; `--version` prints SKILL.md's version
- [x] Implement the move, SKILL.md, `build_zip.py`, the workflows, the manifests, `agents/openai.yaml`, `install.sh`, `doctor`; README install section and support table
- [x] Review fixes, test first: `install.sh` refuses a target that is a file or a link to one, and a target that is, holds or lies inside the payload (symlinks resolved); `doctor` treats a host with `/mnt/user-data` or `/mnt/data` as a sandbox; the trigger phrases back in the description; `build_zip.py` refuses uncommitted payload changes without `--allow-dirty`; actions pinned to commit SHAs, `contents: write` on the release job only; README's CLI forms checked against `--help`, Codex's server named, ChatGPT's skill support stated as OpenAI documents it; `short_description` within 64 characters
- [x] Commit

**Done when:** a tag produces a release whose zip uploads to claude.ai as a skill, `/plugin install` and `install.sh --host agents` install it, and the suite passes on Python 3.10 to 3.13.

**Deviations:**
- The version starts at 0.1.0: the design left it to R1, which has not run.
- The description (183 characters) names the trigger phrases: AI visibility, GEO/AEO monitoring, LLM reputation reports. "When to use" only chooses the route and repeats no wording of the Routes table, which a test checks. `plugin.json` and the marketplace entry carry the same description.
- `compatibility` (366 characters) states what is known today: tested in Claude Code; opencode and Codex install it, not tested there yet; claude.ai and ChatGPT need code execution, and reports there wait for Sentl's run export. It does not mention the pack file, which R3b has not shipped. The Owner or Admin role for writes moved into the body's rule on writes.
- One reader, `sentlmon/frontmatter.py`, reads the YAML subset SKILL.md uses (plain, quoted, folded and literal values, one nested mapping); `monitor.py --version` and `build_zip.py` both use it. The bash test reads the frontmatter with its own parser. `--version` prints the bare version, and "unknown" when the frontmatter cannot be read, so no other command fails on it.
- `build_zip.py` reads the working tree, so it refuses a payload with changes not committed (edited, staged, deleted or untracked files, from `git diff HEAD` and `git ls-files --others`; ignored caches do not count), naming each file; `--allow-dirty` builds anyway for a local try, leaving out a deleted file. It takes each file's mode from git: `monitor.py` is now tracked as executable and gets 0755, every other file 0644. The zip also holds directory entries, dated and moded the same way. Besides the design's limits it refuses a name holding "claude" or "anthropic" and a payload LICENSE that differs from the root one; a refusal exits 2. Caches and test files are left out with a line naming each. `--out` chooses the folder (default `dist/`). The package tests build from a committed temporary copy of the repository, so they do not depend on what the working tree has not committed.
- `doctor` has no `--network` check and no downloads line: R3c was declined and R3d has not started, so the scripts make no network call. A host where `/mnt/user-data` or `/mnt/data` exists is reported as a web sandbox whose files are deleted when the conversation ends, and so is a study folder on it, wherever it lies; the folder list is a parameter, so the tests need no real `/mnt`. A sandbox is reported and exits 0. A missing study folder that can be created under a writable parent exits 0; a folder that is not writable, a file, or a path that cannot be created exits 1. On a Python older than 3.10, `monitor.py` stops with one line and exit 2 before loading its other modules.
- Workflows: every action is pinned to a full commit SHA with its release in a comment, `actions/checkout` v7.0.1 and `actions/setup-python` v7.0.0, the latest releases on 2026-10-19; setup-python's manifest still lists Python 3.10 for Ubuntu 22.04, 24.04 and 26.04. Both workflows grant `contents: read` at the top; only the release job has `contents: write`. `release.yml` runs the tests, refuses a tag other than `v` plus SKILL.md's version, builds the zip from the clean checkout and attaches it and its `.sha256` with `gh release upload --clobber`, creating the release when the tag has none. `test.yml` runs `tests/test_all.sh` on push and pull request, Python 3.10 to 3.13.
- The token check in `test_no_real_names.py` accepts a 40-character hex run only where a workflow step pins an action (`uses: owner/repo@<sha>`), since it is a public commit id; any other hex run is still flagged.
- The plugin entry and `plugin.json` both carry the version; neither carries `mcpServers`, and there is no `.mcp.json` (D5). `claude plugin validate .` (Claude Code 2.1.303) passes with one warning: CLAUDE.md at the plugin root is not loaded as plugin context, which is intended, since it holds the repository's working instructions.
- `agents/openai.yaml` uses only fields in the documented example (learn.chatgpt.com/docs/build-skills): `interface.display_name`, `short_description` (62 characters), `default_prompt`, and one `dependencies.tools` entry (`type: mcp`, `value`, `description`, `transport: streamable_http`, `url`). Icons, `brand_color` and `policy` are left out: there is no icon, and the default policy applies.
- `install.sh`: `--host` is repeatable, and `--host` with `--dest` is refused. Before any write it refuses a target that exists and is not a folder (a file, a link to one, a dangling link), and a target or folder to remove that is the payload, holds it or lies inside it, with links resolved through `cd -P` and, for a path not created yet, through its nearest existing parent; so `--dest` on the payload or its parent, and a `~/.claude/skills` or `~/.config/opencode/skills` linked into the repository, are refused. `--check` prints OK or DRIFT with the version for each target, every other install in the three known folders as "Also installed" with its version (exit unaffected), and the old opencode copy as DRIFT (exit 1); with no target and no install it prints DRIFT and exits 1. `--uninstall` is narrowed by `--host` or `--dest`, asks per folder on a terminal and needs `--force` otherwise, and leaves a folder that is not a sentl-monitor install (exit 1). The old opencode copy is removed on an install to a host, not to `--dest`, and a folder there that is not a sentl-monitor install is left alone.
- `tests/test_install.sh` runs each case with a temporary HOME and a PATH holding only the tools the script uses, so a codex or opencode on the machine is not detected; the cases that could delete a payload run a temporary copy of the repository; the prompt cases use util-linux `script` and are skipped without it. The zip, manifests, Codex metadata, workflows and plugin validation are in a new suite, `tests/test_package.sh`; the README's support table and install commands are checked in `tests/test_structure.sh`.
- README: the install commands are the shell forms `claude plugin install --help`, `claude plugin marketplace add --help`, `codex mcp add --help` and `codex mcp login --help` confirm; the `/plugin` slash forms are left out, since no help output confirms them. Codex's step names the server `sentinel-reputation`. ChatGPT's row and subsection say that OpenAI documents standalone skills in the ChatGPT desktop app, the Codex CLI and the IDE extension, and on the web only inside plugins, and that uploading the zip on chatgpt.com is not confirmed. The keyword-data paragraph became a subsection of Install so it does not fall under "First run". The repository layout names the new paths. The release download link answers once the first tag is released.
- ARCHITECTURE.md names no payload path and is unchanged. The deny-list test walks `git ls-files` from the repository root and needed no path change.
- Python 3.10 is not installed on this machine: the whole suite ran under 3.14 and 3.11, the unit tier also under 3.12 and 3.13. Counts: unit 393 → 415, structure 25 → 55, skill 49 → 72, install 32 → 119, package 85 (new). One unit test is skipped here (a relative path under `/mnt/data`, which this machine lacks).

## R3b: A study carried between web conversations as one pack ✅

**Why:** on claude.ai and ChatGPT the sandbox keeps nothing after the conversation, while the next report needs the versions, the report index, the latest four period files and the previous period's runs.

**Approach:** `monitor.py pack` writes a zip with a manifest (schema, skill version, last report, files with sha256) and the state the next report needs: `study.json`, `sentl.json`, versions, `reports.json`, `unavailable.json`, `last-report.json`, the latest four period files and the latest halves, the runs of the latest report's period and any ingested after it; every run before the first final report; everything with `--full`. `unpack` verifies and refuses a changed file, an unsafe path, an unknown schema (exit 5), a stale pack, another project's study. SKILL.md gains "Hosts without a lasting folder": unpack first, pack last, both files offered for download; ADOPT.md and REPORT.md say where.

**Tasks:**
- [x] Test: unit — on the fictional three-report study, the third report's period file built after pack and unpack equals the one built in the unpruned folder
- [x] Test: unit — the slim pack holds only the files listed; before a first final report it holds every run; `--full` holds every run and period
- [x] Test: unit — `unpack` refuses a file whose sha256 differs, an absolute path, `..`, a link, an unknown manifest schema (exit 5), a pack older than the folder's last report, a folder bound to other projects
- [x] Test: bash — SKILL.md, ADOPT.md and REPORT.md name `unpack` before the first command and `pack` after `check` for hosts without a lasting folder
- [x] Implement `pack`, `unpack`; playbooks
- [x] Review fixes, test first: `search-demand.json` packed; `unpack` all or nothing (staging folder, a non-folder inside a path refused, writes that follow no link); `doctor` first in ADOPT and REPORT, `check` reminds to pack in a sandbox, the charts offered after step 12; size caps; a non-empty folder without `sentl.json` refused; the latest period file's runs packed; redoing the latest report from a slim pack refused (exit 2); download, Project files and latest-pack wording; tests for each, and a done-when case with two projects, an archived and restored dimension, a run under the floor, an unavailable run, a detected edit, an episode and verdict changes
- [x] Second review, test first: `unpack` over an existing folder is all or nothing (staging inside the target, every destination folder checked writable before a move, replaced files backed up and restored on a failure); a read-only parent of an existing target; size caps in `pack`
- [x] Commit

**Done when:** a study packed after its second report and unpacked in an empty folder produces the same third report as the original folder.

**Deviations:**
- The default name follows the design: `<study folder name>-<last final report date>.sentl-pack.zip`, or `<study folder name>.sentl-pack.zip` before the first final report, written next to the study folder. `--out` takes a file ending in `.zip` or a folder, since the design gives a folder and the approved scope a file.
- The manifest holds `schema`, `skill_version`, `full`, `last_report` (the latest final report, or null), `final_reports`, `projects` (key and project id) and `files` (path, size, sha256). It holds no `created_at`, which the design listed: a creation time would make two packs of one folder differ.
- "The runs of the latest report's period" are those `reports.json` lists, those its period file lists (newer when the period was built again after a late run), and those it left out under the judged floor. Such a run can start before the report's last run; without it, building that period again loses its `excluded` entry. "Any ingested after it" is read as started after the latest report's last run, the window the next report reads; the time a run was ingested decides nothing.
- The cut, the runs and the halves follow the latest entry of `reports.json`, as `period` and `runs` read it; `last_report`, the default name and the staleness check use the latest final report. Before any final report the pack holds every run and no period file, since the first report builds them again.
- "The latest four period files" are those of the K = 4 latest dates among the reports and the rebuilt periods, the ones `period` compares with; a period file with no report (built, never checked) is not packed. "The latest halves" are the halves of the latest report's date; no later report reads them, so after a second report none is packed.
- `--full` holds every run and every period file. `inbox/`, `history/material/`, `reports/` and any other file are never packed, as the design says; the scope's "everything" is read as every run and period.
- A pack without `--full` serves the next report. Building the latest report's period again from it gives the same file only when that report was a first report compared on its two halves; any other latest report also reads the runs and periods before it. `period` refuses (exit 2) when a run of the previous period it reads, or of a rebuilt period it would replace, is missing from `history/runs/`; `check` refuses when a run of the period or of the previous one is missing; both say to unpack a pack written with `--full`. The period file of the date being built is not checked: tests delete a run of it on purpose to build the same first report again from fewer runs.
- `unpack` also refuses, with exit 2: a file the manifest does not list, a listed file missing, a path a pack never holds (anything but the state files, the versions and runs of the manifest's projects, and period files), an entry twice, a name with a drive letter, a backslash or an empty part, a damaged manifest, a file declared over 50 MB or 200 MB declared in all, a size in the zip that differs from the manifest's, a target where an existing part of a path is a link, a file where a folder goes or a folder where a file goes, and a target that holds files and no `sentl.json`. Every check runs before a write, and so does a check that each folder the pack writes into, or the nearest existing folder above one it creates, can be written (exit 2 otherwise). The files are then written, each created new with `O_EXCL` and `O_NOFOLLOW`, to a hidden staging folder inside the target (`.sentl-unpack-*`), so staging and destination share a file system and a read-only parent does not matter; they are moved into place one by one, each file they replace first moved aside into the staging folder. On a failed write or move the files moved aside are put back, the new files and folders removed (the target too when the unpack created it) and the staging folder removed, and the command exits 6: tests inject a failure at five points of the moves and on the fourth write, and the folder is byte-identical to before each time. A process killed mid-move is not covered: it leaves the files moved so far and the staging folder, which the empty-folder check ignores. `pack` writes its zip through a new temporary file of its own beside the target, and refuses (exit 2) a file over 50 MB or more than 200 MB in all, naming the largest files. Any manifest schema other than `sentl-monitor/pack@1`, a missing one included, is exit 5 (`pack.Unknown`); SKILL.md's exit 5 and `monitor.py`'s docstring name it. "Bound to other projects" means the folder's `sentl.json` binds a key and project id the pack does not hold, so a pack that adds a project to the folder's study is accepted. A pack with no final report is stale against a folder with one. `unpack` leaves the folder's other files as they are.
- `doctor` is the first command of ADOPT §2 and REPORT §1 in every conversation, and `unpack` the second; the bash test reads the commands run (`scripts/monitor.py <command>`), not mentions in prose. In `adopt`, the pack is written after the operator's answers, unless `report` follows in the same conversation; "after `check`" applies to `report`. `check`, passing on a host where doctor's test finds a web sandbox, prints one line saying to run `pack`, copy the report and offer both for download. The playbooks copy the report, its PDF if one was made, and the pack to the folder the host offers for download, say what to keep, keep the latest pack in the Project's files in place of the previous one, and unpack the pack with the latest date; REPORT.md offers the charts after step 12.
- Traced the files `method`, `period`, `compare`, `runs`, `check`, `detect`, `ingest` and `charts` open: besides the pack's files, `method` reads whether `search-demand.json` exists, now packed; `runs` reads `inbox/`, rebuilt each conversation; nothing reads `last-report.json`.
- `compatibility` names the pack file (435 characters). README: the command list names `pack` and `unpack`, and "First run" says to download the pack in a web sandbox and attach it to the next conversation; R1 rewrites the README.
- `test_three_reports.py`'s setup is split into `first_two_reports`, `december_runs` and `third_report`, which `test_pack.py` shares; its seven tests are unchanged.
- Dry run on a copy of a live study: the pack holds every run, since all belong to the report's period or were left out of it, and is about 2.4 MB. `period --date` of that report, run in the copy and in the folder unpacked from the pack, gives identical period, halves and material files and output; measured again after the review fixes, with the same pack, byte for byte, and two packs of the copy identical. The original folder was unchanged (its file list with sizes and times hashed before and after); the copies were deleted.
- Tests: the done-when case also runs on a fuller history (a weekly and a daily project, a dimension archived and restored, a run under the floor, an unavailable run, a question reworded in Sentl, a third period with an episode and verdict changes), and its period file, material, report and `period` output are byte-identical. `refused()` compares the contents of the whole temporary folder. Removing `unavailable.json` or `search-demand.json` from the pack, `_check_target`, the halves, the backslash, drive-letter, duplicate, size and empty-folder checks, the period file's or left-out runs, the staging cleanup, the writability check, any step of the rollback (backups put back, new files and folders removed), or the size caps in `pack` each makes a test fail (checked by mutation in a copy).
- Counts, under 3.14 (whole suite) and 3.11 (unit tier): unit 415 → 470, skill 72 → 94, structure 55, install 119, package 85. The package suite zips the files git tracks, so on a working tree where `sentlmon/pack.py` is not yet committed its three checks of the extracted zip fail on the import; it passed in full on a committed copy.

## R3c: Read Sentl from the script on a CLI host — declined

Declined: the scripts call no Sentl endpoint and hold no token. Codex is supported once R3d reads Sentl's export.

## R3d: Read runs through Sentl's export, download link and pages ✅

Depends on Sentl: the export of several runs in one file with a download link and a panel download, pages of `get-run-results-tool` with RFC 8785 checksums, `schema_version`, ids on each response.

**Why:** run results cannot pass through a web conversation; on claude.ai and ChatGPT they reach the sandbox only as a file the sandbox downloads or the user attaches.

**Approach:** `monitor.py import` checks an export (sha256, `schema_version` through R2's schema module) and writes the project, the run listing and each run's results to `inbox/` in the tools' shapes; `download` fetches a link without credentials and imports it, exit 7 when unreachable, if a script that downloads from Sentl is accepted when R3d starts; otherwise the user downloads the export and attaches it; `ingest` accepts the pages of one run and checks each page's checksum; `adopt` and `ingest` match responses by `question_id` when present, by text otherwise. Playbooks give the order: a file the host saved, an export the user attached, checksummed pages, and for small responses only, a copy written by the assistant; the report on a web host runs from the pack and the export alone.

**Tasks:**
- [x] Test: unit — `import` writes the inbox files from an export fixture; refuses a changed byte (exit 2) and an unknown `schema_version` (exit 5)
- [x] Test: unit — `download` against a local server: sha256 checked, size cap, expired link exit 7
- [x] Test: unit — page assembly: a missing page, a duplicate response, a different run header and a checksum mismatch each refused naming the page; the RFC 8785 test vector matches
- [x] Test: unit — responses with `question_id` match after a one-character change in the saved text
- [x] Implement `import`, `download`, pages in `ingest`, id matching; playbooks
- [x] Commit

**Basis (2026-10-22):** Sentl's export, its pages and `question_id` are live (tool descriptions read; the staging connector was unreachable, so no live page was fetched). A page is read as an envelope with `run` (the run header and that page's `responses`), `page`, `next_page` and `content_sha256`; the first live read corrects the fixture if the envelope differs. `download` sends no credential, accepts only `https` on a host the script lists (`sentl.ai` and its subdomains) and caps the size; it exits 7 when the link is unreachable or expired.

**Done when:** a report written from a pack and an export file, without any MCP result written out by the assistant, equals the report Claude Code writes from the same runs.

**Deviations:** pages are read as an envelope `{run, page, next_page, content_sha256}` taken from the tool's description; no live page was fetched, so the first live read may change the fixture. The report-equality check of Done-when ran as far as `ingest`: the run snapshot from pages equals the one from the whole response. A full report from an export on a web host is R3e's run.

## R3e: Each host tested before the README says it is supported

**Why:** the hosts document little about tool-result sizes, sandbox paths and Python versions; support is claimed only after a run on the host. The release is announced to Sentl users only once claude.ai and ChatGPT, the hosts most of them have, are recorded here with a pass.

**Approach:** after R6, on 0.2.0. Order: claude.ai, ChatGPT, Codex, opencode, then the Claude Code plugin install. Each run is a checklist by hand on the operator's own accounts, recorded under "Recorded runs" below with the date, the plan, the host's version, the skill's version and the outcome; the README's support table changes only on a recorded pass, in the same commit as the record. A host that fails gets a devplan item for the fix, never a smaller claim in the table. Precondition for claude.ai: the connectors to Sentl's MCP configured in the claude.ai account (production and staging) answered 404, no MCP endpoint at the URL, on 2026-10-24, while a direct HTTP connection to https://app.sentl.ai/mcp worked from this machine; the connector's URL is checked against https://app.sentl.ai/mcp/setup and corrected before the run.

**Tasks:**
- [ ] claude.ai (Pro or Max): connector answering; the release zip uploaded as a skill; `doctor` reports the sandbox; `adopt` on a project with runs; the size of a `list-runs-tool` response and of a paged `get-run-results-tool` response measured against the host's limit; `report` from `export-runs-tool` and `download`, or the attached file and `import`; `pack`; a new conversation with the pack in the Project's files; `report` again; `snapshot` end to end
- [ ] ChatGPT (Plus or Pro): whether skills, developer mode and the Sentl connector are available on the plan; where they are, the list of the claude.ai run; where they are not, the README says which plan is needed; Business, Enterprise and Edu are not claimed
- [x] Codex: `install.sh --host agents`, Sentl's MCP added (by `-c` on the command line, the same entry `codex mcp add` writes), `report` from the export. Codex's truncation limit was not measured: the run read the results through the export, so no large response passed through the conversation
- [x] opencode: install, the MCP response sizes measured, `adopt` and `report`
- [x] Codex and opencode from the command line (`codex exec`, `opencode run`), Sentl's MCP connected to M10's test account by its token: `adopt` on the test project, the size of a `list-runs-tool` and a paged `get-run-results-tool` response measured, `report` from `export-runs-tool`, `check` passed (operator, 2026-11-07)
- [~] Claude Code: the plugin install from the marketplace, `adopt` and `report`
- [ ] README support table updated from the recorded results, each in the commit of its run
- [ ] Commit

**Recorded runs:**
- 2026-11-07, Claude Code 2.1.319, skill 0.5.0: the plugin installed from the marketplace at project scope; a headless session read the skill from the plugin's folder, filled the fictional study's report from its saved files, and `check` passed on the first run. `adopt` not run through the plugin; the payload is byte-identical to the `install.sh` copy, where it ran.
- 2026-11-07, Codex 0.164.0 (`gpt-6.1-sol`), skill 0.5.0 by `install.sh --host agents`: the fictional study's report, 4 minutes, `check` passed. Not run: `codex mcp add`, the truncation limit and `report` from the export, which need the operator's login to Sentl on that host.
- 2026-11-07, opencode 1.18.32 (DeepSeek V4.1 Flash), skill 0.5.0: the fictional study's report, 1 minute, `check` passed; decks of three real studies from zero, see M23. Not run: the MCP spill and `adopt`, because Sentl's MCP is not connected on that host.
- 2026-11-07, opencode 1.18.32 (DeepSeek V4.1 Flash), skill 0.6.0 by `install.sh --host agents`, `opencode run` with Sentl's MCP as a remote server in `opencode.json` and the token read from the environment: a snapshot resumed in a new session and reported in 6 minutes; `adopt` and `report` on the test project in 5 minutes; `check` passed on both. A second, unattended invocation recorded `nothing_new` and wrote nothing. The whole `get-run-results-tool` response is 71.5 KB for 12 answers; pages of 5 are 37, 27 and 7 KB.
- 2026-11-07, Codex 0.164.0 (`gpt-6.1-sol`), skill 0.6.0 by `install.sh --host agents`, `codex exec` with Sentl's MCP given by `-c mcp_servers.sentl.url` and `bearer_token_env_var`: `adopt` and `report` from `export-runs-tool` and its download in 6 minutes, `check` passed. Unattended, `codex exec` needs `--approve-for-me`, or every MCP call is refused with "requires approval", and `sandbox_workspace_write.network_access=true` for the export's download.
- claude.ai and ChatGPT: not run, they need the operator on his accounts.

**Done when:** every host in the README's table is backed by a recorded run on the released version.

## R4: Portable across systems, time zones and languages ✅

**Why:** on Windows `detect` and `check` crash on a cp1252 console and a checkout gets CRLF in `install.sh`; the period boundaries are UTC midnights while the report date is local, and no doc says so; a report language other than `it` or `en` is refused with a message that does not say why; a timestamp without a time zone raises a TypeError.

**Approach:** the script writes UTF-8 to its output on every system; `.gitattributes` keeps `*.sh` in LF; the README states the supported systems. The docs state that periods are counted in UTC and how the report date maps to them. An unsupported report language is refused with the list of supported ones; a timestamp without a time zone is read as UTC.

**Tasks:**
- [x] Test: unit — output with non-ASCII text to a cp1252 stream; a report language outside the list is refused naming the supported ones; a naive timestamp is read as UTC
- [x] Test: structure — `.gitattributes` holds `*.sh text eol=lf` and `*.py text eol=lf`
- [x] Implement: UTF-8 output, `.gitattributes`, unsupported report language refused
- [x] Docs: periods counted in UTC in `report/REPORT.md`; README "Systems and languages"
- [x] Commit

**Deviations:**
- A timestamp without a time zone read as UTC: done in R2 (`common.parse_time`); nothing ticked for it here.
- The language check is `require_language` in `common.py`, reading the supported list from the keys of `i18n.SECTIONS`; `adopt` (on an existing study), `method` and `period` call it. A `report_language` that is not set is still the operator's to answer.
- `adopt`'s question for `report_language` and `missing_answers` read the same list.
- The UTF-8 test runs `detect --dry-run` in a subprocess with `PYTHONIOENCODING=cp1252` and `PYTHONUTF8=0`.

**Done when:** the tests pass and the README states systems, time zone and languages.

## M3: Build the theme inventory and collect search demand ✅

**Why:** The operator's process starts from themes found in the client's material and in Google searches, and the report's `themes` section needs each theme's origin and its search demand.

**Approach:** `brief/BRIEF.md` follows ARCHITECTURE.md §`brief`. `monitor.py demand` gains `autocomplete`, `volumes`, `import` and `summary` as §Search demand describes (Google suggest fetching and parsing, keyword classing; standard library): volumes come from a keyword-data MCP server whose tool names are read at run time, or from an export file; related searches are filtered for relevance; keywords are classed and never summed across classes. Without a volume source the brief carries the no-volume statement and `method` prints it in the `themes` section.

**Tasks:**
- [x] Test: unit — autocomplete parsing, prefixes with stems, partial failure exit 1 (fixtures, no network)
- [x] Test: unit — volume merge with provider, tool and date; related-search filter and dropped count
- [x] Test: unit — keyword classes; per-class volumes; `summary` per theme; no-volume statement
- [x] Test: live — one autocomplete request with `RUN_LIVE=1`
- [x] Implement `BRIEF.md`, `demand` commands, the `themes` section from `search-demand.json`
- [x] Commit

**Done when:** a fictional brief produces `search-demand.json` whose subject and component volumes stay apart, and `brief.md` with the no-volume line when no source is given.

**Deviations:**
- `demand import` merges a keyword tool's export file (CSV with a keyword and a volume column, or JSON in the `volumes` shape); it is not the top-level `import` of Sentl's run export.
- `seeds.json` carries the subject's aliases, the foils' aliases and the components' terms, because no `study.json` exists at `brief` time; ARCHITECTURE.md gives its schema.
- `volume_source` is `{providers, from, to}` instead of a single provider and period, since volumes from several sources can be merged.

## M4: Design dimensions, questions and rubrics from the themes ✅

**Why:** Steps 3–5 of the operator's process: dimensions and projects from the themes, who asks, questions as people type them, and how each is scored 1–5.

**Approach:** `design/DESIGN.md` in the order of ARCHITECTURE.md §`design`; one study project is one Sentl project. `catalogue.md` holds the dimension catalogue (question patterns, rubric anchors, the facts each dimension needs, with catalogue ids) and adds the stance and fidelity axes; the `snapshot` route (M7) picks its dimensions from it. `monitor.py validate` implements every refusal and warning listed in §`design`, including Sentl's field limits and the opposite-framing rule for dimensions with `search_lean`. `review` writes `study-review.md`. Revisions classify each changed question as `reworded`, `new_intent` or `criteria` and append to its `lineage`.

**Tasks:**
- [x] Test: unit — one fixture per `validate` refusal, one per warning, and a clean fictional study
- [x] Test: unit — additional instructions composed from instructions and dated facts within 500 characters
- [x] Test: unit — `review` prints narrative, inventory, questions, rubrics, credit estimate from tariffs
- [x] Test: unit — revision lineage: reworded keeps the key, new intent retires it
- [x] Implement `DESIGN.md`, `catalogue.md`, `validate`, `review`
- [x] Commit

**Done when:** the fictional study validates, a dimension leaning one way without its opposite question is refused, and `study-review.md` shows every section.

**Deviations:**
- `revise` is a command of its own (`--previous`, `--new-intent`, `--dry-run`) that writes the lineage; `validate` and `review` take `--models`, a saved `list-ai-models` response.
- `validate` exits 1 with the problems listed one per line (like `check`); `review` refuses an invalid study with exit 2.
- Snapshot mode of `validate` and `review` is left to M7; a snapshot `study.json` is refused with exit 2.
- `list-ai-models` carries `credits` per call (read live); the estimate covers researcher calls, not judging.

## M5: Create and update the Sentl projects through the MCP ✅

**Why:** The approved design must reach Sentl without retyping, and later edits must keep past results linked to their questions.

**Approach:** `setup/SETUP.md` follows ARCHITECTURE.md §`setup`. `monitor.py payload` builds the arguments of `create-project-tool`, `update-project-settings-tool` and `save-project-questions-tool` from `study.json`, with every id from `sentl.json`; `bind` records ids and a `setup` version from a saved `get-project-tool` response. The playbook ingests pending runs before any save, saves with `dry_run` first, sends `delete_missing` only after the operator approves the listed deletions, and triggers a run or activates the schedule only on an explicit go after `estimate-run-tool`.

**Tasks:**
- [x] Test: unit — payload keeps ids, adds new items without ids, archives a dropped dimension, never sets `delete_missing`; a text that differs from Sentl's only by quotes or whitespace is sent as Sentl has it
- [x] Test: unit — `bind` writes ids and a version; refuses a saved project missing a text of the latest run; the pending-run guard blocks a save, an unavailable run does not
- [x] Test: live — in an organization the operator designates for tests: create, dry run, save, bind; no run triggered
- [x] Implement `SETUP.md`, `payload`, `bind`
- [x] Commit

**Deviations:** the live test checks a study folder that the route left in the test organization (`SENTL_LIVE_SETUP_STUDY`, `SENTL_LIVE_TEST_ORG`), as the other live tests do, because the script never calls Sentl.
`payload` also needs `--models`, and for a bound project `--saved` and `--runs`; it refuses a project that differs from its latest version, so `detect` runs first.
`bind` accepts a just-created project with no dimension without matching `study.json`.

**Done when:** the fictional study creates paused projects whose `get-project-tool` output matches `study.json`, and a reworded question keeps its id.

## M6: Report unattended on a schedule ✅

**Why:** Monitoring means a report every period without the operator starting it.

**Approach:** `report` gains an unattended mode (ARCHITECTURE.md §`report`, §Scheduling, §Coverage): no questions asked; `nothing_new` when no completed run is new; runs under 90% judged left out; dimensions under 80% shown without a figure; a failed `check` saves `reports/<date>.draft.md`; `history/last-report.json` records the outcome. The README gains the two scheduling recipes: a local scheduler starting a headless assistant with the Sentl token method, and a cloud scheduled agent whose study folder is a private repository it commits to.

**Tasks:**
- [x] Test: unit — `nothing_new`, `below_floor`, `draft` and `written` outcomes in `last-report.json`
- [x] Test: unit — idempotence: two invocations on the same runs write one report
- [x] Test: live — two scheduled invocations on a real project, one after a new run (a scheduled run of the project, or a manual one on the operator's go)
- [x] Implement the unattended mode in `REPORT.md` and `monitor.py`; README scheduling section
- [x] Commit

**Deviations:** the plan named no command for "nothing_new"; `monitor.py pending` reads the listings saved as `inbox/runs-<project id>.json` and records it, and `check --unattended` saves the draft.
`pending` counts a report dated the same day as the previous one and a run ingested but not yet reported as new, so a repeat on the same day writes nothing.
`period` and an interactive `check` record `below_floor` and `written` too; `draft` only comes from `check --unattended`.
The live test verifies the folder the two invocations left (the assistant runs them, as in the other live tests); it is written and skipped here, and has not run on a real project.

**Done when:** two scheduled invocations in a row on a real project produce one report and then a `nothing_new` outcome.

## M7: Run a one-off snapshot on Sentl ✅

**Why:** A first look at a subject, for a prospect or before a study, needs a small study run once and a short report, with no project left running in Sentl.

**Approach:** Depends on M1 (`ingest`, `period`, `method`, `check`), M4 (`catalogue.md`, `validate`, `review`) and M5 (`payload`, `bind`). `snapshot/SNAPSHOT.md` follows ARCHITECTURE.md §`snapshot <subject>`: subject and dated facts, 4–5 dimensions from `catalogue.md`, one question and one rubric each, one Sentl project created paused with no schedule, `estimate-run-tool` shown in credits before the go, one run, a report in the snapshot order of §The report, then the pause, `closed` in `sentl.json` and the panel link for archiving by hand (gap G16). `study.json` carries `"kind": "snapshot"`; `validate`, `review`, `payload`, `method` and `check` gain a snapshot mode. Invoked again in the same folder, the route resumes at the first step whose output is missing.

**Tasks:**
- [x] Test: unit — snapshot `validate`: refuses 3 and 6 dimensions, a dimension with two questions, an unknown catalogue id, rounds above 1, a schedule; warns when every dimension names the subject
- [x] Test: unit — snapshot `payload`: one project, one round, no `schedule_frequency`, `is_active` never sent as true
- [x] Test: unit — snapshot report: `method` lays out the snapshot order with `limits` last; `check` refuses a `changes` section, a figure for the whole project, a credit figure
- [x] Test: unit — resume: each folder state (no design, unbound, bound without a run, run open, run not ingested, project not closed) leads to the step ARCHITECTURE.md §`snapshot <subject>` names
- [x] Test: unit — the archive step writes `closed` with `archive: operator` to `sentl.json`
- [x] Test: bash — `SNAPSHOT.md` calls `estimate-run-tool` before `trigger-run-tool`, and `trigger-run-tool` only after the operator's go
- [x] Test: live — a snapshot of a subject the operator picks, in the organization designated for tests: estimate, one run on the go, report, pause; verify assumption A6 and record the result in ARCHITECTURE.md
- [x] Implement `SNAPSHOT.md` and the snapshot mode of `validate`, `review`, `payload`, `method` and `check`; list the route in `SKILL.md`
- [x] Commit

**Deviations:**
- `resume` and `close` are commands of their own; `resume` also names `report` for an ingested run with no final report, and `payload` prints the pause (`is_active: false`) when the saved snapshot project is active.
- A snapshot dimension carries `measures`, and `design_rationale` holds an entry named after it; `validate` refuses a dimension without either, and a study with other than one project.
- `period` takes the one run with no window, floor or comparison and refuses a folder holding two runs; `cadence` refuses a snapshot.
- The live test (`SENTL_LIVE_SNAPSHOT_STUDY`, `SENTL_LIVE_TEST_ORG`) is written and skipped here; A6 stays unverified in ARCHITECTURE.md, since it needs a live write.

**Done when:** `snapshot <subject>` in an empty folder ends with a report that passes `check` in the snapshot order, the Sentl project paused, and the operator holding the panel link to archive it.

## M8: One Sentl skill: set up, snapshot, status zero ✅

**Why:** a separate standalone snapshot skill (it calls a model provider directly) and the `snapshot` route here answer the same request. The operator wants one skill that does everything through the Sentl MCP and no direct model calls: set up and manage projects, take a snapshot, read a first measurement ("status zero"), and compare moments.

**Approach:** `sentl-monitor` stays the only skill and gains no model-call code. Its routes are grouped by what the operator wants, and `SKILL.md` routes by that:

| The operator wants | Route | State left behind |
|---|---|---|
| a first look at a subject, nothing to keep | `snapshot <subject>` | one project, one run, project closed, one report |
| to follow a subject over time | `brief`, `design`, `setup`, then `report` at each period | a study folder that grows |
| to start following a subject already looked at (status zero) | `promote`, a step (not a route) reached from the last question of `snapshot` ("follow it over time?") and from `setup` run on a snapshot folder: the project is kept, scheduled on the operator's go, and its run is the baseline | the study folder, the project scheduled, baseline = that run |
| what changed between two moments | `report` compares periods of one study; between two snapshots of the same subject, `report` compares the two folders (new: `compare <folder> <folder>`, same questions required) | `reports/<date>.md` |
| to manage a project that exists in Sentl | `adopt`, `setup` | study folder bound to the project |

The standalone skill is archived with a README pointing here. Its direct model calls, PDF and Drive upload, and batch mode are not ported: no other skill uses them (checked 2026-10-24), and a batch over Sentl would need one project per brand. The Sentl-side feature that makes snapshots clean (a project that runs once and closes itself, and can be converted into a monitored project) is reputation-sentinel issue #8. Until it ships, `promote` uses `update-project-settings-tool` on the project the snapshot created; questions and rounds stay as they were so the baseline remains comparable.

**Tasks:**
- [x] Test: unit — the routing table in `SKILL.md` names one route for each request shape above
- [x] Test: unit — `snapshot` ends in `close` or `promote`; `promote` keeps the project, adds the schedule only on the operator's go, and records the run as the baseline period
- [x] `compare` and its test moved to M11 (2026-10-24), built when a second snapshot of one subject exists
- [x] Test: unit — no script or playbook names a model-provider endpoint or key
- [x] Implement `promote` in `monitor.py` and the playbooks; rewrite the "When to use" section of `SKILL.md`; update ARCHITECTURE.md
- [x] Archive the standalone snapshot skill (README pointer, devplan closed)
- [x] Commit and push to `main`

**Decided 2026-10-24:** `promote` is a step, not a route. `compare` between two snapshot folders is M11, built when a second snapshot of one subject exists; M8 closes without it, so no milestone waits in progress on an event outside the repository.

**Done when:** the same installed skill takes a snapshot, turns it into a study, and compares it with a later period; the standalone skill is no longer installed; the suites pass.

**Deviations:**
- `snapshot`, `promote` and the first `report` on a promoted study ran on fixtures only; M10 runs them live before 0.2.0.
- `compare` between two snapshot folders is M11.
- The suites passed on 2026-10-24 at the M8 commit, under Python 3.14: structure, skill, install and
  package suites (85 checks in package), 721 unit tests with one skipped (the `/mnt/data` case); the
  live tier skipped.

## M9: Read Sentl as its MCP documents it today ✅

**Why:** Sentl's tool descriptions, read 2026-10-24, document what this plan lists as gaps G1, G3, G7, G8, G14, G19 and, for the read tools, G18, and as assumptions A2 and A4: each response carries `question_id`, `dimension_id` and `round` (null ids when the question or dimension was deleted); `get-run-results-tool` reads a run in pages (`page`, `page_size`, `max_chars` up to 100,000) with `content_sha256` and filters by `question_id`; `list-runs-tool` filters by `started_after`, `started_before` and `status`, pages, counts `total`, and gives `expected`, `received` and `judged` for each run; the run statuses are `queued`, `pending`, `researching`, `running`, `judging` (open) and `completed`, `completed_with_warnings`, `failed`, `stalled` (final); `reputation_score` is the mean of the dimension averages, one decimal, null when nothing was judged; `sentiment` is null when the answer was not judged; the read tools' errors carry `error.code` (`not_found`, `invalid_argument`, `internal`) and never `forbidden` or `rate_limited`; every read response carries `schema_version`. The skill reads three open and two final statuses, no round number (A3), the whole run listing at every report, and every error as the same server error. A live run passes through `researching` and `judging`, which `runs` lists as never seen and `ingest` refuses with exit 5.

**Approach:** `schema.py` and `common.py` take the nine statuses; `runs`, `resume`, `pending` and the playbooks read `researching` and `judging` as open, and `failed` and `stalled` as final runs with no results to fetch, listed to the operator with their status and left out of the period; `ingest` takes `round` from the response and matches by `dimension_id` and `question_id` before text, and lists a response with null ids as unmatched for a deleted question or dimension; `runs` prints the arguments of `list-runs-tool` for the report's window (`started_after` at the previous report's last run minus the margin of §Periods, no `status`, paged) and reads `total` and `next_page`, which replaces the warning on a listing whose oldest run starts after the window (G8); the floor of §Coverage is decided from `expected` and `judged` in the listing before any results are fetched, so a run under the floor costs no read, with the results as the fallback when the listing lacks the fields; a saved response that holds `error.code` is refused naming the code and the message, and the playbooks' error rule becomes: `internal`, the tool is called once more, as today; `not_found`, stop and name the id; `invalid_argument`, stop, the skill needs an update; the write tools keep today's rule until their errors are documented. The read paths per host do not change: Claude Code keeps the whole response saved to a file, the other hosts the export or the pages (R3d). ARCHITECTURE: §Responses from Sentl, §Failure and degradation, §MCP gaps (G1, G3, G7, G8, G14 and G19 closed with the date, G18 closed for the read tools), §Assumptions (A2 and A4 verified from the documentation, confirmed live in M10); the preflight of M10 reads whether a judgment carries the judge's report (G5).

**Tasks:**
- [x] Test: unit — a listing with every documented status: the five open ones are followed, `failed` and `stalled` are listed as final with no results and left out of the period with their status, no documented status is reported as never seen, an undocumented one still is
- [x] Test: unit — `ingest` reads `round` from the response (three rounds in any order give the same run snapshot), matches by `dimension_id` and `question_id` before text, and lists a response with null ids as unmatched for a deleted question or dimension; the fixtures without ids give a byte-identical run snapshot
- [x] Test: unit — `runs` prints the `list-runs-tool` arguments for the window and reads a paged listing (`total`, `next_page`); a listing whose `total` exceeds the runs read is refused (exit 2) naming the pages missing
- [x] Test: unit — a run under the 90% floor by `expected` and `judged` in the listing is left out before its results are read and listed to the operator; a listing without those fields falls back to the results
- [x] Test: unit — a saved response holding `error.code` is refused (exit 2) naming the code and the message, not as another tool's response
- [x] Test: bash — SKILL.md and the playbooks name the nine statuses and the three error codes, and no sentence says every error reads the same; `resume` follows a run in `researching` and `judging`
- [x] Implement; ARCHITECTURE §Responses from Sentl, §Failure and degradation, §MCP gaps, §Assumptions; CHANGELOG
- [x] Commit

**Done when:** `report` on the fictional study with the fixtures without ids is byte-identical to today's, a listing with the nine statuses is read without a never-seen line, and a live run listing read in M10's preflight passes the schema.

**Deviations:** an answer with null ids whose text a version holds keeps its question: a question deleted and written again has the same wording, and only one no version holds is listed as deleted. `dimension_id` is tried after the text, which keeps the `match` values and differs only for a renamed dimension. §Periods has no margin to subtract: `started_after` is inclusive and is the previous report's last run; with a run recorded as unavailable the listing is not narrowed. Pages of a listing go to `--saved` together, and `pending` reads `runs-<id>.pN.json`. Live listing of 2026-11-07 read without a never-seen line: 7 runs, 5 `stalled`.

## M10: A live snapshot, and a project that follows it, on the test organization ✅

**Why:** `snapshot`, `resume`, `close`, `promote` and the pages of `get-run-results-tool` have run only on fixtures; assumption A6 (a run starts on a project that was never active) is unverified; the live tier under `tests/live/` is skipped. 0.2.0 (R6) claims these routes.

**Approach:** after M9. In the organization the operator designates for tests, with the credits `get-organization-tool` shows, on a subject the operator picks, in a folder outside the repository and never named in it. The preflight counts the organization's projects against the limit of issue #2. `snapshot <subject>`: estimate shown, one run on the go; the session is ended after the go and a new one resumes and follows the run through its statuses, recorded as A2's live observation; the results are read once in pages and compared with the whole response, and R3d's page fixture is corrected if the envelope differs; the report passes `check`. Then `promote` with the operator's answers, `setup` dry run and the questions and schedule saved on the go with the project left paused, `trigger-run-tool` once on the go, and `report`, which compares the period with the snapshot's baseline and passes `check`; then the pause, `close`, and the operator archives the project in the panel. Two runs of four or five questions; the credits spent are read from `get-organization-tool` before and after and recorded against the two estimates. Each outcome goes into ARCHITECTURE with the date and the skill version.

**Tasks:**
- [x] Preflight, read-only: `list-organizations`, `get-organization-tool` (credits), `list-projects-tool` (count against the limit), `list-runs-tool` of an existing project read through M9's schema, and whether a judgment in `get-run-results-tool` carries the judge's report (G5); recorded 2026-11-07: a live listing reads through M9's schema with no never-seen line, and a judgment carries `judge_report`
- [x] `snapshot <subject>` to the go; the session ended; a new session resumes and follows the run; the statuses seen recorded (A2 live). Recorded 2026-11-07 on skill 0.6.0: the snapshot created with `create-snapshot-tool`, its run started on the go; opencode resumed the folder in a new session and reached the report in 6 minutes. `trigger-run-tool` returns `queued`; the listing then shows `researching` (12 expected, 4 received), `judging` (12 received, 1 judged) and `completed` with 12 of 12 judged. Each of the two runs completed in under a minute.
- [x] The results read once in pages, compared with the whole response; the page fixture corrected if the envelope differs (R3d). Same answers; each page's `content_sha256` verified; `ingest --pages` writes the same run as `--results`. The envelope carries `total_answers`, which the fixture lacks: a field added, so the fixture stays. The whole response is 71.5 KB for 12 answers; pages of 5 are 37, 27 and 7 KB.
- [x] The snapshot report passes `check`; A6 recorded: the run started on a snapshot that was never active, and the skill set no schedule. Sentl's response gives `schedule_frequency: daily` for a snapshot created through the MCP, which has no schedule; filed as reputation-sentinel #27.
- [x] Following the subject: a snapshot in Sentl cannot become a project (M13), so `promote` does not apply. `setup` on a fictional study of the same subject: dry run, then the project created, its questions and weekly schedule saved, the project left paused; `trigger-run-tool` once on the go; `adopt` and `report` on opencode and on Codex (R3e), `check` passed on both. The first questions save was refused: Sentl requires judge instructions on every question (fixed in M26).
- [x] The snapshot kept (`close --saved`); the project archived with `archive-project-tool`, which freed the plan's one slot; each run spent the 24 credits its estimate showed
- [x] `RUN_LIVE=1`: setup 6 of 6; snapshot 8 of 8 once its closing expectation was corrected test first (`closed` records `how` and `closed_at` since M13); report 4 of 4 on both host folders; scheduled 6 of 6 after a second unattended invocation recorded `nothing_new`. Insights, charts and halves need weeks of runs: 15 of 15 on a copy of a real study's history.
- [x] ARCHITECTURE §Assumptions (A2, A6) and §`snapshot <subject>`; README's `snapshot` row says it has run; CHANGELOG
- [x] Commit

**Done when:** a folder outside the repository holds a snapshot report and the report of a project that follows the subject, both passing `check`, A6 is recorded as verified, and the live tier passes on those folders.

**Deviations:** the project's report does not compare with the snapshot's baseline, because a snapshot is no longer promoted (M13) and the project's first report has no earlier period. Comparing periods stays covered by `report`'s fixtures and by the history-based live tests on a real study.

**Blocked (2026-11-07):** the rest needs a run, and no organization designated for tests holds credits. It waits for the operator to add credits or designate one.

**Unblocked (2026-11-07, operator):** the test organization is a new Sentl account on the free plan, with its 100 welcome credits, signed up by the agent in a browser. Its MCP is reached over HTTP with a personal token created in that account, kept in a file outside the repository with mode 600. The operator's instruction is the go for M10's writes and its two runs within those credits; the estimate is still shown before each run, and a run that would spend more than the credits left is not started. The project is archived with `archive-project-tool` at the end, which needs no panel.

## M11: `compare` two snapshots of one subject ✅

**Why:** moved out of M8 on 2026-10-24. Two snapshots of one subject taken at two moments, with no study between them, are compared today by reading both reports. `report` already compares a promoted study with its snapshot, so `compare` serves only snapshots that were not promoted. Built when a second snapshot of one subject exists, after M10.

**Approach:** `monitor.py compare <folder> <folder>` writes `reports/<date>.compare.md` in the second folder: the same questions required, matched by `question_id` when both folders bind the same project and by text otherwise; each dimension's figure and presence on both sides; a change called by the rule of §What counts as a change with one run on each side, and `limits` says that a difference between two single runs is not a trend; `check` in a compare order. `SKILL.md` routes "what changed between two snapshots" to it.

**Tasks:**
- [x] Test: unit — `compare` refuses two folders whose questions differ (exit 2) naming the questions; matches answers by question id across two folders of one project and by text across two projects
- [x] Test: unit — the compare report's order and `check`; `limits` states one run on each side
- [x] Implement `compare`; `SKILL.md` "When to use" and Routes; ARCHITECTURE; CHANGELOG
- [x] Commit

**Done when:** two snapshot folders of one fictional subject produce a compare report that passes `check`.

**Deviations:** built before M10, on the operator's instruction of 2026-11-07 to do the new functions: no second live snapshot exists, so the fictional folders are the proof. The rows are written by the script and `check` compares them with `history/compare/<date>.json`; nothing in the report is left for the assistant to write.

## M12: Recap table at the end of `setup` ✅

**Why:** asked by the operator on 2026-10-25 after setting up three projects by hand: the credit
estimate and the study's shape should reach the operator as one table, in a fixed form, instead of
a different layout each time.

**Approach:** `setup/SETUP.md` step 6 ends with a recap table: one row per project and a total
row, with the dimensions and their question counts, the rounds with their frequency, and the
credits per month as a median month with the worst month in parentheses. The assistant shows it
again in step 8. Written in English; the assistant translates the headers to the operator's
language.

**Tasks:**
- [x] Test: `tests/test_skill.sh` — SETUP.md holds the recap table, its columns and the runs per month of each frequency
- [x] Implement in `setup/SETUP.md`; CHANGELOG
- [x] Commit

**Done when:** the suite passes and `setup/SETUP.md` shows the template with a fictional example.

## M14: Files for sharing carry a descriptive name ✅

**Why:** asked by the operator on 2026-10-29. A report handed to a client was attached as `reports/<date>.pdf`; the recipient sees only the file name, and a date says nothing about whose report it is or what period it covers.

**Decision:** the internal names stay (`reports/<date>.md/.html/.pdf`, `history/reports.json` keys, `check`). `monitor.py pdf` also writes a copy in `reports/share/` named `<Subject> + Sentl.ai - monitoring report (<start> to <end>).pdf`, with ISO dates. The subject is `study.json` `subject.label`, the period is the report's entry in `history/reports.json` (without an entry: `(<report date>)`). Characters a file system refuses (`/ \ : * ? " < > |`) become a space. What goes out is the file in `reports/share/`.

**Tasks:**
- [x] Test: unit — `pdf` writes `reports/share/<Subject> + Sentl.ai - monitoring report (<start> to <end>).pdf` (and the `.html` copy when no engine); unsafe characters in the subject are replaced; without a `reports.json` entry the name carries the report date
- [x] Implement in `pdf.py`; playbooks (`report`, `snapshot`, pack step) name `reports/share/` as what is attached; ARCHITECTURE, README, CHANGELOG
- [x] Full suite
- [x] Commit and push

**Done when:** the suite passes and `pdf` on the fictional example produces the named copy.

## M13: A guide that follows Sentl's MCP of 2026-10-29, and a PDF export ✅

**Why:** asked by the operator on 2026-10-29. Sentl's MCP gained `archive-project-tool`, `restore-project-tool`, `undo-project-archive-tool`, `create-snapshot-tool` and `delete-snapshot-tool`; `list-projects-tool` returns `kind` (`project` or `snapshot`) and `archived`; creating a project past the plan's limit returns `error.code: project_limit_reached` (`limit`, `active`), and the other refusals carry codes too. The skill still tells the operator to archive by hand in the panel (G16), creates a snapshot as a paused project that takes one of the plan's slots, says every Sentl error reads the same, and repeats the tool list that the MCP already describes. It makes no PDF; it only says "its PDF, if one was made".

**Decision:** the skill holds what the MCP does not: which route to take for what the operator wants, the order of steps, the approvals, the figures and the report. It does not restate a tool's parameters, roles, errors or limits: the assistant reads those from the tool when it calls it. The only fact about a tool kept in the skill is the one a route depends on (for instance that a snapshot takes no slot and that a refusal with a code is shown to the operator as it came).

**Approach:**
- `SKILL.md`: a "What do you want to do" table at the top (a first look; follow a subject; a report; change the questions; stop a project; a PDF), each line naming the route; the rule listing the tool suffixes shrinks to the ones the scripts' inputs depend on; the error rule becomes: show the code and message, retry once only on `internal`; writes list gains `archive-project-tool`, `restore-project-tool`, `create-snapshot-tool`, `delete-snapshot-tool`, each after the operator's go.
- `snapshot/SNAPSHOT.md` and `setup/SETUP.md`: the snapshot is created with `create-snapshot-tool` (no slot, no schedule, one round); its end is a choice: keep it, delete it with `delete-snapshot-tool` after a go, or `promote` it by creating a project with the same questions through `setup`. A project that is no longer needed is archived with `archive-project-tool` after a go, and `undo-project-archive-tool` is named for the first 10 minutes. `setup` step 4 checks the plan's limit by reading `list-projects-tool` (`archived: false` count) and, on `project_limit_reached`, offers the archive of a named project or a snapshot instead of a project.
- Scripts: `setup.py` builds the arguments of `create-snapshot-tool` for a snapshot and refuses an archived project; `schema.py` accepts `kind` and `archived`; `snapshot.py` closes as kept, archived or deleted and refuses `promote` for a native snapshot.
- PDF: `monitor.py pdf --study <folder> [report]` turns `reports/<date>.md` into a print-ready HTML file with the report's own styles and, when `chromium`, `google-chrome`, `weasyprint` or `wkhtmltopdf` is on the machine, into `reports/<date>.pdf`; with none, it writes the HTML and prints what to open it with. Python standard library only. The routes `report` and `snapshot` end by offering it; the pack step copies the PDF when it exists.
- ARCHITECTURE §MCP gaps (G16 closed with the date), §Failure and degradation, §`snapshot <subject>`; README; CHANGELOG.

**Tasks:**
- [x] Test: bash — `SKILL.md` has the intent table and names no tool parameter; no playbook says the MCP cannot archive; the error rule names `error.code`
- [x] Test: unit — payload for `create-snapshot-tool`: organization slug, name, researcher models, no rounds, no schedule, no `is_active`; the same study as a project still builds `create-project-tool` arguments
- [x] Test: unit — the project schema accepts `kind` and `archived`, `bind` records the kind, and `payload` refuses an archived project naming the restore (`adopt` is unchanged: it reads the project as before)
- [x] Test: unit — `pdf` writes the HTML for a fixture report (headings, tables, lists, the chart tables), picks the PDF engine found on the path, and with none writes the HTML only and exits 0 with the instruction
- [x] Implement the playbook text, the payload and the `pdf` command; ARCHITECTURE, README, CHANGELOG
- [ ] Live check on the test organization, only on the operator's go: a snapshot created, estimated, run once, deleted; recorded as A7 (a snapshot's run reads through `get-run-results-tool` like a project's)
- [x] Commit and push

**Done when:** the suite passes, `monitor.py pdf` produces a PDF from the fictional example report on this machine, and a grep of the playbooks finds no instruction to archive in the panel.

## M15: Reports carry Sentl's look by default, and a theme replaces it ✅

**Why:** asked by the operator on 2026-10-29. `monitor.py pdf` uses a grey, unbranded style. A user who installs the skill gets reports that look like nobody's; the operator's own machine renders through a converter and a template he made. The skill needs a default that looks like Sentl and a way to put the user's own colours, font and logo in its place, without the skill knowing which tool the user sends files with (Drive, SharePoint, a mailbox).

**Decision:** the page uses CSS variables only; a theme changes the variables and the logo, never the structure. The default theme is Sentl's: colours, font and mark read from https://sentl.ai and https://app.sentl.ai on 2026-10-29 (sources in ARCHITECTURE §Theme). Resolution, first hit wins: `--theme <file>`; the `theme` key of `study.json` (a path); `theme.json` or `theme.css` in the study folder; `~/.config/sentl-monitor/theme.json` or `theme.css`; the built-in Sentl theme. The converter route (`charts`, for a deck) is unchanged. The skill writes files in the study folder and sends none: moving them to a drive or a mailbox is done by the connectors the user's assistant has.

**Approach:**
- `sentlmon/theme.py`: the built-in theme (colours, font stack, the mark as a data URI, footer), `resolve(study, option)` and `css(theme)`; a theme JSON has `colors`, `font`, `font_url` (optional), `logo` (a path or inline SVG), `footer`; a theme CSS file overrides the same variables. A logo path that does not exist falls back to Sentl's mark and the command says so. No network at run time: the font is a stack, `font_url` is the user's choice and goes into the page as a link only when set.
- `pdf.py`: `STYLE` becomes variables, the header carries the logo and the footer text; `pdf --theme <file>`; the copy in `reports/share/` is the themed export.
- README "Make it yours" with a fictional theme; README note on where the files go (no converter named); README names the server "Sentl MCP" at `https://app.sentl.ai/mcp`, as the setup page reads today, in the commands, `agents/openai.yaml` and the tests. ARCHITECTURE §Theme records each value and its source and date. CHANGELOG.

**Tasks:**
- [x] Test: unit — the default page carries Sentl's colours, the mark as a data URI and no external URL
- [x] Test: unit — each level of the resolution overrides the next one; a theme JSON changes the variables and the footer; a theme CSS overrides variables; `theme` in `study.json` is read; a missing logo falls back with a message
- [x] Test: unit — the share copy is the themed export; `font_url` appears only when set
- [x] Implement `theme.py`, `pdf.py`, the `--theme` option
- [x] README, ARCHITECTURE §Theme with sources, CHANGELOG
- [x] Commit and push

**Done when:** the suite passes and `monitor.py pdf` on the fictional example report writes an orange-and-ink page with the Sentl mark, offline, and `--theme` with the README's example changes its colours and name.

## R6: Release 0.2.0 ✅

**Why:** 0.1.0 (2026-10-19) holds `adopt` and `report`; `brief`, `design`, `setup`, `snapshot`, `promote`, the unattended report, the export and the pack are in CHANGELOG's Unreleased, so the zip Sentl users download lacks them, and `install.sh --check` on this machine shows 0.1.0.

**Approach:** after M9 and M10. CHANGELOG's Unreleased becomes 0.2.0 with its date, with `promote`, `resume` and `close` and M9's changes listed; `metadata.version` becomes 0.2.0 (the one source: `plugin.json`, the marketplace entry and `--version` follow it); README "What works today" names `promote` and the `snapshot` row records M10's run; the support table does not change (R3e changes it); tag `v0.2.0`, and `release.yml` attaches the zip and its sha256; `install.sh --force` and `--check` on this machine show 0.2.0. The announcement to Sentl users, a link from the Sentl panel or the MCP setup page to the repository and the zip, waits for R3e's claude.ai and ChatGPT runs.

**Tasks:**
- [x] Test: bash — the version in SKILL.md, `plugin.json`, the marketplace entry and CHANGELOG's latest release agree; `build_zip.py` passes on the tagged tree
- [x] CHANGELOG, README, the version; commit; tag `v0.2.0`; the release checked: zip, sha256, workflow green on Python 3.10 to 3.13
- [x] `install.sh --force` and `--check` on this machine show 0.2.0
- [x] Commit

**Done when:** the latest release at github.com/GuidanceStudio/sentl-monitor serves `sentl-monitor.zip` and its sha256 for 0.2.0, and the suite passes on the tag.

## M16: Credits are counted per 30-day cycle ✅

**Why:** Sentl moves billing from calendar-month anniversaries to 30-day cycles (rolling out 2026-10-29); the operator said to write it as settled. The recap table of `setup` gives a median month and a worst month (31 days, 5 weekly runs), which no longer exist, and says judging adds a credit per answer, which the operator measured as false on 2026-10-29 (the balance fell by exactly the researcher models' credits).

**Approach:** `setup/SETUP.md` step 6: the column becomes "Credits per 30 days", one figure per project: the cost of a run times the runs in a cycle (daily 30, weekly 30/7 rounded to the nearest whole credit, monthly 1), no maximum; the example rows and totals follow. A run costs what `estimate-run-tool` returns, and the balance falls by the researcher models' credits. The reset is read as the next reset (`credits.resets_at`). ARCHITECTURE, SNAPSHOT.md, DESIGN.md, README and CHANGELOG say the same where they mention judging credits or a month. `report_every` stays weekly or monthly: it is about reports.

**Tasks:**
- [x] Test: bash — SETUP.md names "Credits per 30 days", gives daily 30, weekly 30/7 and monthly 1, and has no "worst month" or "max" figure; no playbook says judging adds credits
- [x] Implement the text; CHANGELOG
- [x] Suites green, commit, push, CI green on 3.10 to 3.13

**Done when:** the suites pass and a grep finds no "worst month" and no "Judging adds" in the skill.


## M17: A one-day report is named with its day once ✅

**Why:** a baseline report covers one day and its share copy was named `(2026-10-29 to 2026-10-29)`.

**Approach:** `share_name` in `pdf.py` writes `(<day>)` when the period starts and ends on the same day.

**Tasks:**
- [x] Test: unit — a one-day period gives `monitoring report (2026-10-14)`
- [x] Implement; CHANGELOG
- [x] Suites green, commit, push

**Done when:** the suite passes and the share copy of a one-day report carries a single date.

## M18: The report becomes one short deck that leads to decisions ✅

**Why:** a client's marketing lead read an 18-page first report and called it unreadable: the summary sat
on page 7 after six pages of method, the report held no recommended action, and each dimension repeated the
same statistics. The report is a recurring tool for someone who decides, and it reads like a study.

**Approach:** one slide deck replaces the document for every client and every study shape. The deck is
organised by what the reader must decide, and its blocks come from the type of each question, so no block
depends on the name of a project:

- reach: the question names no subject and presence is what is scored; the figure is presence;
- description: the question names the subject, or the subject is a category or a method, or the question
  scores a position; the figure is the mean;
- facts: the question has recorded facts; the figure is how many answers carry the current fact.

A block appears only when the study has its questions. The order is what was found, what to do, the evidence
block by block, the sources, one method slide at the end. Each action belongs to a result class taken from
Sentl's own list (not named, named only when asked by name, named with a warning, wrong fact, plus passed over
in a comparison, confused with another entity, no information found) and states what to do, where, the figure
it rests on and the figure to read in the next report. The full specification is tried from zero first; it
enters the skill only after the operator has seen the result.

**Tasks:**
- [x] Write the general specification, with no client in it
- [x] Try it from zero with opencode on three study shapes: a three-block study, a study with no recorded facts, a study in another language and market
- [x] Review the decks with the operator: the trial showed tables with no chart, half-empty slides, literal Italian labels, a cropped excerpt that changed its meaning, a title that contradicted its figure, the `rounds` setting shown in place of what ran, no rule for a question naming no subject with recorded facts, and a material with no author split on most dimensions and no count of the competitors named
- [x] Material: who wrote the sources on every dimension with cited pages, answers naming each competitor by dimension and question, and a figures file with the answers removed
- [x] Route `deck`: the code places each question in a block and draws tiles, charts, tables and the method table from the period; the writer fills only text in `reports/<date>.deck.json`
- [x] `check` on a deck: refuses no actions, an action with no evidence slide, a figure missing from the period, an excerpt not verbatim, cropped without a mark, or attributed to the wrong question or assistant, text over the length a slide holds, and the words the deck must not carry
- [x] `pdf --deck`: 16:9 pages, chromium first, refused when the pages are not the slides
- [x] Playbook, SKILL.md, ARCHITECTURE, README, CHANGELOG; deploy
- [x] Produce the deck of one real study from zero with opencode and the installed skill, with no edit by hand; a fault goes back to the skill and the deck is produced again
  - [x] Fourth round of faults: a universal claim the answers do not support, a composed address no answer cites, a request to correct a page that is right about another company, the subject's own pages taken for someone else's, a title contradicted by a row of its chart, a score band named in words, no score on a facts row. `check` refuses the first, the second and the band; facts rows and their chart carry the scores; the playbook holds the rest
  - [x] Fifth round of faults, read on three study shapes: action slides with no excerpt, a title citing a figure its chart does not draw, a superlative true only within one slide, an action to publish what the subject already publishes, a third party not cited on the action's questions, "the answers say" for a minority, a reason no answer supports. `check` refuses the first two; the playbook holds the rest and adds a reread before rendering
  - [x] Sixth round: answers carrying the current term called correct though one added a price the facts do not hold, and an address refused though the study records it as a fact's source. `check` refuses the word and accepts the recorded source
  - [x] Seventh round: a preference no answer states, what the answers say written as fact, a public authority and other sellers named as places to get listed. The playbook holds the three, and the reread names the case of a choice
  - [x] Eighth round: an action told the subject to state a fact a later project had replaced. A fact recorded later with other terms takes its question out of the facts block, the figures file names it, `check` refuses its term
- [x] A second edition: the slide of what changed, and the previous deck's actions read against their figures (`reports/<date>.deck.json` keeps them)
- [x] Open the task for interactive screens in Sentl's own board (work item 24)

**Done when:** the operator has accepted a deck produced by the route on each study shape, and `check`
refuses a deck with no actions, an action with no evidence slide or a figure missing from the period.

**State:** the operator accepted the decks on 2026-12-07.

## M19: The deck says what it shows, and its reader understands it ✅

**Why:** the operator read the second slide of the deck M18 produced and could not tell what it was about. It
opens on figures and never says what was done, what the "questions" are or what "score 4 or 5" means. Three
trial readers, each playing the client's marketing manager with only the PDF, stopped at slide 2 or 3 on all three
study shapes. M18 hardened whether each sentence is true and never tested whether the reader understands it.
Part of the fault is its own rules: refusing "none" and "all" turned plain sentences into "0 answers of 18".

The missing comparison also misleads. The reach figure stands alone, so a title reads it as weak; the competitors'
counts are in the period and can reverse that reading. In two of the three trials the subject is second of ten.

**Approach:** the reader is the marketing manager of the company: they know their market and their competitors, and
have never seen the questions, the scores or the project names. The deck says what it shows before any figure. Each
figure comes with what it is compared to. Every label is in the reader's words. A deck reaches the operator only
after a reader who sees nothing but the PDF has understood it.

**Tasks:**
- [x] Cover: what was done in one sentence, who prepared it, whether this is the first reading
- [x] New slide after the cover, drawn from `study.json`: the two or three questions the report answers in the reader's words, one real question each, who asks them, the assistants by maker, and how a question becomes several answers
- [x] Comparison: the reach tile and the first slide carry the competitors' counts on the same answers; `check` refuses a presence title with no comparison, and "but" on a subject among the first
- [x] Reader's words: no block, project or result-class name on a slide; a dimension is never the subject of a sentence; score bands drawn as favourable, neutral and unfavourable; each facts row states the fact it counts
- [x] Figures: "none" and "all" allowed where the figure is 0 or y; a figure in a read is drawn like one in a title; a figure's base is drawn; one figure repeated at most twice in the first slides; two near figures (named, cited) told apart
- [x] Charts: a slide draws what its title claims; a confusion with another entity draws the answers, not the scores by dimension
- [x] Actions: read the subject's live pages before asking it to publish, and say what is missing; the table holds what to do, why and today's figure
- [x] Reader gate in the playbook: a fresh reader sees only the PDF and answers what was done, what the figures count, whether the main result is good and against whom, what to do first and why, using slides 1 to 4; a failed deck is not handed over
- [x] Show the operator the first four slides of one study before producing the rest (waived: the operator gave full autonomy and asked to see only the final result)
- [x] Produce three study shapes from zero with opencode, no edit by hand, each through the reader gate (the writer's own audit left false claims, so the audit rounds ran on a stronger model and reached the writer through `history/deck/D.audit.md`)
- [x] `monitor.py page` reads a page's HTML with tooltips and closed answers; `D.audit.md` hands the writer an audit run elsewhere

**Done when:** on each study shape the reader gate passes and the operator accepts the deck.

**State:** released in 0.4.0. The reader gate passes on the three study shapes. The operator accepted the decks on 2026-12-07.

## M20: `check` reads every count and ties it to what it counts ✅

**Why:** the last independent audit of the three trial decks reported 20 points, some of them on counts. Measured on those decks, `check` read 33 of their 73 "x of y" counts. It skipped 17 because no word for "answers" stood near them, and it never read the 23 written "9 of the 12", which is how the English deck writes: there it read 1 of 26. A count it does read only has to exist somewhere in the period, whatever name it sits beside. Bare counts beside a site, such as "(39)" or "cited by 25 answers", are not read at all. No count in the three decks turned out false: those missing from the period's figures are true page counts.

The audit by a stronger model stays out of the skill: the operator chose this part only.

**Approach:** deterministic, in `check`, with any model as the writer. A refusal gives the real count, so that a weaker writer corrects it without guessing. What a sentence means ("chooses", "attributes to") stays with the reader and the audit.

**Tasks (test first, fictional subject):**
- [x] Every form is read: "9 delle 12", "9 of the 12", "8 dei 10", "out of", and a pair with no word for "answers" near it; the pair must be in the period's figures
- [x] Page counts enter the allowed figures, so that a true page count is not refused
- [x] A count beside a site or a page is that site's or page's, on the period, a block, the questions of the slide or one question; the refusal gives the count on each
- [x] A site's count beside a page is refused: a page is told from its site by its address or by the action's `pages`. A site counts with its subdomains or alone, both accepted
- [x] A cited address hidden behind a redirect leaves the page unknown: a page's count may run from the answers showing its address up to those plus the answers that cite the site only through a redirect
- [x] A count beside an assistant is that assistant's, on that site or page
- [x] A count beside a competitor is that competitor's on the same questions
- [x] A count beside a site carries its base: "(39)" and "cited by 25 answers" are refused
- [x] A site said to be cited most comes first among the sites the sentence names, on its scope; a tie is refused
- [x] `DECK.md`: the writer's rules and the audit brief say what `check` now covers, so that the audit spends its time on meaning
- [x] Replay: the counts the last audit reports corrected are refused when put back into the three trial decks, as a local run with no client data in the repo
- [x] Release 0.4.1, install, report the link

**Done when:** the suite passes; on the three trial decks every count is read; the replay refuses the audit's count points; the only refusals on the final decks are counts without a base, listed for the operator. Those decks are not rewritten in this milestone.

**Deviations:**
- The replay stops 4 of the audit's 20 points: the rank in two sources titles, the base and the site-for-page count in two sources texts. An earlier estimate of about half was wrong: the others are on what a sentence means or leaves out, or on form. Count points it does not stop: a count of a word in the answers, and a page chosen for an action while only its site is well cited.
- Added: the title of the sources slide ranks any site it says the answers cite; a count of a site or a page stands in an action's reason and over a chart, which the writer had been getting past by writing it "delle".
- A count written in words ("otto delle 18") stays unread: in digits it would be refused with no way to state a true count of a word. The audit brief says so.
- The final trial decks carry 5 counts with no base, on two of the three decks.

## M21: A second edition of the deck ✅

**Why:** M18 left it open. A client reading the deck again wants to know what moved since the last one and what became of the actions it proposed. `read_next` was written for this and nothing reads it.

**Approach:** when a final deck comes before the period, `deck` adds `earlier` to the text to fill and the deck gains two slides after what was found. The first draws each block's figure on both dates, read from the two period files alone so a study carried in a pack needs no earlier run, on the questions asked of the same assistants in both; a change takes the step of a rate with a single previous period. The second lists the earlier actions: `what` and `read_next` copied by the code, `now` written by the writer as the same figure on this period. The deck never says an action moved a figure: `check` refuses it. The deck does not know whether the client acted.

**Tasks:**
- [x] Test: unit, the skeleton and the figures file of a second edition carry `earlier`; a first edition does not
- [x] Test: unit, the figures of both dates on the questions asked of the same assistants, a change by the step, no comparable question leaves only the actions slide
- [x] Test: unit, `check` refuses a deck that lacks `earlier`, a `now` missing or with no figure, a figure outside the period, a cause; the complete deck passes
- [x] Test: unit, the slides sit after what was found, and carry the earlier action, its figure then and its figure now
- [x] Test: unit, a slim pack carries the earlier deck's text and the second edition reads no earlier run
- [x] Implement; DECK.md, ARCHITECTURE, CHANGELOG; M18's task ticked
- [x] Commit and push

**Done when:** a fictional study with two decks renders a second edition whose two slides pass `check`, and a first edition is unchanged.

## M22: The refusal says what its base counts ✅

**Why:** two fix runs through opencode showed it. A refusal on a sentence naming an assistant printed a count and a base without saying the base was that assistant's answers alone, so the writer took it for a fault in the data. The same runs wrote block bases a reader cannot identify.

**Tasks:**
- [x] Test: unit, the refusal of a count beside a site in a sentence naming an assistant names that assistant
- [x] `_tied_sites` says it; DECK.md asks the writer to name what a base counts
- [x] Commit and push

**Done when:** the test is green and the suite passes.

## M23: A long deck session keeps what it found ✅

**Why:** the same deck written from zero on a three-project study failed twice with its text blank. On 0.4.1 it ran into the 90-minute limit after three compactions and 241 commands. On 0.5.0, with the notes rule below, it ended at 56 minutes: no write in 141 commands, the notes saved once, and a last step that reasoned for 9,112 tokens at 291,000 of context and stopped with no output, having said it was ready to generate the final JSON. The two studies that finished wrote their text in parts. All four runs read the skill's code to learn the rules, because `check` says nothing useful until every marker is gone.

**Measured on 0.5.1 (2026-11-07):** the three-project study passed in 30 minutes and the study that passed once in 29 (46 before). The second run of the three-project study reached the 90-minute limit. Its writing held: the deck passed `check`, PDF written, at minute 14. The other 75 minutes went on five readers and five audits, each with its rewrites, while DECK.md capped readers at two and audits not at all. Audits one and two found false claims, the second one a sentence the first had left; the third read the playbook instead of the data, the fourth returned nothing, the fifth nitpicked. New agents keep finding something, so the rounds do not converge. The limit cut the session inside a rewrite: `deck.json` stood one title over the length limit, ahead of the last passing PDF. No notes file in that run, and its one compaction lost nothing, because the text was already on file.

**Measured on 0.5.2 (2026-11-07):** the three-project study twice, 43 and 53 minutes, and the study that passed once, 59 minutes. All three ended by themselves with `check` passed, 14 pages, and no more than two readers and two audits, plus the retries of agents that came back empty. The first PDF came at about minute 13 in the two runs that logged it. The study at 59 took 29 on 0.5.1: the cap is a ceiling, and this run used both audits.

**Approach:** the writer drafts `found` and `actions` from the figures file alone, before opening an answer or a page, writes one section per command and keeps `history/deck/<date>.notes.md`. A session that starts on a folder with notes reads them first. `deck` says how many texts are left and points to the notes; `check` names the fields left, so nobody needs the code to know what is missing. Two readers and two audits per session, however much the text changes after them, and a session ends on a passing deck: `check` and `pdf --deck` are its last commands. Two audits, not one, because the second found a false sentence.

**Tasks:**
- [x] Test: unit, `deck` says how many texts are left and names the notes when they exist; `test_skill.sh` holds the playbook to it
- [x] `deck.py` and DECK.md; ARCHITECTURE, CHANGELOG
- [x] Commit and push
- [x] Release 0.5.0, install
- [x] Test: unit, `check` names the fields left; `test_skill.sh` holds the first draft and the one section per command
- [x] Release 0.5.1, install
- [x] Test: `test_skill.sh` holds two readers, two audits and the end on a passing deck
- [x] DECK.md, CHANGELOG
- [x] Release 0.5.2, install
- [x] Run the same deck from zero twice on the released version, through opencode, and the study that passed once

**Done when:** those runs end within the limit with a deck passing `check`.

## M24: A name that stands only inside a link is no name ✅

**Why:** `first_mention` looks for an alias on word boundaries over the whole answer, links included, so an answer whose only trace of the subject is `[example.it](https://example.it/page)` counts as naming it. A writer found this on a from-zero run: 39 answers counted, 38 naming the subject in their text. Measured on eight projects of three studies: the subject loses 1 answer of 39 in one project and none elsewhere; foils lose up to 3 of 16 and 3 of 9; five projects do not change; no ranking moves.

**Approach (operator's go, 2026-11-07, option A without recomputing the past):** names are matched on the answer's prose. Link targets and bare URLs go, and so does a link whose label is a domain; a domain written in a sentence stays a name. Periods already on file are not rebuilt and stay readable as they are: only periods built from now on use the rule, and each records which rule counted its names, so a later reader can tell the two apart. A comparison between a period counted the old way and one counted the new way differs by a few answers for this reason alone; the operator accepted it.

**Tasks:**
- [x] Test: unit, `Reader.position` and `foils_named` on a name in the text, in a link's label, in a link target, in a bare URL and as a domain in a sentence; an existing period file without the new record still loads and is not refused
- [x] `prose()` in `common.py`, used by `Reader` and by every other count of names in answers; the period records the rule
- [x] ARCHITECTURE, CHANGELOG
- [x] Commit and push

**Done when:** the tests are green, the suite passes, and a period built on a real study's saved runs differs from the old one only by answers holding the name in a link.

## M25: Labels the code draws say what they count, and actions are ranked by their gap ✅

**Why:** the writers of the from-zero decks of 2026-11-07 reported labels they cannot change, because the code draws them: a title about where the assistants read above a table that counts citations; source columns whose counts add up past the answers, with nothing saying an answer can cite several kinds of source; "nessuno" in a column headed by a count of answers. And the deck prints the actions on the subject's own pages first by construction, so on one study the largest gap, 0 answers of 18, came third.

**Approach (operator, 2026-11-07: "mi fido di te"):** each label says what its numbers count; a table whose columns overlap says so under it; a count of zero is written as a count. The actions are printed in the order the writer ranks them, by the size of the gap and the reader's purpose, and each says whether it acts on the subject's own pages or asks a third party. The rule that at least one action acts on the subject's own pages stays.

**Tasks:**
- [x] Test: unit, the labels in both languages; the zero; the note under overlapping columns; the actions in the writer's order, each with who acts
- [x] `i18n.py`, `deck.py`; DECK.md on ranking; ARCHITECTURE, CHANGELOG
- [x] Commit and push

**Done when:** the tests are green and the suite passes, and a deck rendered from a trial folder shows the new labels and order.

## M26: A question goes to Sentl with instructions for its judge ✅

**Why:** M10's first live save, on 2026-11-07, was refused: `invalid_argument`, "The dimensions.0.questions.0.additional_instructions field is required", for the two questions whose study held neither instructions nor facts. The skill sends an empty string for them, and Sentl refuses an empty string as missing, though the tool's schema only says the field is a required string (filed as reputation-sentinel #26). `validate` passed the study, so the refusal came at the first write.

**Approach:** `validate` refuses a question whose judge text, its instructions with its facts, is empty, in a study and in a snapshot, and says why. The design and snapshot playbooks ask for instructions on every question. A text is never filled in for the writer: the judge reads it.

**Tasks:**
- [x] Test: unit, `validate` refuses a question with no instructions and no facts, in a study and in a snapshot; a question with facts and no instructions passes; the fixtures carry instructions
- [x] `design._check_question`; DESIGN.md and SNAPSHOT.md; ARCHITECTURE, CHANGELOG
- [x] Commit and push

**Done when:** the tests are green and the suite passes.

## R7: Release 0.6.0 ✅

**Why:** M24 changes what a name in an answer means, M25 changes the deck's labels and the order of its actions, and M26 refuses a question Sentl would refuse; M10 and R3e's command-line runs need them released first.

**Tasks:**
- [x] Version 0.6.0 in SKILL.md and the plugin files; CHANGELOG; tag; CI green; release with zip and sha256; install on both hosts

## M27: Personas from evidence, and Google suggestions in the snapshot ✅

**Why:** asked by the operator on 2026-11-09. On a study of that day the personas were built by hand: who asks, in what situation, what they decide, how they type it, and the Google suggestions that show each one exists. Three of them changed the study's shape: customers asking how to cancel, buyers for companies, job seekers. The skill holds none of this. `brief` records only a choice among `generic_consumer`, `personas`, `stakeholders` and `mixed`; `design` asks for a free-text `persona` on each question, tied to no list; a snapshot has neither personas nor search demand, and its questions come from the catalogue's patterns. Regulators, consumer associations and the press are easily taken for personas, though the assistants cite them rather than being asked by them.

**Approach:**
- `brief` gains a persona inventory beside the theme inventory, in `seeds.json` and in `brief.md`. Each persona has `id`, `label`, `group` (who chooses, who is already a customer, who buys for others, who works there, or one the operator names), `situation`, `decision`, `asks` (one or two questions as the persona types them) and `seeds` (the searches that persona would type). `demand autocomplete` sends persona seeds as it sends theme seeds and records the suggestions under the persona; `demand summary` prints them. A persona with no suggestion stays, and `brief.md` marks it as without search evidence. Bodies the assistants cite and nobody asks as (regulators, consumer associations, press) go in `sources_to_watch`, never in the personas.
- `design`: `study.json` carries `personas` copied from the brief. With an audience of `personas`, `stakeholders` or `mixed`, a question's `persona` is an id from that list, and `validate` refuses one that is not. DESIGN.md §Projects groups projects by the personas they serve, with questions that name the brand and questions that name none in different projects; the mix stays a warning. `review` and `method` print each persona with its situation and its questions.
- `snapshot`: after the dimensions, the operator names who will read the report and the persona behind each question, one line each. One seed per dimension goes to `demand autocomplete`, and the question starts from the top suggestion and the persona's situation. A host with no network skips the suggestions and the report's method says so. `validate` in snapshot mode requires a persona on every question.
- Files written before M27 read as before: `seeds@1` and `study@1` gain optional fields, and a study with no `personas` list keeps its free-text personas.

**Tasks:**
- [x] Test: unit — `seeds.json` with personas: `demand autocomplete` records each persona's suggestions, `summary` prints them, a persona with none is marked; `sources_to_watch` is kept apart
- [x] Test: unit — `validate` refuses a question whose persona is not in `personas`; a study written before M27, with free-text personas and no list, still passes; snapshot mode refuses a question with no persona
- [x] Test: unit — `review` and `method` print the personas with their situations and questions
- [x] Test: structure — BRIEF.md holds the persona inventory and `sources_to_watch`; DESIGN.md the grouping of projects by persona; SNAPSHOT.md the persona line and the suggestion step
- [x] Implement in `demand.py`, `design.py`, `snapshot.py`, `method.py`, `schema.py`; BRIEF.md, DESIGN.md, SNAPSHOT.md; the fictional example study gains three personas; ARCHITECTURE, README, CHANGELOG
- [x] Commit and push

**Done when:** the suite passes; a fictional brief with three personas writes their suggestions to `search-demand.json` and a persona table to `brief.md`; a fictional study with a question whose persona is outside the list is refused; a fictional snapshot carries a persona and a question built from a suggestion on every dimension.

## R8: Release 0.7.0 ✅

**Why:** M27 changes what `brief`, `design` and `snapshot` write and check; Sentl users get it through the release zip.

**Tasks:**
- [x] Version 0.7.0 in SKILL.md and the plugin files; CHANGELOG; tag; CI green; release with zip and sha256; install on both hosts

**Done when:** the release page holds the zip and its sha256, and both installed copies report 0.7.0.

## M28: Fixes from a three-project period deck ✅

**Why:** on 2026-11-09 a period report and deck on a three-project study, eleven runs and 790 answers, showed six faults. Each fault cost the reader something or broke one of the operator's rules.
1. **PDF without the browser sandbox, silently.** Since M13 (`13ce3c9`, 2026-10-29), `pdf.ENGINES` falls back to `--no-sandbox` whenever a sandboxed print fails, and `deck.py` reuses the list. Some hosts restrict unprivileged user namespaces with AppArmor, and the only Chromium on them is a build with no AppArmor profile, such as Playwright's. On such a host every PDF goes through the fallback, and `pdf` prints only "engine: chromium". The operator's rule: a browser never runs without its sandbox.
2. **A question lost from a whole period.** The study's criteria for one question changed between two runs, and a run inside the detection window gets `criteria_unknown`. The question is then dropped from that run as well as from the earlier one, so no run keeps it. Sentl's project read already settles the case: the question's `updated_at` lies before the run's start. `period` then says "the runs of the latest version are used" when none is.
3. **A fact miscounted.** Facts are matched on the exact string. A phone number written as "800 123456" or "800-123456" counted 8 of 14 answers instead of 14. `check` accepted "tutte le 14" in the text beside a chart that drew 8. One fact row also bundled a second claim that no answer states.
4. **`check` refused two sound sentences.** `ONE_ANSWER` matches any "un'altra", as in "un'altra azienda". A quoted menu label («Lavora con noi») was read as the writer speaking in the first person.
5. **Labels the reader quoted back wrong.**
   - The total of answers on the cover does not reconcile with the per-project totals on the next slide.
   - "a 5 risposte o meno".
   - A site's count over all answers stands beside an action's count over one question.
   - A site that shares the subject's name is listed among third-party sites, with nothing saying it is another company.
   - The run frequencies.
6. **Minor.**
   - `method` writes `####` headings where REPORT.md asks for `###`.
   - The facts block says "Sources: of 0 answers".
   - `deck` prints "facts (0 questions)" while drawing four.

**Approach:**
- **PDF:** the `--no-sandbox` engines go. When a sandboxed print fails with "No usable sandbox", the next engine is tried, and when none prints `pdf` and `pdf --deck` stop with exit 1. The message names the cause and the fix: a browser whose sandbox works on this host, or weasyprint. `doctor` reports whether a sandboxed print works. REPORT.md and DECK.md say the same in one line.
- **Period:** a run inside a detection window is first settled by the rubric and instructions its answers carry, when Sentl returns them and they are one version's. Then it is settled with the question's `updated_at` from the project read saved in the inbox. When `updated_at` lies before the run's start and the read holds the later criteria, the run takes the later version. `ingest` records the result, and `period` settles again a run on file with what the inbox holds. The rubric stays unknown only when nothing settles it. `period` names a question that no run keeps, in place of "the runs of the latest version are used".
- **Facts:** a phone number or other numeric identifier is matched on its digits. `check` refuses a fact row holding two claims. It also refuses a count in the text that differs from the count drawn in the figure beside it.
- **`check` patterns:** `ONE_ANSWER` matches only phrases about answers. Text inside « » or quotation marks is not read as first person.
- **Labels:**
  - The cover total names its parts.
  - A site's count states its base, and the base matches the action's base where both sit on one slide.
  - A cited site whose name matches the subject but which `study.json` does not own is labelled as another organisation of that name.
  - The frequency label says how often each project runs.
  - The minor faults of item 6 are fixed.
- **Out of scope:** a figure that measures answers confusing the subject with a namesake. As it stands, an action against that confusion has no measure of progress. Logged for a later milestone.

**Tasks:**
- [x] Test: unit — no engine in `pdf.ENGINES` or `deck.ENGINES` carries `--no-sandbox`; a print failing with "No usable sandbox" exits 1 with the cause and the fix; `doctor` reports the sandboxed print
- [x] Test: unit — a run inside a detection window, with the question's `updated_at` before the run's start, keeps the question; with no `updated_at` the question is dropped as before; `period` names a question no run keeps
- [x] Test: unit — a phone number with spaces or a dash matches the fact; a fact with two claims refused; a count in the text that differs from its figure refused
- [x] Test: unit — "un'altra azienda" passes; «Lavora con noi» passes; "un'altra risposta" still refused
- [x] Test: unit — the cover total names its parts; a site's count states its base; a namesake site labelled; `method` headings `###`; facts block and `deck` print their real counts
- [x] Implement in `pdf.py`, `deck.py`, `period.py`, `ingest.py`, `check.py`, `insights.py`, `method.py`, `doctor.py`; REPORT.md, DECK.md, ARCHITECTURE, CHANGELOG
- [x] Commit and push

**Deviations:**
- A sandbox failure does not stop `pdf` at once: the next engine prints, and exit 1 comes only when none does, so a host with weasyprint or a second browser still gets its PDF.
- The rubric each answer carries settles a run before `updated_at` does: Sentl's results return it, and it names the version directly.
- `check.py` needed no change: the new refusals live in `deck.py`, beside the deck's other checks.

**Done when:** the suite passes. No engine in the code prints without the sandbox. The 2026-11-09 period of the study that showed the faults, rebuilt with 0.7.1, keeps the lost question in the run that `updated_at` settles. Its deck passes `check` and prints with the sandbox on a host whose browser has a working sandbox.

## R9: Release 0.7.1 ✅

**Why:** M28 changes what Sentl users print and what `check` accepts.

**Tasks:**
- [x] Version 0.7.1 in SKILL.md and the plugin files; CHANGELOG; tag; CI green; release with zip and sha256; install on both hosts

**Done when:** the release page holds the zip and its sha256, and both installed copies report 0.7.1.

## M29: Redo a report of the same date, and catch an overflowing slide before the PDF ✅

**Why:** rebuilding a period report and deck with 0.7.1 on 2026-11-10 showed three faults. None changes a figure; each cost the writer a detour.
1. REPORT.md does not say how to redo a report of the same date. The writer had to work it out from the code.
2. The deck's `check` overwrites the report's path in `history/reports.json` with the deck's.
3. A slide that runs over its page is found only by `pdf --deck`. `check` passes a deck that then prints more pages than it has slides.

**Approach (confirmed 2026-11-10):**
- REPORT.md gains a short section on redoing the latest report: which command, what it keeps, and what it rewrites.
- `check` on a deck records the deck beside the report and never in its place.
- `check` on a deck estimates each slide's text against its box with the same measures the print uses, and refuses an overflow before the PDF. `pdf --deck` keeps its page count as the final word.

**Tasks:**
- [x] Test: unit — a deck `check` leaves the report path in `history/reports.json` unchanged and records the deck beside it; a report `check` after it keeps the deck; implement in `deck.py` and `common.py`; ARCHITECTURE, CHANGELOG; commit and push
- [x] Test: structure — REPORT.md holds the redo section; write it; CHANGELOG; commit and push
- [x] Test: unit — a slide whose text exceeds its box is refused by `check`; implement in `deck.py`; DECK.md, ARCHITECTURE, CHANGELOG; commit and push

- [x] Fixes from the independent review (2026-11-10): table cells and growing flex items lay out with their padding; lines also break where the browser breaks them (after a hyphen or dash followed by a letter); a theme's `line-height: normal` or percentage, and `rem` sizes, do not crash; a deck checked after an unattended draft report records what it says. Test: unit for each; the estimate stays within a few pixels of Chrome on the trial decks; commit and push

- [x] CI: the print test names the overflowing slide only where `pdftotext` is installed (GitHub's runner has none, so CI has been red since `14cce3f`); the test and release workflows install poppler-utils

**Done when:** the suite passes, a deck `check` keeps the report path, and an overflowing slide is refused by `check`.

**Deviations:**
- The tasks were split per fault, one commit each.
- The estimate lives in a new module, `fit.py`: it lays the slide's HTML out with the deck's style sheet and Arial's widths, and lands within a pixel of Chrome printing in Liberation Sans. A wider face (Inter, SF, Segoe UI) can still run over, so `pdf --deck` skips the estimate and its page count decides.
- The lists of questions are not estimated: the code flows them into columns.
- Review fixes: an inline block (a legend's swatch) is a break opportunity on both sides, as in Chrome, and balanced columns start from an even share of the height and grow until every item fits; both were found while comparing with Chrome. A draft report stays a draft when its deck passes: REPORT.md makes a draft final only through its own `check`, so the deck is found by its `deck` field and the draft outcome in `last-report.json` is kept.

## R10: Release 0.7.2 ✅

**Why:** M29 changes what `check` refuses on a deck and what `history/reports.json` records. Operator's go on 2026-11-10.

**Tasks:**
- [x] Version 0.7.2 in SKILL.md and the plugin files; CHANGELOG; tag; CI green; release with zip and sha256; install on both hosts

**Done when:** the release page holds the zip and its sha256, and both installed copies report 0.7.2.

## M30: The deck is the only report; the long report is no longer written ✅

**Why:** on 2026-11-11 the operator called the long period report unreadable: it is not something to show the person who uses the skill. The deck reads only the period the code builds (`history/periods/`, `history/material/`), never `reports/D.md`, so REPORT.md steps 6 to 10 (method sections, findings, changes, summary, the report's `check`) write a document no later step reads, at 20 to 40 minutes of model time per period. The snapshot ends the same way, with a short report offered as a PDF.

**Approach (operator's choices of 2026-11-11: stop writing the long report; the snapshot ends with a deck):**
- `report` reads the runs and builds the period (steps 1 to 5 as today), then goes on into `report/DECK.md`. One invocation gives the deck. Steps 6 to 12 of REPORT.md go, and so do the "Redo the latest report" section's report-only parts.
- The deck's `check` records the period in `history/reports.json` with the runs it read, so the next period starts after them with no report entry. Folders that already hold long reports keep working: their entries stay as they are.
- Unattended mode ends with the deck, and the deck's `check` records the outcome in `history/last-report.json`.
- `pdf` prints the deck; `--deck` stays accepted. No PDF, share copy or download is offered for `reports/D.md`, and none for `D.charts.md`.
- `snapshot`: step 9 builds the period of the one run and goes on into the deck; step 11 gives the deck's copy to send. `brief` and `design` start from the snapshot's deck and period as the first look.
- On web hosts the route offers the pack and the deck's copy to send, nothing else.
- Code that only the long report uses (the report's `check`, `charts`, the report page in `pdf`, sections the deck does not call) is removed once the suite shows nothing else calls it.
- `compare` is unchanged: its table goes to the operator in the chat.

**Tasks:**
- [x] Test: unit — a period whose only record is a deck that passed `check` bounds the next period (it starts after the deck's last run); an unattended deck `check` records `last-report.json`; implement in `deck.py`, `common.py`, `runs.py`; commit and push
- [x] Test: unit — `pdf` without `--deck` prints the deck; the long report has no page, PDF or share copy; remove `charts` and the report-only code the suite no longer reaches; commit and push
- [x] Test: structure — REPORT.md ends at the period and hands over to DECK.md; unattended mode ends with the deck; SNAPSHOT.md steps 9 and 11 lead to the deck; SKILL.md "When to use", routes and web-host rule name the deck as what the reader receives; README route table, "A first report, step by step", scheduled reports; ARCHITECTURE, CHANGELOG; commit and push
- [x] Fixes from the independent review and the two trials (2026-11-11). Test: unit for each; commit and push:
  1. A deck's `check` rewrites the entry of its date from the period it read (runs and bounds), on a redo and on an entry an earlier version wrote; a `file` whose report is gone is dropped. Today it keeps the old runs, so a run ingested later is pooled again by the next period.
  2. An unattended `check` that fails on a date that already has an entry records the period's runs, and the message after it says what is recorded.
  3. `snapshot resume` and `promote` treat a folder whose only record is an earlier version's report, with no deck, as a folder still to deck.
  4. `pack` carries an unattended draft deck and the material its `check` reads, so the draft can be fixed after `unpack`.
  5. A deck that passes `check` makes an earlier draft entry final, as REPORT.md unattended step 5 says.
  6. Playbooks write `pdf`, not `pdf --deck`; `period` says "period" in the chat, not "report"; the copy to send is named in the study's `report_language`.
  7. From the snapshot trial: the line on a page the code draws (`_page_seen`) looks for the subject's aliases, not only its label; today it states that a page leaves out the subject when the page names it by an alias.
  8. An excerpt that starts right after a Markdown `---` line is not refused as starting inside a sentence.
  9. A site's count is tied to the site with the wording DECK.md's own example uses ("by 25 answers"), not only with "cited" within 12 characters.
  10. A snapshot's method slide says it ran once, with no schedule; slide 2 says each question was asked once when the period has one round; the favourable/neutral scale is explained only when a slide uses it.
  11. DECK.md asks for three to five actions except when the evidence slides allow fewer, as on a snapshot of a few questions.
  12. The found slide of a deck with one block (a snapshot whose questions all name no subject) keeps its card as tall as its content: today the card fills the slide and the chart sits at its foot, under a gap.
- [x] Trial with no credits: a copy of a real snapshot folder (in the session scratchpad, never in the repo) goes from its period to a deck that passes `check` and prints; one monitored study folder goes from `report` to the deck in one invocation; independent review of the diff; fixes; commit and push

**Done when:** the suite passes; `report` and `snapshot` end with a deck that passes `check` and prints; no route writes or offers the long report; a second period after a deck-only first one starts after the first's runs.

**Deviations:**
- Trial (2026-11-11): a real snapshot copy went from its period to a 10-slide deck that passes `check` and prints with the browser sandbox; a monitored study written by 0.7.x went from `report` to its deck in one invocation (14 slides), and after the fixes its entry is rewritten from the period, with the gone report's `file` dropped. The review found five faults and the two trials seven more; all twelve are fixed above. One more fix after them (`0ad2fb0`): a snapshot's deck promises no next report. The trial copy needed two domains its study had left out, a study fault, not the skill's.
- Task 1: the deck's `check` already wrote a deck-only entry with its runs (since 0.7.2), so the bounding tests are guards, proven by breaking the record; the new code is the unattended draft and a draft deck made final. The snapshot deck test is in `test_snapshot.py`.
- Task 3 ran before task 2: the structure suites check every playbook and README command against `monitor.py --help`, so the docs moved to the deck first and the code goes after them. Task 3 also carries three code changes the playbooks rely on: `deck` asks for the operator's missing answers (the gate `method` held), `snapshot resume` prints `deck` where it printed `report`, and `promote` needs a passing deck. `report/INSIGHTS.md` is removed with the long report's steps. Unattended, the deck's reader's test and audit are left to the operator. ARCHITECTURE's sections on the long report (§The report, §Charts for a deck, the report's `check` in §`history/reports.json`) go with their code in task 2.
- Task 2: `charts.py`, `method.py`, `examples/` and the long report's `check`, page and share copy are removed; `span` and `measured` moved to `common.py`. `check` on `reports/D.md` or `.draft.md` exits 2 and names the deck. The theme's `footer` key is no longer read, since only the long report's page printed it. `pdf` now says when a theme's logo cannot be read, as the long report's `pdf` did. The refusal for runs a slim pack lacks names the period, since only `period` reaches it.
- Fixes task, item 4: `check` reads only the period and its runs; the material goes in the pack because `deck` builds the figures file from it, which fixing the draft needs. Item 6: "period" replaces "report" in the chat of `runs`, `pending`, `pack` and `unpack` too, and in the material's heading.
- Fixes task, item 10: a deck with no rated block keeps the method slide's note on which assistants get which questions, without the scores heading. Item 12: `fit` does not model a flex item that grows, so the test reads the computed `flex` of the cards and the slide's height; a Chrome screenshot confirmed the layout.

## R11: Release 0.8.0 ✅

**Why:** M30 changes what `report`, `snapshot` and `pdf` produce. Operator's go on 2026-11-11 ("via su tutto").

**Tasks:**
- [x] Version 0.8.0 in SKILL.md and the plugin files; CHANGELOG; tag; CI green; release with zip and sha256; install on both hosts (tag on `08da95f`; the release zip equals the local build, sha256 `8c6416cc…`)

**Done when:** the release page holds the zip and its sha256, and both installed copies report 0.8.0.

## M31: A project with no runs in a period keeps its own window

**Why:** found by the M30 review on 2026-11-11, older than M30 (`period.py`): a project with no runs in a period is left out of the entry's `runs`, so its next window starts after the latest start of any project. A run of that project that started earlier and was still being judged when the period was built would never be pooled. Not reproduced yet.

**Tasks:**
- [ ] Reproduce on a two-project fixture; if it holds, the entry records each project's cut, test first; commit and push. Needs the operator's go.

**Done when:** a run of a project with no runs in the previous period is pooled exactly once.

## M32: A place name beside "cited most" is not a site

**Why:** in the snapshot trial of 2026-11-11, `check` refused "la pagina su Verona del sito più citato" as "Verona is cited most… a tie is no most": it read the city in the page's description as the name said to be cited most. A false refusal; the writer rephrased. Needs the operator's go.

**Tasks:**
- [ ] Test: unit — a sentence naming a place before "the site cited most" is not read as that place being cited most, and a real tie is still refused; fix in `deck.py`; CHANGELOG; commit and push

**Done when:** the sentence above passes `check` and a tie written as "most" is still refused.

## M33: A quick deck from the same period ✅

**Why:** the operator asked on 2026-11-13 for a quick version of the period deck, with the PDF of the archived standalone snapshot skill as a reference only (that skill stays as it is, for its own users). The full deck needs the assistant to write the opening, the answers, three to five actions after reading the cited pages, and every block's text, then a reader's test and an audit; most of a deck session goes there. The quick deck keeps what the code draws and asks the assistant for one sentence and one quoted excerpt per dimension. No actions. Operator's go for a prototype on 2026-11-13 ("generane uno come l'hai in testa e lo valuto").

**Shape under evaluation:** cover; one slide per project, one row per dimension with the code's figure (named x of y for a question naming no subject, favourable x of y otherwise), one sentence with the fact behind the figure, and one verbatim excerpt with the assistant and the question it answers; one slide with the sites cited most and how the reading was made. Two slides plus one per project.

**Tasks:**
- [x] T1 Prototype, outside the skill: one quick deck from a real three-project period, with the full deck's style, for the operator to evaluate (no client deck comes from it). Five slides against the full deck's fourteen; 16 dimensions, one sentence and one excerpt each, every count checked on the answers. Waits for the operator's evaluation before T2.
- [x] T2 The quick deck in the code (operator's go on 2026-11-13: "perfetta. procedi."), test first, in a module of its own (`quick.py`) that reuses the full deck's model, excerpt and figure checks, fit estimate and print:
  - `deck --quick` writes `reports/D.quick.json` (schema `sentl-monitor/quick@1`) and the same figures file as the full deck, and no `deck.json`. The code sets the slides and rows: one slide per project of the period, a second one when a project has more than six dimensions; one row per dimension in the study's order. The writer fills, per slide, `question` (the project's question in the reader's words) and `title`, and per row `says` and one `excerpt` (`text`, `question`, `assistant`, as the full deck's excerpts).
  - The code draws each row's figure: answers naming the subject, x of y, with the competitor named most, for a question naming no subject; favourable x of y with a bar of favourable, neutral and unfavourable otherwise; both when a dimension has questions of both kinds. The cover, the feet and the last slide (the sites cited most on each kind of question, the subject's own marked, and how the answers were read) are drawn from the period alone.
  - `check reports/D.quick.json` refuses: a marker left; a slide or row that is not the period's; a text over its length; an excerpt not verbatim in that assistant's answers to a question of that row's dimension, or cut inside a sentence without `[…]`; a figure the period does not hold; a word about the machine, the full deck's jargon, first person; "all", "none", "never", "always" the figures do not bear out; a slide the estimate finds taller than its page. A passing quick deck records the period in `history/reports.json` with `deck` naming it, so the next period starts after its runs; a quick deck is never the earlier edition a full deck compares its actions with, and `pack` carries the file the entry names.
  - `pdf --quick` prints `reports/D.quick.html` and `.pdf`, refuses a page count other than the slide count, and copies the PDF to `reports/share/` under the share name with the quick deck's kind.
  - Done 2026-11-14: `quick.py`, 45 tests; on a real three-project period `check` refused 18 points of the prototype's text (cuts without […], counts read by hand, a long title) and passed once they were fixed; `pdf --quick` printed 5 pages for 5 slides. A quick deck checked on a date whose entry holds a full deck that passed leaves that deck as the record.
- [x] T3 Playbooks: `report/QUICK.md` (what the writer fills, the rules `check` applies, how to choose the excerpt); `report --quick` in SKILL.md and REPORT.md; the snapshot's step 9 asks the operator for the full or the quick deck; README and ARCHITECTURE list the route and its files
- [x] T4 Release 0.9.0: CHANGELOG, version, tag, CI green, release with zip and sha256, install on both hosts; a quick deck drawn by the installed skill from a real three-project period passes `check` and prints one page per slide
  - Done 2026-11-14: tag on `8b491ea`, CI green, the release zip equals the local build (sha256 `f08761bd…`), installed for Claude Code and for Codex/opencode; the installed skill drew a quick deck of a real three-project period that passed `check` and printed 5 pages for 5 slides.

**Done when:** the operator has approved the prototype's shape, and the skill draws a quick deck from a period with `check` passing.

## M34: What a reader of the full deck stops on, the small fixes ✅

**Why:** on 2026-11-14 an independent reviewer read three full decks sent to clients as their marketing manager would, then traced each problem to the skill. The operator approved every fix ("falle tutte"). These five are small and touch the drawn slides, the labels and `check`.

**Tasks:**
- [x] T1 The question with the most unfavourable answers in a block is drawn as a row of its own on an evidence slide and carries an excerpt: `_worst_shown` asks for that question, not for any unfavourable excerpt. In one deck, a question on public controversies (12 of 18 unfavourable) and one on complaints (10 of 14) were folded into topics without an excerpt. DECK.md: "no action" is never written in the deck; the reason goes in the notes to the operator.
- [x] T2 `found.title` and the first action rest on the same finding: the deck records `found.block`, the block the title is about, and `check` refuses a first action of another block. Two readers asked why the first action was about one topic when the title spoke of another.
- [x] T3 The facts slide shows no favourable column: an answer stating today's figure was drawn as neutral or unfavourable by its rating, a visible contradiction with a hidden criterion. Under a facts excerpt the slide prints whether the answer states today's figure or an old one.
- [x] T4 Labels the test readers stopped on in every round, and the writer cannot change: the overlap note ("4 of the questions of the other columns, 64 answers"), the spread line on the method slide, the presence card's note on competitors not measured, the cover's "first reading" beside the method's "readings in the period", and a single project's name with an ISO date as a slide's kicker. Each label passes the label test (shown one value under it, a reader can say what it asserts).
- [x] T5 A snapshot with one block draws its card and its actions without a half-empty slide, and an evidence slide with one row carries up to three excerpts, one per assistant.

**Done when:** each fix has a test, the full suite passes, and a trial deck redrawn from a copy of a real three-project period shows them.

## M35: Answers about a namesake are counted apart ✅

**Why:** in one deck many answers to questions on the subject described another company with the same name (a listed company elsewhere, a furniture maker), and the ratings counted them among the favourable ones. The deck then told the reader the measure could not be trusted. Any subject whose name another company shares has this problem. Approved 2026-11-14.

**Tasks:**
- [x] T1 `study.json` records `subject.namesakes`: each with a label and the markers that identify it in an answer or a cited page (place, domain, product, listing). `schema` validates it; `adopt` and `brief` ask the operator for namesakes, and `brief` looks for them in the search suggestions and in a probe of the answers.
- [x] T2 `period` marks an answer that describes a namesake (its markers in the answer or its cited domains) and counts those answers per question, dimension, project and model; the material and the figures file show the count and the excerpts.
- [x] T3 The deck's favourable figure counts only the answers about the subject: the bar gets a part of its own for the answers about a namesake, with its count and label; the description rows, cards and tables do the same, and `check` accepts those counts. DECK.md: the writer gives the count, never says the measure is wrong.
- [x] T4 `design` writes into the rubric of a question on the subject that an answer describing a namesake rates 1, so later runs agree; `setup` saves it on the operator's go.
- [x] T5 Tests on a fixture with a namesake; a copy of a real period redrawn with its namesakes recorded.

**Done when:** a period with namesake answers draws them apart, with the favourable figure on the subject's answers alone.

## M36: What a reader of the full deck stops on, the medium fixes ✅

**Why:** the same review as M34, approved 2026-11-14.

**Tasks:**
- [x] T1 Presence by market: a study whose topics on questions naming no subject are different markets (cities, customer segments) draws one position per topic, never a rank pooled across markets; `deck.json` records `by_market`, DECK.md asks the reach answer per market. In one deck "fourth of nine" summed a home market where the subject equals the leader with one where it is absent.
- [x] T2 A deck on fewer than six answers per question (a snapshot) says on the second slide that it reads whether the subject is named, not how often; its presence card names the assistants that name the subject instead of a bar; `check` refuses a comparison resting on a difference of one answer.
- [x] T3 The sources slide says what each site does for the subject: its pages the assistants read and where the actions are; review sites are grouped, with the answers citing them. DECK.md drops the rule that makes the writer explain why a site has no action.
- [x] T4 Above eight topics in a block, a fourth evidence slide, so no title lists seven topics.
- [x] T5 Former names as a recorded fact: `study.json` marks an alias as former; `period` counts answers carrying only the former name and the pages they cite; the deck can propose a `wrong_fact` action on a page that still carries it.

**Done when:** each fix has a test, the full suite passes, and the trial deck shows them.

## R12: Release 0.10.0 ✅

**Tasks:**
- [x] Version 0.10.0, CHANGELOG, tag, CI green, release with zip and sha256, install on both hosts

**Done when:** the release page holds the zip and both installed copies report 0.10.0.

## M37: The deck says each thing once, in fewer words ✅

**Approved:** the operator, 2026-11-14 ("si procedi con M37").

**Why:** on 2026-11-14 the operator asked for reports that get to the point. The three full decks sent to clients before 0.10.0 carry 3,704, 1,774 and 3,231 words; their content slides hold 220 to 400 words each. About two thirds of those words are drawn by the code, not written: a card prints its figure, then a note restating it, then a legend with the same counts; an excerpt repeats in full the question already in the slide's table; slide 2 lists the assistants per column and again in the method; the sources slide carries a footnote on how its columns add up and a count beside every site. The written third is also long: a slide's reading runs to 35 words, an action's what and why to about 30 each.

**Tasks:**
- [x] T1 Cards: the writer's text under a card does not restate the card's figure (`check` refuses it); the code's note under the presence card is one line (the position, with the tie noted in a few words); the bar's legend is the only place the three counts appear.
- [x] T2 Evidence slides: an excerpt whose question is in the slide's table points to that row instead of printing the question again; the assistant stays. `MAX_WORDS` for an excerpt goes from 40 to 30.
- [x] T3 Slide 2 and the method slide: each column says who asks and how many questions and answers, with one example question; the assistants are listed once; the method says in two sentences where the questions come from and how an answer is rated. The labels rewritten in M34 T4 keep their wording.
- [x] T4 Sources slide: no footnote on how columns add up; beside each site, the count of answers citing it, nothing else, and the split by whether the answer names the subject only where it changes what the reader does (M36 T3 says what each site does for the subject).
- [x] T5 Word limits the writer works to: a slide's reading at most 25 words, a title at most 20, an action's what and why at most 20 each; `check` names each text over its limit. A content slide (not the cover, not the questions' appendix) above the ceiling (T7) is refused, naming the slide and its longest texts. DECK.md and QUICK.md: one fact per sentence, never a figure the slide already draws.
- [x] T6 The quick deck under the same rules where they apply (row sentence, excerpt length).
- [x] T7 Repeats the code draws (added 2026-11-14): an evidence slide opens with its group's short label ("Domande su Avenello") instead of slide 2's question, and the found slide's cards name their group the same way instead of printing slide 2's questions again. The action strip on an evidence slide no longer repeats the site's count, and the actions slide leaves out the code's site line when the action's why already gives that count. The content slide ceiling is 230 words, not 180.

**Measured on the aggregated trial deck (2026-11-14):** with T1-T6 and every writer text at its limit, the content slides went from 2,961 words (M36) to 2,444 and ten of twelve stayed above 180 (top 236): most of what was left is drawn by the code. The operator chose (2026-11-14) to remove the repeats (T7) and set the ceiling at 230, over one excerpt per evidence slide and a shorter action strip, which would have reached about a third fewer words.

**Done when:** each rule has a test, the full suite passes, and the aggregated trial deck redrawn under the new rules has every content slide at 230 words or fewer and about a fifth fewer words in total, with the same findings and actions.

**Result (2026-11-14):** the aggregated trial deck, rewritten to the new limits with the same four actions and the same findings, passes `check`; its content slides hold 2,345 words (2,961 in M36, 21% fewer), the longest 226. Full suite green.

## R13: Release 0.11.0 ✅

**Tasks:**
- [x] Version 0.11.0, CHANGELOG, tag, CI green, release with zip and sha256, install on both hosts

**Done when:** the release page holds the zip and both installed copies report 0.11.0.

## ✅ M38: A summary after the opening and the suggested actions at the end

**Status:** done 2026-11-16 (operator's go the same day).

**Why:** on 2026-11-16 the operator relayed the feedback of a client's executive who read a full deck: executives and managers want a summary slide right after the introduction and a closing slide with the suggested actions. The full deck already has both, in a form that does not serve that reader. Slide 3 ("Cosa abbiamo trovato") is three cards of charts with one sentence each, and it does not read as a summary in thirty seconds. Slide 4 ("Cosa fare") comes before the evidence, so a reader who goes through the deck closes it on the list of questions. The quick deck has neither slide. The operator's choices (2026-11-16): the actions only at the end of the full deck, not at both ends; in the quick deck, actions drawn from what the answers show, on the subject's own pages or as checks, never requests to third parties.

**Tasks:**
- [x] T1 Full deck, slide 3 "In sintesi" ("In short"): `found.title`, then per block its group label, the block's headline figure drawn by the code (x of y) and the sentence of `found.answers`, then one line with the first action, drawn by the code from `actions[0].what`. The presence ranking (the subject against the names monitored) moves to the first evidence slide of `reach`; the bars of the description and facts cards are dropped, since their evidence slides draw them. `check` holds the slide to a ceiling of its own, set from the trial decks at about 100 words with what the code draws, and the found answers keep their 25 words.
- [x] T2 Full deck order: cover, slide 2, "In sintesi", the evidence slides, the sources slide, "Azioni suggerite" ("Suggested actions"), then an appendix with the method and the list of questions, each page of it marked as appendix. The slide of an earlier edition's actions, when a period has one, stands just before the suggested actions. The actions table keeps pointing each action to its evidence slide by number.
- [x] T3 Quick deck, slide 2 "In sintesi": a title (the period's main finding, at most 20 words) and per project its name, the project's headline figure drawn by the code and one sentence (at most 25 words, not the project slide's title again). `check` applies the full deck's rules on figures and words.
- [x] T4 Quick deck, last slide before the sites and method "Azioni suggerite": one to three actions, each with `what` and `why` at most 20 words. An action works on the subject's own pages or asks to check a page the answers cite; `check` refuses a `what` asking a third party for a change, and a `why` without a count the quick deck draws on a row.
- [x] T5 Playbooks and docs: DECK.md (the summary, the order, the appendix), QUICK.md (summary and actions, how to find an action without opening pages), ARCHITECTURE, CHANGELOG; Italian and English labels.
- [x] T6 Trial: the aggregated trial deck and a real three-project period redrawn as full and quick decks under the new rules, with the same findings and actions; both pass `check` and print one page per slide; sent to the operator.

**Done when:** each rule has a test, the full suite passes, and the trial decks open with a summary a reader takes in under a minute and close on the suggested actions.

**Result (2026-11-16):** the four trial decks (two full, two quick, three projects each) pass `check` and print one page per slide; their summaries hold 118 and 118 words (full) and 108 and 105 (quick). The code draws about 50 words on a full summary of three groups, so `SUMMARY_WORDS` is 120 rather than the 100 planned, which would have left about ten words for each sentence. Choices the plan left open: the slide of what changed stays right after the summary; the line on competitors not asked the questions about the subject moves to the method's limits; the ranking is a line of text under the first presence chart, not bars; the check on figures said again and again reads the summary only; the quick summary names each project as Sentl does and has no first-action line; the quick actions slide is headed "Azioni suggerite" with no title of the writer's. Sending the decks to the operator is the session's that ran the trial.

## R14: Release 0.12.0 ✅

**Tasks:**
- [x] Version 0.12.0, CHANGELOG, tag, CI green, release with zip and sha256, install on both hosts

**Done when:** the release page holds the zip and both installed copies report 0.12.0.

## M39: A snapshot is designed as a study is, and differs only in what the schedule brings ✅

**Status:** approved 2026-11-16; done 2026-11-17. T1–T17 done (T12–T17 found by the live check of T10, each on the operator's go of 2026-11-17).

**Why:** the operator's principle (2026-11-16): a snapshot is a project without a schedule. The depth of the analysis, the starting points and the choice of models follow the same reasoning on both routes; only what the schedule brings differs. A project has a frequency and a monthly credit budget, set against the plan's monthly credits and the credits available; a snapshot has one cost, set against the credits available. Today the two routes part at the first step:

- `snapshot` picks four or five catalogue entries with one question each (SNAPSHOT.md §3, ARCHITECTURE §`study.json`). Its `themes` is empty, it records no origins and no volumes, and each question carries its persona in plain words. Google suggestions come from one seed per dimension. `design` derives the dimensions from themes with origins, five to seven per project of at least two questions each, and groups the projects by the brief's personas.
- Neither route says how to choose the models. Both say only that the operator chooses from `models.json` with each tariff shown.
- The cap of four or five questions is the skill's, not Sentl's. `create-snapshot-tool` (description read 2026-11-16) sets no limit on dimensions or questions. It refuses a schedule, runs one round per run, and lets a snapshot run again, each run spending credits. On 2026-11-16 a prospect study of 45 questions was planned as five projects because the skill's cap was taken for Sentl's.

**What stays different between the two:**

| | Project | Snapshot |
|---|---|---|
| Schedule | daily, weekly or monthly | none |
| Answers per question and model | rounds × the runs a period pools | rounds per run, as a project; the skill starts one run per snapshot and reads every completed run it holds |
| Cost shown | credits per run, runs per month, monthly budget against the plan's monthly credits and the credits available | the credits of its one run, which include the rounds, per snapshot and in total, against the credits available |
| Plan slot | one | none |
| After the deck | the next period | keep, delete, or follow the subject |

**Design:**

- Several snapshots come from the rule that makes several projects. Sentl computes one score per run, so questions naming the subject and questions naming no brand go apart, and so do persona groups. Capacity plays no part, since Sentl sets no cap. The skill proposes the split and the operator chooses which snapshots to run, each shown with its models and credits.
- A smaller first look stays possible through the budget. When the operator sets a budget below the design's cost, the skill proposes which snapshots or dimensions to leave out to fit it. The operator chooses. What is left out is told in the chat and recorded in `narrative.design_rationale` with its reason.

**Tasks:**

- [x] T1 One rule, written once, in a section both DESIGN.md and SNAPSHOT.md refer to. It covers themes with origins, then dimensions (five to seven per project, each from a theme, two or three questions each), then projects (split by persona group and by naming the subject or no brand), then personas along the funnel. ARCHITECTURE §`study.json` drops the four-or-five rule.
  The funnel is a suggestion, not a check: the playbook proposes it as the default way to spread each persona's questions (discovery naming no brand, comparison with the foils, the decision on the subject's offer, the experience after), and the operator is free to set the questions another way or by another framework. `narrative.design_rationale` records the framework used. No new field and no `validate` rule.
- [x] T2 A snapshot starts from `brief`, with what a prospect gives. Step 2 is skipped when there is no client material. Themes come from the operator's remarks, the search suggestions and a probe. Personas are written as a list, as in a study. Volumes are fetched only when a keyword-data tool is connected and after the operator's yes. SNAPSHOT.md §2–4 hands over to `brief` and `design`. The seeds are the brief's, per theme and persona, no longer one per dimension.
- [x] T3 A `study.json` of kind `snapshot` has the fields and checks of a study:
  - `rounds` on each project, default 3, as a project has;
  - no `runs` field, no `schedule`, no `report_every`.
  `payload` puts `rounds` in the `create-snapshot-tool` arguments, as it does for `create-project-tool`, and sends it through `update-project-settings-tool` when the snapshot exists. A refusal of the rounds stops the route with Sentl's code and message, as any write refusal does; there is no fallback to several runs.
  `validate` and `review` run the study's checks on it, plus the absence of a schedule. A snapshot folder made before M39 (four or five dimensions, empty `themes`) still validates under its old rules, and `report`, `deck` and `compare` still read it.
- [x] T4 Models, one reasoning for both routes, written once. For each project or snapshot:
  - the assistants its audience uses, from what the operator or the brief records, never an invented share of use;
  - at least two model families;
  - at least one model that searches the web and cites its sources;
  - the tariff per call.
  `review` prints, per project, each model with its tariff and the credits of one run. Projects of one study may have different models.
- [x] T5 Cost. For a study, `review` prints the credits per run and the monthly budget from the schedule and rounds, against the plan's monthly credits and the credits available. For a snapshot, it prints the credits of its one run, which include the rounds, per snapshot and in total, against the credits available, at the proposed 3 rounds and at 1 round. Before any run, `snapshot` shows Sentl's `estimate-run-tool` for each snapshot.
- [x] T6 Several snapshots in one folder:
  - `payload`, `bind`, `resume` and `ingest` treat each project of a snapshot study as one snapshot in Sentl;
  - the skill starts one run per snapshot; the runs start one after the other, each once the previous is final, and each after its own yes on its estimate, since Sentl's `trigger-run-tool` asks a new yes for every run of a snapshot;
  - `ingest`, `resume` and `period` accept every completed run of each snapshot, however many there are;
  - the period pools every completed run of every snapshot, as a study's period pools a project's runs;
  - the full and quick decks are the study's, on that one period, and count the answers per question and model from what was pooled.
- [x] T7 Following a snapshot becomes `setup` on the same `study.json` with a schedule, `rounds` and `report_every` added. The snapshot's period stays as the first look. SNAPSHOT.md §10 drops "go on with `brief` and `design`".
- [x] T8 Tests:
  - `validate` gives the same verdict on a study and on the same study as a snapshot, apart from schedule and report cadence.
  - A fixture of a fictional subject, written both ways, carries the same themes, personas and models; a snapshot cut to a budget records what it left out in `design_rationale`.
  - A snapshot folder of the old shape validates, reports and compares.
  - `resume` finds the next step across several snapshots.
  - One snapshot with three completed runs at rounds 1 gives one period with three answers per question and model.
- [x] T9 Playbooks and docs: SNAPSHOT.md, DESIGN.md, BRIEF.md, SETUP.md, ARCHITECTURE, CHANGELOG, README's route table.
- [x] T10 Live check on the next prospect study, on the operator's go for each write and run: designed through `brief` and `design`, run as snapshots on Sentl, one deck.
  - Result (2026-11-17): a prospect study of three snapshots (24 questions, three to four assistants, five runs a snapshot, 15 in all) went through `brief`, `design`, the snapshots' creation and saves on the operator's go, `download`/`import` of the exports, `bind`, `ingest` and one period; its full deck (13 slides) and quick deck (7) pass `check` and print one page a slide. It found T12–T17, each fixed before the deck went on.
- [x] T11 Fixes from an independent review of T1–T9 (2026-11-16), each with a test that fails before the fix. Approved by the operator on 2026-11-16.
  - Runs ingested after a snapshot's deck has passed: `resume` compares the ingested runs with the runs the passed deck recorded, and sends the operator back to `period` and `deck` instead of `end`. A rebuilt snapshot period replaces the snapshot's deck instead of becoming a second edition that compares a run with a pool holding it. After `promote`, a run of a set-aside snapshot is refused by the study's `ingest`.
  - `ingest` refuses a run whose `project_id` is not the one bound to `--project`, including the ids set aside under `snapshots`.
  - `period` with a snapshot of `study.json` never created or never run: no crash, and the message names the snapshots left out of the deck.
  - `resume`: a closed snapshot's listing is ignored, and a folder whose snapshots were all deleted before a run says so instead of sending the operator to the deck.
  - The test fixtures' runs carry the rounds of the design, so the comparison tests after `promote` compare figures.
  - A snapshot created in Sentl answers `get-project-tool` without `schedule_frequency` (read live on 2026-11-16, snapshot of a prospect study); `bind` refused it with exit 5. The field becomes optional in the schema of `get-project-tool`, with a test on a saved snapshot response of that shape.
  - BRIEF.md §4 keeps the fallback for a host with no network (no `suggestion`, tell the operator), and SNAPSHOT.md says that every start of a snapshot run sends `confirm: true` after the operator's yes.
- [x] T12 `download` and `import` read an `export-runs-tool` file of `schema_version` 2. Found live on 2026-11-17: the exports of three snapshots of a prospect study were refused with exit 5 ("has schema_version 2; this skill reads 1"). Sentl moved its read tools to version 2 on 2026-11-09, and the only change it records for that version is that a snapshot's row has no `schedule_frequency` and no `is_active`. The skill reads such a row since T11. Changes:
  - `exportfile.SCHEMA_VERSIONS` becomes `(1, 2)`.
  - A test imports a version-2 export of a snapshot whose project has no `schedule_frequency` and no `is_active`, then ingests one of its runs.
  - A test checks that a version-3 export is still refused with exit 5 and that nothing is written.
  - The ARCHITECTURE and CHANGELOG lines that name the version read are updated.
- [x] T13 A version recorded by `bind` is dated when Sentl saved the questions, and a run ingested under a version that is no longer the one in force at its start is matched again. Found live on 2026-11-17: three snapshots of a prospect study were bound empty, their questions saved, run five times each, and bound again only after the runs. The second `bind` dated the version with the time it ran, so `ingest` matched the 15 runs against the empty version 1: every answer unmatched, 0 expected, no figure. A second `ingest` of a run answers "already ingested; nothing changed". Sentl gives each dimension and question an `updated_at`; the saves were 8 to 61 seconds before each first run. Changes:
  - `bind` records a changed version with `recorded_at` set to the latest `updated_at` of the saved project's dimensions and questions, when Sentl gives one. The date is no later than now and no earlier than the previous version's `recorded_at`. Without `updated_at` it stays now. A `bind` that finds the saved project unchanged moves the latest version's `recorded_at` back to that save time when it is earlier, within the same bounds, and says so: a late `bind` already recorded is corrected by binding again.
  - `ingest` of a run already in `history/runs`: when the version in force at the run's start is not the version it was matched against, it matches the run again from the saved results, replaces the file and says so. Otherwise it answers as today.
  - Tests:
    - a project bound after its run is dated at the save, and the run is matched;
    - a run ingested before a late `bind` is matched again by a second `ingest`;
    - a `bind` with no change leaves the ingested runs as they are;
    - a version recorded late is dated at the save by a second `bind`.
  - CHANGELOG and ARCHITECTURE (§versions, §ingest).
- [x] T14 A theme that feeds several dimensions is read by `deck` and `deck --quick` as `validate` reads it. Found live on 2026-11-17: a prospect study whose six themes each give `dimension` as a list of keys passed `validate` (`design.py` reads a key or a list), and `deck` and `deck --quick` both stopped with exit 6 ("unhashable type: 'list'") in `adopt.missing_answers`; `deck.build_model` reads the field the same way. Changes:
  - One helper returns the keys a theme feeds, a key or a list, and every reader of `themes[].dimension` uses it: `validate`, `missing_answers` (a theme counts when one of its dimensions is measured) and `build_model` (a theme's origins count when one of its dimensions is asked).
  - DESIGN.md §3: a theme's `dimension` is the key of the dimension it feeds, or the list of keys when it feeds several (ARCHITECTURE §`study.json` already says so). `review` lists a theme's keys separated by commas.
  - Tests: `deck` and `deck --quick` on a study whose theme feeds two dimensions write their files, and that theme's origins appear in the deck as for a theme of one dimension; such a theme without origins is named; `review` prints both keys.
- [x] T15 A snapshot's project is shown by its own name, the summary leaves the writer the same room whatever the number of figures, and a facts slide whose rows carry a source line is drawn dense when it needs to be. Found live on 2026-11-17 on a prospect study of three snapshots: `check` failed with five problems, and three of them came from the code, not from the writer's texts. Changes:
  - Names: `deck._short` (read by `deck` and `deck --quick`) takes off only a leading subject label, so a project named as SNAPSHOT.md step 3 says, `Snapshot · <subject> · <project> · <D>`, reached the summary, the method table and the quick deck with "Snapshot", the subject and the date; on the summary those four labels took 38 of its 120 words. A name of that form is shown as `<project>`; any other name is read as today.
  - Summary: `SUMMARY_WORDS` counted the whole slide, 120 words, about 50 of them the code's for three figures. With two projects in two of the three blocks (two audiences, so one figure each) the code drew about 78 and left the writer 42 for the title, three answers and the first action. The ceiling now counts the writer's texts only, and holds the room the writer has today with three figures (70 words on the full summary; on the quick summary the same room, measured on the M38 trial decks); the figures and labels the code draws are not counted, and the page-fit check keeps guarding the layout. REPORT/DECK.md, QUICK.md and ARCHITECTURE.md state the new rule.
  - Facts slide: `_rows` estimates a slide's height at one line a row and draws it dense above 8, but a fact row carries a second line (its source and date), so five fact rows counted 5 and the slide ran over its page by about one line. A fact row with a source line counts two. `.dense` (16px) came after `.long` (15px) in the stylesheet, so a dense slide of long labels drew larger type and ran over by about three lines instead of one; `.dense.long` keeps 15px.
  - Tests: a snapshot-named project shows only its project part in `deck` and `deck --quick`; a summary whose code draws five figures passes with the writer at the ceiling and fails one word above it, on both decks; a facts slide of five rows with source lines is drawn dense; a dense slide of long labels keeps their 15px.
  - Result (2026-11-17): the quick summary's ceiling is 70 as well, so both decks read the one `SUMMARY_WORDS`. Measured on a quick summary of the trial decks' shape built from the test fixture, three projects with both figures each: the code draws 44 words plus the projects' names, 47 to 53 with names of one to three words, which left the writer 67 to 73 of the 120. The quick deck draws at most two figures a project, so its test has three projects and six figures: beside two projects the code draws 35 words, and the old ceiling would not have failed at 70. A snapshot's name is parsed once, `common.snapshot_parts`, read by `deck._short` and `snapshot._study_name`.
- [x] T16 The summary of a deck whose blocks draw several figures fits its page. Found live on 2026-11-17 on the same study, after T15: with two projects in two of the three blocks (two audiences, so one figure each), the summary measured 744 px in Chrome against a page of 720 with every text of the writer's at its minimum. The figures column is 260 px wide: a project's name beside its figure and the caption wrap, so a row of two figures is 212 px tall where its found answer takes 57. `check` asked the writer to shorten texts that could not make it fit. Changes:
  - In a block of several figures, each project's name stands on a short line of its own above its figure, the figure on one line, and the caption leaves out the subject, which the names already give ("risposte favorevoli" instead of "risposte favorevoli a <subject>", which read as the group's figure above a facility's). The figures column takes the width the figures need on such a summary. The size of the layout is set by measuring it in Chrome on a summary of three blocks with two figures in two of them and project names of up to four words: with a one-line title, three found answers of two lines and a first action of two lines, it fits a page.
  - `check` says when what the code draws on the summary runs over the page by itself, instead of asking the writer to shorten: "the figures the code draws on slide 3 run over the page by themselves: report it".
  - `check`'s estimate of a slide's height is read against Chrome on the same deck; where they part by more than a line on a slide `pdf` refuses, the estimate is corrected in this task (Chrome measured 730 px on a second facts slide and 733 on the method slide that the estimate put at 709 and 674).
  - Tests: the summary HTML of a block of two figures puts each name on its own line and a caption without the subject; a summary of one figure a block is drawn as today; `check` reports a summary whose drawn part alone runs over the page in the new words.
  - Result (2026-11-17): a summary where a block draws several figures takes the class `several`: its figures column is 240 px (260 before; the widest caption without the subject, "risposte che riportano il dato di oggi", takes 237), its rows are padded 12 px (18) and 10 px apart (14); each name is 15 px bold on a line of 18 px, 4 px below the figure before it, and the figures keep 32 px. Measured in Chrome at 1280 px on a copy of the prospect study, the writer's texts unchanged (a title of one line, answers of two, a first action of two): slide 3 went from 770.4 px to 694.9, its rows from 123.8, 211.9 and 159.5 px to 111.8, 157.9 and 157.9; the estimate agrees within 0.1 px. `check` passed and `pdf` printed 13 pages for 13 slides. The 730 and 733 px read earlier came from a window 1265 px wide, a scrollbar taking 15 px: at 1280 px Chrome measures those slides at 708.6 and 673.5, the estimate at 708.7 and 673.7, so the estimate was not corrected. The test case (three-digit figures, names of four words) went from 766.6 to 676.2 px, and to 712 with a name of four long words on two lines. Choices: the caption of several presence figures keeps the subject, "risposte che nominano <subject>", since presence counts the answers naming the subject; a block of one figure on such a summary keeps its caption with the subject; the part the code draws is read with each of the writer's texts cut to its first word; a summary of one block keeps its larger layout.
- [x] T17 What the code draws on the sources slide and on the quick summary says what was measured. Found live on 2026-11-17 on the same study, after T16, with both decks passing `check`:
  - Competitors' pages: the sources slide printed "0 of 120" and "0 of 275" answers citing competitors' pages while it listed a competitor's site, cited by 23 answers, among the other sites: no foil in `study.json` carried `domains`, so the figure counted nothing and read as a measurement. When no foil carries domains the column is left out, as an absent value, and `deck` tells the operator which foils have no domains and that their sites are counted as third parties.
  - Actions' sites: the line under the sources table ("The actions concern …") keeps for each site the first action naming it, so a site named by actions 1 and 3 read as concerning action 1 alone. Each site lists every action naming it ("avenello.example (azioni 1 e 3)").
  - Quick summary: under a project named after a part of the subject, the caption "risposte favorevoli a <subject>" read as the whole subject's figure; T16 changed it on the full deck's summary only. On a quick summary of several projects, the description and facts captions leave out the subject, as on the full deck; presence keeps it.
  - Tests: a study whose foils have no domains draws no competitors' column and prints the operator line; one whose foils have domains draws it as today; a site named by two actions lists both numbers, in both languages; the quick summary of two projects has captions without the subject on description and facts and with it on presence, and a quick summary of one project is drawn as today.
  - Result (2026-11-17): `deck.build_model` records whether a foil carries `domains` (`foil_sites`) and the foils that carry none; without any, the sources table drops the column and the figures file drops the competitors' count and their domains cited most, so the writer is not handed a 0 the deck no longer draws. `deck` adds to its output: "Foils with no domains in study.json: <labels>. Their sites are counted among the third parties, and the sources slide draws no column of competitors' pages. Add their domains (foils[].domains) to count them apart.", the clause on the column only when no foil carries domains. A site named by several actions reads "avenello.example (azioni 1 e 3)" / "(actions 1 and 3)", three as "1, 2 e 3", with the new `action_refs`. The quick summary of more than one project reads `summary_caption_several`. Choices: `check` still accepts the competitors' count as a figure, since the period records it in its cells; `deck --quick` prints no line on the foils, since its sites slide has no competitors' column; the quick summary draws no facts figure, so there only the favourable answers' caption changes. Python tests: 1415 before, 1427 after.

**Decisions of 2026-11-16 (operator):**

1. The funnel is a suggestion the playbook offers; the operator may set the questions another way or by another framework (T1).
2. The skill starts one run per snapshot, and each run gets its own yes after the estimate, as Sentl's `trigger-run-tool` requires; a run the operator starts again by hand is read like the first.
3. A snapshot proposes 3 rounds by default, as a project, and `review` shows the cost of 1 round as well.

**Change of 2026-11-16 (operator), replacing the first version of decisions 2 and 3:** a snapshot takes `rounds` exactly as a project does, and nothing but the schedule differs. Sentl does not allow it yet: `create-snapshot-tool` has no rounds parameter and `update-project-settings-tool` refuses rounds other than 1 on a snapshot. It is filed with Sentl as a feature request, and the skill is built as if Sentl had it. Until Sentl ships rounds on snapshots, a snapshot of more than 1 round is refused at creation, and the route stops with Sentl's code and message. Meanwhile the operator runs a snapshot of 1 round several times by hand, three runs one after the other, to reach three answers per question and model. The skill does not drive those runs and has no `runs` field; it reads every completed run each snapshot holds.
Sentl shipped rounds on snapshots on 2026-11-17 (1 to 10, 5 when left out); M40 removes the stopgap.

**Choices the plan left open (executor, 2026-11-16), each the smallest change:**

1. `create-snapshot-tool` carries `rounds` only above one, so today's Sentl still takes a snapshot of 1 round; `update-project-settings-tool` sends `rounds` only when they differ from Sentl's (T3).
2. The one rule lives in DESIGN.md steps 2 to 9; SNAPSHOT.md refers to it, with no separate shared file (T1).
3. A snapshot with no themes is of the earlier shape and keeps its rules; one with themes is checked as a study (T3).
4. The organization's credits come in as `review --monthly-credits --credits-available`, read by the assistant from `get-organization-tool`, whose response has no schema in the skill (T5).
5. A study's monthly budget is its credits per 30 days, a weekly schedule counting 4.3 runs, as SETUP.md's recap does (T5).
6. A model's family is the maker prefix of its id, before `/`; a project of one family is a warning. The model that searches the web is a playbook rule only, since `list-ai-models` carries no such field (T4).
7. The origin `probe` is a theme raised by an assistant's answer to a question asked before the study (T2).
8. `resume` needs no run listing for a closed snapshot, since a deleted one has none to read; it goes to the deck only once every snapshot has a completed run, and before that to the next snapshot's cost (T6).
9. `compare` refuses a folder of several snapshots instead of being extended to several projects (T8).
10. `promote` on a snapshot designed as a study does not require the snapshots closed; SNAPSHOT.md asks to keep or delete each first. The bindings move to `snapshots` in `sentl.json`, each project's name drops `Snapshot` and the date, and `schedule` and `rounds` are one value or one per project key (T7).
11. `bind` of a project created for a key whose questions were asked before records its empty bind with no change, and compares its full bind with the last version that held questions; `check` looks for the kept snapshots' ids too (T7).
12. A snapshot of the earlier shape created as a snapshot in Sentl is still not followed: a study is designed for it (T7).
13. A snapshot's deck that passes `check` removes the entries of the snapshot's earlier dates from `history/reports.json`, so the folder records one deck and the first period of a followed study compares with that deck's period alone. `resume` and `promote` read the latest deck that passed. A deck of a followed study can still be the second edition of the snapshot's deck, since their runs do not overlap (T11).
14. A folder whose snapshots were all closed before a run of them was ingested ends at `resume`'s existing step `done`, with a line saying that no deck is written, instead of a new step name; `period` tells a snapshot never created (no version recorded) from one never run (T11).

**Done when:** a snapshot and a study of one subject come out of the same `brief` and `design` with the same themes, personas and models; they differ only in schedule, report cadence and the cost shown; every rule has a test; the full suite passes; and the live check produced one deck from several snapshots.

## M40: Snapshots take their rounds in Sentl ✅

**Status:** approved 2026-11-17 (operator: "if yes, update the skill", once Sentl was found to take rounds on snapshots); done 2026-11-17.

**Why:** Sentl takes rounds on a snapshot since 2026-11-17, deployed to production the same day: `create-snapshot-tool` takes `rounds` from 1 to 10 and creates a snapshot of 5 rounds when `rounds` is missing or null, and `update-project-settings-tool` takes `rounds` from 1 to 10 on a snapshot. M39 built the skill as if Sentl had it, with two stopgaps that are now wrong or obsolete: the creation sends `rounds` only above one, which today makes a snapshot of 1 round run five, at five times its estimate; and the playbooks tell the operator to run a snapshot of 1 round several times by hand to reach several answers per question and model.

**Tasks:**

- [x] T1 `payload` for `create-snapshot-tool` always carries the snapshot's `rounds`, 1 included. `update-project-settings-tool` on a snapshot sends `rounds` when they differ from Sentl's, as it does on a project.
  - Result: `create-snapshot-tool` carries `rounds` at every value; the settings call on a snapshot carries `rounds` whenever it is made (name, models or rounds differ, or a pause), as on a project. The earlier-shape snapshot keeps its rule of 1 round (`snapshot.py`), and now sends `rounds: 1` too.
- [x] T2 The skill does not copy Sentl's ceiling of 10 rounds on a snapshot (operator, 2026-11-17: the limit is Sentl's product choice and may change). `validate` and `review` keep today's rule for a snapshot's rounds as for a project's: an integer, 1 or more. A snapshot of more rounds than Sentl takes is refused by Sentl with `invalid_argument`, and the route stops with Sentl's code and message, as for any write refusal. The default stays 3 rounds (operator's decision of 2026-11-16); Sentl's default of 5 is never relied on, since the skill always sends the rounds.
  - Result: no check added; the docs name Sentl's 1 to 10 only where they describe Sentl's tools.
- [x] T3 SNAPSHOT.md, DESIGN.md, SETUP.md, ARCHITECTURE.md and the code comments drop the stopgap: no refusal "until Sentl ships rounds on snapshots", no snapshot of 1 round run several times by hand as the way to reach several answers. A snapshot run again by hand is still read: `period` pools every completed run. M39's "Change of 2026-11-16" gets a line saying Sentl shipped it on 2026-11-17.
  - Result: SNAPSHOT.md steps 6 and 8, ARCHITECTURE.md snapshot step 6 and the tool table, and `setup.py`'s comment rewritten; DESIGN.md, SETUP.md and README held no stopgap and are unchanged.
- [x] T4 Tests: the creation payload carries `rounds: 1` and `rounds: 3`; a settings payload on a snapshot carries changed rounds, and carries the rounds when it is made for another change; a snapshot of 11 rounds passes `validate`, since the skill sets no ceiling of its own.
  - Result: `test_snapshot_design.py` and `test_snapshot.py` (earlier shape, now `rounds: 1`); red before T1, green after.

**Done when:** a snapshot's rounds reach Sentl as the study sets them, with no limit of the skill's own, the playbooks describe Sentl as it is, and the full suite passes.

## R15: Release 0.13.0 ✅

**Tasks:**
- [x] Version 0.13.0, CHANGELOG, tag, CI green, release with zip and sha256, install on both hosts

**Done when:** the release page holds the zip and both installed copies report 0.13.0.

## R16: The repository moves to github.com/sentl-ai with one commit of history, release 0.13.1 ✅

**Why:** Sentl is the product, so its skill is published under the product's GitHub organization. The repository starts there from a single commit; the old address keeps working.

**Approach:** the operator creates the `sentl-ai` organization (github.com does not create organizations through its API). The old history is kept off the remote, in a git bundle on the operator's machine. The repository is transferred from `GuidanceStudio` to `sentl-ai`, so GitHub redirects the old address for the web, `git clone`, the plugin marketplace and release downloads. Then its history is replaced by one orphan commit holding 0.13.1, the 18 earlier tags and releases are deleted, and v0.13.1 is tagged so CI builds the release. The copyright holder is the legal entity, Guidance S.r.l.; Sentl is the product name, and a spin-off would assign the copyright later. Links to other GuidanceStudio repositories (md2, forge-flow) stay.

**Tasks:**
- [x] Addresses: `plugin.json`, `marketplace.json`, README, SKILL.md `homepage`, the install commands `test_structure.sh` checks; author and owner Guidance S.r.l. with sentl.ai as their URL; LICENSE (both copies) Guidance S.r.l.
- [x] Stale host claims: README's Codex section and SKILL.md's `compatibility` say what R3e recorded for Codex and opencode
- [x] Version 0.13.1 in SKILL.md and the plugin files; CHANGELOG; suite green; deny-list check (`test_no_real_names`); `test_structure.sh` checks the Codex section against the recorded run
- [x] The operator creates the `sentl-ai` organization
- [x] Transfer `GuidanceStudio/sentl-monitor` to `sentl-ai`; delete the 18 releases and tags and the 170 CI runs of the old commits; push one orphan commit to `main`; tag v0.13.1; CI green; the release zip equals the local build (sha256 `bae6e9b0…`)
- [x] Local remote set to the new address; both installed copies report 0.13.1; the old address answers `git ls-remote` with the new history, redirects on the web (301) and through the API, serves the new zip at `releases/latest/download`, and `claude plugin marketplace add GuidanceStudio/sentl-monitor` installs 0.13.1

**Done when:** github.com/sentl-ai/sentl-monitor's history starts from one commit holding 0.13.1, the v0.13.1 release holds its zip, and github.com/GuidanceStudio/sentl-monitor redirects to it.

## M41: `pdf` finds Chrome on native Windows

**Why:** reported by a tester on 2026-11-13: on Windows `pdf` finds no browser, because it looks only for `chromium`, `chromium-browser` and `google-chrome` on the PATH, and Chrome's installer puts `chrome.exe` in its own folder without adding it there. A wrapper on the PATH works around it. `doctor` reports no engine on the same machine.

**Tasks:**
- [ ] Test: unit — on Windows the engine lookup also tries `chrome.exe` and `msedge.exe` in the standard install folders (`%ProgramFiles%`, `%ProgramFiles(x86)%`, `%LOCALAPPDATA%`), and `doctor` names the one it found; fix in `pdf.py`; README; CHANGELOG; release. Needs the operator's go.

**Done when:** on a Windows machine with Chrome or Edge installed and none on the PATH, `pdf` writes the PDF and `doctor` names the browser.

## M42: A project replaced by another: the operator chooses whether the old one leaves the study or its series goes on ✅

**Why:** found on 2026-12-10 while writing a monthly deck. A study replaced its two projects with two new ones asking the same questions of newer assistants; the old ones were archived in Sentl and the new ones adopted next to them. The first period after the change pooled the last runs of the old projects (5 days) with the new ones, so the deck drew every topic twice with no label, the cover counted 50 questions where 25 were asked, and the list of questions repeated. The skill has no way to say that a project was replaced: `period` pools every project in `study.json`. That time the operator chose to leave the old projects out and removed them from `study.json` and `sentl.json` by hand. The operator could as well have kept them: the questions are the same and mostly the assistants changed. The choice is the operator's, every time; the skill never takes it.

**Approach:** a replacement is recorded once, with the operator's choice. `exclude`: the replaced project leaves every period dated after the replacement; its runs and versions stay in `history/`. `continue`: the successor carries on the replaced project's series; questions with the same text are one question, their answers pooled, one row per question and per topic, and the deck's method slide says which assistants changed and from which date. Questions only one of the two asks stay rows of their own.

**Tasks:**
- [x] Test: unit — `monitor.py replace --study S --project OLD --by NEW --series exclude|continue` records the replacement and the choice in `study.json` (date, choice; the replaced project is kept, marked, never deleted); `--series` has no default and the command refuses without it; a second call changes the choice and says so.
- [x] Test: unit — with `exclude`, `period`, `deck`, `pack` and `pending` leave the replaced project out of every period dated after the replacement; the deck's cover, summary, slides and list of questions count only the successor's questions.
- [x] Test: unit — with `continue`, a period holding runs of both draws one row per question matched by text (whitespace and case aside) and one per topic matched by name, pooling their answers; the list of questions shows each once; the method slide names the assistants before and after and the date; questions in one project only stay separate.
- [x] Test: unit — `adopt` of a project whose questions match an existing project's (same texts, most of them) prints that it looks like a replacement and that the operator must choose `exclude` or `continue`; ADOPT.md has the assistant ask the operator with both options explained, and run `replace` on the answer. `period` on a study with two projects of matching questions and no recorded choice exits 2 naming the choice; unattended, it stops there.
- [x] With `same_audience` true, two projects in one period sharing topic names and no replacement recorded draw rows labelled with what tells them apart, never two unlabelled rows.
- [x] ADOPT.md, REPORT.md, README, ARCHITECTURE.md, CHANGELOG; version 0.14.0; full test suite green.
- [x] Review findings on 01ac7bd, each with a test that fails before the fix:
  - [x] `--date` is stored as given, while every later check compares strings: `20261019` or `2026-W43-1` pass `fromisoformat` on Python 3.11+ and `exclude` then leaves nothing out. Accept only `YYYY-MM-DD` and store it normalised.
  - [x] Handover detection uses every ingested run: one early run of the successor (started by hand at creation) hides a real replacement, and a project for another audience whose first run follows the other's latest makes `period` exit 2 with no correct answer. Detect on whether the earlier project has stopped while the later goes on, never stop a study whose two projects already ran side by side in an earlier built period, and give the operator a recorded answer for "not a replacement, both are separate series" so `period` stops asking.
  - [x] A period compared with an earlier one built under another choice (`continue` then `exclude`, or the reverse) compares across the series break: the earlier period is not compared for that project, and `period` says so.
  - [x] With `continue`, facts recorded on the old project's matched question are dropped: keep them beside the successor's, the successor's winning on the same fact.
  - [x] The method slide's sentence on the assistants appears when the lists are equal, and is missing when the period compared with holds the old project's runs and this one does not: write it when the assistants differ and the period or the one it is compared with holds the old project's runs.
  - [x] Two old projects `continue`d into one successor draw a question and a topic twice: `replace` refuses a second `continue` into the same successor.
  - [x] A matched question judged under another rubric is pooled, while within one project `latest_criteria` drops runs judged under older criteria: apply the same rule to the old project's answers on that question, and tell the operator.
  - [x] A text asked in two dimensions of the old project is folded twice into one key (answers counted twice); a matched question missing from the successor's version layout loses the old answers with no message. Match by topic and text where the text alone is ambiguous, against the layout the period reads, and report what stays unmatched.
  - [x] `replace` defaults to the UTC day, `period` to the local day: use the local day.
  - [x] Italian dates after "dal"/"del": "Dall'8", "Dall'11", "dell'8", "dell'11".
  - [x] A project in `study.json` but not in `sentl.json` raises KeyError in `replace`: exit 2 with the reason.
- [x] Second review, on 66e1056..6563212: the handover detection guesses from run dates and Sentl's paused state, and each rule added to it brings a new wrong guess (a paused successor read as going on, weekly projects never side by side, a project that started first read as the successor, a hand-started run hiding a handover). Drop the guessing: two projects asking mostly the same questions with no recorded answer make `period` stop until the operator records `exclude`, `continue` or `apart`, whatever their runs; `adopt` asks the same at once. A study adopted before 0.14.0 with such a pair stops once.
- [x] The comparison skip also drops the successor when the answer changes between none or `apart` and `exclude`, which leave its block as it was: skip it only when `continue` is on either side.
- [x] Release 0.14.0 (tag after the diff is reviewed).

**Choices made in the work:** `exclude` applies to periods dated on or after the replacement date (`--date`, written YYYY-MM-DD, default the local day as `period` takes it), so a period dated that day already leaves the old project out. `continue` applies to every period built while it is recorded, the first report's rebuilt periods and halves included, so the series is compared across the change; the old project's runs stay listed under its own key in the period file (`runs`, `reports.json`, `pack` read them there) and the successor's block holds their answers. A question only the old project asks joins the successor's topic of the same name, or keeps a topic of its own. Each period matches the questions against the layouts it reads, the two projects' latest versions among its runs, by text and, where a text is asked more than once on either side, by topic name and text, one question to one; what stays unmatched keeps a row of its own and `period` names it. A matched question the old project's runs answered under other criteria than the successor's, as the versions record them, has those answers left out of the period (`continued.crossed`), as `latest_criteria` does within a project, and `period` tells the operator. A matched question holds the facts of both projects, the old project's first, the successor's record winning on the same `fact` text; two different facts on a matched question make `check` ask for one, as on any question. `continued` is recorded wherever the successor is measured, so those facts reach the periods without the old project's runs. Two projects where more than half of one's questions are worded as the other's are a pair the operator answers for: `adopt` asks at once, and `period` stops until an answer is recorded for the two, in either direction, whatever their runs, dates or state in Sentl, and when neither has a run in the period. No handover is read from run dates or from Sentl's paused or archived state, since every rule tried for it misread some study. A project already replaced is not asked about again. The question names the project `study.json` lists first as the older, and says to swap the keys when the operator says the other is. A study adopted before 0.14.0 with such a pair stops once. A third answer, `apart`, records on the earlier project that the later replaces nothing, and is kept in `study.json` only, since it does not shape a period. An earlier period built under another answer for a project is not compared for it, nor for its successor where `continue` is the answer then or now, by `period` or by the deck's comparison with the deck before, and `period` says so; between none or `apart` and `exclude` the successor's block is the same and is compared. The method slide names a change of assistants where the two lists differ and this period, or the one compared with, holds the old project's runs; the sentence ends differently when only the compared one holds them. A continue chain (A to B to C, both `continue`) and a second `continue` into the same successor are refused, as is a project not yet in `sentl.json`. Italian elides the article or preposition before a date on the 8th or the 11th (`i18n.fill`). `deck` refuses a period built before the choice was recorded or changed. Not done: `setup` does not read `replaced`.

**Done when:** a study whose project was replaced writes a deck with each question once, with no hand edit, under either choice, and the choice is always the operator's.

## M43: Defects of the same deck

**Why:** found on 2026-12-10 on the same deck as M42, by two readers' tests and two audits. The code draws each of these; the writer cannot fix them in the text.
- [x] Test: unit — a researcher model Sentl retired (absent from `list-ai-models`) shows its public name from the run results or from the earlier period's `names`, never its id ("gpt-5-mini (openai)" was printed on the method slide). Done by M52: the period keeps the name an earlier period recorded from Sentl's list (`period._names`).
- [x] Test: unit — `check` accepts on the facts slide the count DECK.md asks for, the answers stating today's figure beside an old one ("122 of 273"), which it refused. Operator's choice 2026-12-11: `check` accepts the count when the period's fact counts hold it, and refuses any other.
- [x] Test: unit — the method slide gives the number of assistants each project asks, not "2 or 4" beside a list of five; the appendix table says which assistant gets which question, or the sentence "the table says which" goes. Done by M52: projects asking different numbers of assistants get no count, and the sentence says the appendix table names each project's.
- [ ] Test: unit — the appendix's answer counts multiply out for the reader (questions × assistants × times asked), or the table says why not (answers missing, questions not asked to every assistant). Moved: the expected count is kept per run, not per project, and the table needs a design for questions not put to every assistant.
- [ ] Test: unit — a fact that is an absence ("no successor is announced") does not draw the columns "State it / Only an old figure / Do not state it" as if a figure existed. Moved: an absence needs a fact kind of its own in the study schema, its writer in REPORT.md and its column heads.
- [ ] Test: unit — the pages "the answers with only the old figure cite" leave out a page announcing the change (cited by wrong answers and right ones alike), and a whole-site count is never printed among page counts (`softwr.com (11)`). Done by M52: a whole-site count is no longer printed among the pages. Moved: telling which page announces the change needs the page's content, which the period does not read.
- [ ] Test: unit — `check` reads "about-us" in a URL as no use of the word "us", "listing" in a check of a page as no listing request, and a site count without a base does not make the actions slide add "cited by 0 of N". Done by M52: "about-us" and a check of a listing. Moved: "cited by 0 of N" did not reproduce on the fixtures and needs the deck.json it came from.
- [x] Test: unit — the sources slide prints a count beside ofx.com-like vendors' own lists when the writer states it with its base ("174 of 233"), which `check` refused. Done by M52: check holds a count of any site or page the sources slide prints against its base.
- [ ] Test: unit — the method slide's sentence on a replacement lists, from the replacement date on, only the assistants the successor's runs asked after it: a model that answered one run on the replacement day and none after is not said to be asked "from" that date, and the assistants line counts it on the questions it answered (found on the rebuilt deck: "2 or 5", one model listed though it answered one run). Moved: whether the replacement day counts as after it is the operator's choice, and counting a model on the questions it answered needs the assistants per question.
- [x] Test: unit — a fact row's "only an old figure" leaves out the answers that report the old figure as former (an answer saying the old CFO has left states part of today's fact), and the pages line under it counts answers citing a page, never citations (`theorg.com (71)` was 71 citations by 46 answers). Done by M50 (an answer reporting the old figure as former states today's fact) and M52 (a page counts once per answer).
- [x] Test: unit — `check` reads "1 of its 21 answers" as a count and holds it to the figures, as it does "1 of 21"; and an action whose `why` counts a page draws no line under it with the whole site's count (50 drawn under 32). Done by M52: check reads "1 of its 21" as a count, and a reason counting a page draws no line with the whole site's count.

**Done when:** every test above passes and the release notes name them.

## M44: A deck compared with a period that has no deck of its own draws what changed

**Why:** found on 2026-12-10, rebuilding a study's deck under `continue` (M42) so that it compares with the report before. That report was written before the deck format existed, so the period before it has no deck. The deck drew no slide of what changed, `check` refused every count of the earlier period ("8 of 25" to the earlier date), and the change could only be told as two percentages inside slide reads, which no chart shows. The operator had asked for exactly that comparison. In the same rebuild, the old project's fact on a matched question (true at its date) merged with the successor's later fact on it; `check` refused two facts on one question, and the old fact was removed from `study.json` by hand.

**Tasks:**
- [x] Test: unit — a deck whose compared period has no deck (a long report, or a period rebuilt from history) draws the slide of what changed from the compared period's figures, as it does after an earlier deck. Done by M48.
- [x] Test: unit — `check` accepts a count of the compared period beside its date ("8 of 25 to 17 October") when the figures file holds it, and refuses it otherwise. Done by M48.
- [x] Test: unit — under `continue`, the successor's fact on a matched question applies from the replacement date and the old project's fact before it: each period states the figure true at its dates, and `check` no longer refuses two facts on that question. No hand edit of `study.json`. Done by M50.
- [x] Test: unit — a slide's read may give one assistant's count in each period ("Sonar: 49 of 49, against 17 of 25 to 17 October") when the figures file holds both: a comparison on the one assistant asked in both periods is the honest one after a change of assistants, and `check` refused it, leaving only percentages. Done by M48.
- [ ] REPORT.md, DECK.md, CHANGELOG; full suite green; release.

**Done when:** a study rebuilt under `continue` after a long report gets a deck with a slide of what changed, its earlier counts accepted, and no fact removed by hand.

**Notes:** tasks 1, 2 and 4 are done by M48, task 3 by M50 (decided 2026-12-10).

## M45: Each run keeps what it measured, and a period says which runs it lacks ✅

**Why:** found on 2026-12-10 reading six monitored studies week by week. `ingest` drops `judge_report`, which Sentl returns on every judged answer since 2026-10-31 (`ingest.py:277-285`). Failed and stalled runs are refused and never stored (`ingest.py:235-237`), so a week without data cannot be told from a drop: 31 of 233 runs had stalled. `plan.models` and `plan.rounds` hold the configured values, not what answered.

**Approach:** question and rubric identity stay per version, as today (`criteria_hash`, `detect._compare`).
- Each stored answer keeps `judge_report` when Sentl sends it.
- Each run snapshot gains `observed{models, rounds}`, computed from its answers.
- `ingest` records a failed or stalled run in `history/ended.json` instead of refusing it.
- `detect` records a change of `schedule_frequency` or `is_active` without starting a new baseline.
- `period` writes `health` per project and prints it to the operator.

**Tasks:**
- [x] Test: unit — an answer with `judge_report` stores it; one without has no such key; `schema.RUN` accepts both.
- [x] Test: unit — `observed.models` lists the models that answered; `observed.rounds` is the highest `round`, null when no answer carries one.
- [x] Test: unit — `ingest` of a stalled or failed run records it once in `history/ended.json`, exits 0, and writes no run file.
- [x] Test: unit — `detect` records a `schedule_frequency` or `is_active` change, and `compare._History.blocked` ignores it.
- [x] Test: unit — `period` writes `health` per project: runs completed, runs ended without results, ISO weeks with no completed run.
- [x] `pack` carries `history/ended.json`; `fixtures.run()` takes `round` and `judge_report`.
- [x] ARCHITECTURE.md: run@1, gap G5, and three asks for Sentl (the judge model, project creation times, the cause of queue stalls).
- [x] REPORT.md, CHANGELOG; full suite green.

**Deviations:**
- `history/ended.json` is `{"schema": "sentl-monitor/ended@1", "runs": [...]}`, the shape of `unavailable.json`.
- `runs` prints a `Record:` line with the window's ended runs not recorded yet, so the agent fetches and ingests them.
- A week counts in `weeks_without_run` only once it has ended by the report's date, starts after the project's first run or version, and ends before its replacement date.
- `setup payload` ignores a schedule or activation change when it checks for edits made in Sentl: it sends the study's own values.

**Done when:** a period built over a week whose run stalled names that run and that week, and every stored answer keeps its `judge_report`.

## M46: Golden studies drive a whole series through the routes, each with one known change ✅

**Why:** no test drives weeks of runs through `adopt`, `ingest` and `period` with a change whose right reading is known. The report errors found on 2026-12-10 passed every unit test:
- a baseline of one run;
- a change of models read as a change in the answers;
- a weakest question named from two answers.

**Approach:**
- `tests/python/goldens.py` builds a fictional study's twelve weekly runs from `fixtures.run()`. Each case injects one change from week 7:
  - a model replaced;
  - one question's rubric edited;
  - a stalled run, in week 5;
  - a first period of one run;
  - a fact's outdated term rising;
  - a namesake's share rising;
  - a source cited in one week only.
- `tests/goldens/<case>.json` holds what `period` must write at two dates. A case asserts only what is right today, and M47–M49 add their expectations to the same files.
- `tests/heldout/run.py --studies <dir> --out <dir>` copies real study folders kept outside the repository, builds their periods at given dates and writes a summary into `--out`.

**Tasks:**
- [x] Test: unit — each of the seven cases builds, and `period`'s output matches its expected file.
- [x] Test: unit — `heldout/run.py` on a fictional study leaves the source folder byte-identical and writes the summary.
- [x] Run the held-out set privately at each earlier report's date; add an anonymised task to M47–M52 for each error the current version still makes (2026-12-11: six study folders; the one-run first periods and the halves' calls fall to M47 and M49, two new tasks in M48 and M52).
- [x] ARCHITECTURE.md (tests), CHANGELOG; full suite green.

**Deviations:**
- The study is adopted after week 6 with weeks 1–6 as history and reports monthly: the first period holds weeks 3–6, rebuilt against weeks 1–2. `one-run-first-period` has seven runs, from week 6.
- No case opens an episode: four runs precede week 7, under the five an episode needs, so `fact-turning-wrong` lists none. M47's buckets decide whether a turn at a bucket's start can open one.
- `one-run-first-period` leaves out what the code calls from variation against one run (salute-2's mean, one verdict), for M49.
- The held-out run empties the copy's `history/reports.json` and records each period as `check` does; versions are not truncated, and `period` runs without `--models`.

**Done when:** the seven cases pass and the held-out run has listed which earlier report errors the current version still makes.

## M47: A period is a calendar bucket, and one record holds what it is compared with ✅

**Why:** a later report's period runs from the last report's last run to the report date (`period.py:735-738`), so consecutive decks cover spans of different length. The monthly bound is a calendar month only on a month's last day (`period.py:31-35`). The deck computes its own comparison with a 20-point step (`deck._change`, `deck.py:599-602`), apart from `compare.called()`, so the two can disagree.

**Approach:**
- Buckets are fixed, non-overlapping calendar periods in UTC, set per study in `study.json` (`bucket`: `week`, `month` or `quarter`; default `month`). Weeks are ISO weeks.
- A run belongs to the bucket of its `started_at`. `period --date D` builds the latest bucket complete by D. A report never covers a bucket still open.
- `period` writes `record` per project:
  - the bucket and the bucket before it, of equal size;
  - a cell table per bucket: per cell (exact model id × question × criteria hash) and per run, the answers, the mean score, and the present, favourable and current-fact counts, with the rounds pooled within the run;
  - the cells common to both buckets, and each bucket's figure on them with fixed weights, at project, dimension and question level;
  - with no common cell, a statement that there is none and no delta.
- The bucket before comes from the earlier period file's cell table, or from `history/runs` when there is none. A slim pack keeps the period file of the bucket before.
- `_halves` is removed. The existing `comparison` stays until M49 replaces it; `record` carries no label before M49.

**Tasks:**
- [x] Test: unit — `period --date 2026-03-10` builds February, compared with January; `--date 2026-03-31` builds March.
- [x] Test: unit — `record` keeps only exact model ids × questions × criteria in both buckets; with none common it says so and gives no delta.
- [x] Test: unit — a slim pack of a later report holds the bucket before, and `record` is rebuilt from it with no run file of that bucket.
- [x] Test: unit — golden cases "model replaced" and "rubric edited" expect the record's common cells; `_halves` is gone.
- [x] REPORT.md (a weekly schedule with monthly buckets builds nothing until a month completes), ARCHITECTURE.md (comparison model, period file, pack), CHANGELOG; full suite green.
- [x] Test: unit — a bucket that holds a run not final yet is not built: `pending` stops with the count of those runs, and `runs` says the period waits for them. Once the bucket is reported, nothing reads its runs again, so a run still open at the start of the next bucket would otherwise be lost.

**Done when:** two consecutive monthly periods of a golden study cover two whole calendar months, and each holds one `record` per project.

**Deviations:**
- A later period also starts after the previous report's last run, so runs a period of 0.14.0 or a followed snapshot read inside the bucket are not counted twice. A bucket a report covers exits 2 and `pending` returns `nothing_new`.
- `unpack` still accepts `.first.json` and `.second.json`, and `design` counts runs per period by `schedule` and `bucket`.
- Building a later period again from a slim pack is still refused: `comparison` needs the previous period's runs. The record's read of the bucket before from its period file is tested end to end through the next report from a slim pack, and at function level with that bucket's run files deleted.
- The golden series moved to 22 October so its periods are November and December; criteria hashes are written as `criteria-<n>`. `source-one-week` stays at week 9: one run is under the three an episode needs, and no score or fact changes, so a later week opens nothing either.

## M48: The deck draws each comparison as a chart from the record ✅

**Why:** the deck has no chart over time, only bars and meters (`deck.py:2290-2385`). Its slide of what changed reads two period files through `_second` (`deck.py:625-642`) and is not drawn when the compared period has no deck (M44).

**Approach:**
- An inline SVG line chart per project draws one line per vendor (the prefix of the model id, `openai/gpt-5-nano`) over the buckets in history:
  - a marker where a vendor's model id changes;
  - a gap for a bucket with no completed run;
  - the compared bucket marked.
- The line is descriptive. Deltas come only from `record`.
- The slide of what changed reads only `record`. `_second`, `_counted` and `deck._change` are removed.
- `check` accepts a count of the compared bucket, an assistant's included, when `record` holds it.

**Tasks:**
- [x] Test: unit — the chart has one line per vendor, a marker at a model change, and a gap for an empty bucket.
- [x] Test: unit — a deck whose compared bucket has no deck draws the slide of what changed (M44 task 1).
- [x] Test: unit — `check` accepts "Sonar: 49 of 49, against 17 of 25 in October" when `record` holds both, and refuses it otherwise (M44 tasks 2, 4).
- [x] Test: unit — the method slide states the models and rounds the bucket's runs answered with (`observed`), never the version's `plan` (held-out: a design described from a first run of 3 rounds).
- [x] `runs.py` names a bucket with `period.bucket_name`; its own `_bucket_label` is removed.
- [x] The Italian caption of the chart names no colour: the band is not grey.
- [x] DECK.md, CHANGELOG; full suite green; release 0.15.0 (2026-12-11).

**Done when:** a study rebuilt under `continue` with no earlier deck gets a deck with a chart and a slide of what changed, with no hand edit.

**Deviations:**
- No slide and no chart for a project whose bucket before holds no answer; a study's first bucket keeps the deck it had.
- `series` is written in the report's own period file only and carried forward from the latest earlier one.
- The method slide falls back on the plan, then on `settings`, for a run ingested before `observed` existed.
- A period built under another answer to a replacement is compared on the cells the record rebuilds from its runs, where `_second` drew no row.
- `deck` moves a title and a read filled under `earlier` to the first project's `changed` entry, so a deck in progress keeps its text.

## M49: Changes are labelled from run-level intervals against a margin ✅

**Why:** `compare.called()` (`compare.py:24-31`) ignores sample size: over six weeks with no change in one study, it called 10 of 55 per-question comparisons. The rounds of one run repeat each other (intraclass correlation up to 0.78 in the studies read), so answers are not independent.

**Approach:**
- The unit is the run. Within run × cell the rounds are averaged, and each run gives one value on the record's common cells.
- The difference between buckets gets a Welch interval on the run values, with t quantiles from a table in code.
- A bucket of three runs or fewer is `provisional` and gets no label.
- A headline figure is labelled against a margin per metric (`study.json` `margins`; defaults 0.3 for a mean and 10 points for a share):
  - `changed` when the interval lies beyond the margin;
  - `stable` when it lies within;
  - `cannot tell` otherwise.

  Effect and interval are always written.
- Benjamini–Hochberg runs over the headline family of one report.
- `screen` ranks question × assistant cells by effect and never labels them.
- `called()`, `K` and `STEPS` are removed.

**Tasks:**
- [x] Test: unit — intervals and labels on fixed run values match hand-computed ones, for all three labels.
- [x] Test: unit — golden "first period of one run" is `provisional`; the six weeks with no change label nothing `changed`.
- [x] Test: unit — `screen` lists cells by effect without a label; BH adjusts only the headline family.
- [x] ARCHITECTURE.md (comparison model), DECK.md, CHANGELOG; full suite green.

- [x] Test: unit — each row of the slide of what changed shows the headline's own `before`, `now` and `effect`, the run-value figures its label is computed from, so a figure and its label never disagree; the pooled record figures stay in `record` for the chart's reader.
- [x] Test: unit — the basis sentence reads "only the answers asked and judged the same way in both months: 3 of 3 questions, from 2 of 2 assistants", in both languages.
- [x] Test: unit — the footer of a monthly deck names the bucket ("December 2026"), not the span from the first run to the bucket's end.
- [x] Test: unit — the difference on a row is that of the two figures the row shows (42% and 43% read "+1 punto", never "+2 punti").

**Done when:** every golden case gets the label its injected change implies, and no change is called in the weeks without one.

**Deviations:**
- `comparison` goes with its verdict changes, which the screen replaces; `previous`, `design_changes`, `cited` and `presence_sources` move to the period's top level (`since.py`), set against the period before alone, and `presence_sources` follows the project's presence label. `K` survives as `period.REBUILT`: the buckets a first period rebuilds and the period files a slim pack keeps.
- `compare` labels snapshots from per-run values, so a one-run side is provisional; the trend-word check works per project slide, with Italian trend words added. A replacement answered otherwise now leaves out design changes and cited domains only, and the operator line says so.
- Left open: the first report of a followed snapshot whose runs lie in the report's own bucket has no common cell, because the bucket before holds none of them; `comparison` used to compare it with the snapshot's period.
- The slide's table shows each headline's `before`, `now` and `effect`, which its label is computed from; a row with no headline keeps the pooled `figures`. The footer and the cover name the bucket.

## M50: Facts have dates, and an answer reporting an old figure as former counts as current ✅

**Why:** wrong facts were the most actionable findings of 2026-12-10, and the judge scored several of them 4 or 5. `fact_terms` (`insights.py:19-29`) pools a question's facts with no dates. An answer saying the old holder has left counts as stating only the old figure (M43), and under `continue` two facts on one question are refused (M44).

**Approach:**
- A fact gains `valid_from`, `valid_to` and `verified_at`, and its own term list for a former state ("has left").
- Each period states the fact true at its dates. Under `continue`, the successor's fact applies from the replacement date.
- `monitor.py fact --verified|--conflict` records the agent's check of a fact's source page.
- A `refresh` step in REPORT.md has the agent re-check each fact. It flags a conflict to the operator and never overwrites a fact, because the subject's own page can be the outdated one.

**Tasks:**
- [x] Test: unit — an answer reporting the old figure as former counts as current; the facts slide and pages line follow (M43).
- [x] Test: unit — a period before `valid_from` states the earlier fact; under `continue` both facts coexist without `check` refusing (M44 task 3).
- [x] Test: unit — `fact --conflict` records the conflict and the date and leaves `current` and `outdated` unchanged.
- [x] Golden "fact turning wrong" expects the dated shares; REPORT.md, CHANGELOG; full suite green.

**Done when:** a fact that changed during the history is read against the figure true at each bucket's dates, and no fact is edited by hand.

**Deviations:**
- Former phrases follow the market's language, the answers' language, not `report_language`, the deck's.
- The refresh is REPORT.md step 5, before `period`: the route still ends its steps at `period`. Steps 5 to 7 became 6 to 8.
- The judge's instructions give a dated fact's days, so Sentl's judge reads each fact with the days it holds.

## M51: Answers about both the subject and a namesake are counted apart, and the judge's disagreements reach the operator ✅

**Why:** `Reader.namesake` (`period.py:212-237`) gives each answer to the subject or to a namesake, so an answer that mixes both is counted as one of them. In the studies read:
- a namesake's terms were presented as the subject's;
- in 12 of 35 low-scored answers in one study, the judge called the subject absent while the text named it.

The judge's reasons (`judge_report`, M45) are stored and unread.

**Approach:**
- An answer with marks of both the subject and a namesake is `mixed`, counted apart, and its sources are listed.
- `period` writes `judge_disagreements` for the operator, quoting `judge_report`:
  - a score of 1–2 on an answer where aliases find the subject and the facts are current;
  - a score of 4–5 on an answer that states only an outdated figure or is `mixed`.
- Nothing from either reaches the deck.

**Tasks:**
- [x] Test: unit — an answer with both subject and namesake marks is `mixed`, and the namesake and subject cells exclude it.
- [x] Test: unit — both kinds of disagreement are listed with the judge's report; an agreeing answer is not.
- [x] Golden "namesake rising" expects `mixed`; REPORT.md, ARCHITECTURE.md, CHANGELOG; full suite green.

- [x] Test: unit — a mixed answer counts in every figure as the weighing assigns it, the same in the record's cells and in the period's own cells, so one deck never shows two presence figures for one bucket; `mixed` still lists it with its count for the operator, and `high_but_wrong` still lists a mixed answer scored 4–5. This reverses the exclusion from the record alone (first Deviation below).
- [x] Test: unit — the bucket before is rebuilt from `history/runs` whenever its runs are there, and read from the earlier period file's cells only when they are not; in that case `period` prints that the bucket before was counted by the version that wrote its period file. A record never sets counts made under two sets of rules side by side unannounced (second Deviation below).

**Done when:** a golden study's mixed answers and judge disagreements are listed to the operator, and a mixed answer counts in every figure as the weighing assigns it.

**Deviations:**
- The first two deviations (a mixed answer left out of the record's cells alone; a bucket before read from a period file counted under older rules) were fixed by the last two tasks above.
- "namesake-rising" gains the distinctive alias "Avenello Bevande": its only alias is held by the namesake's label, so no answer could be mixed without one. "fact-turning-wrong" lists its disagreements too.
- `mixed` and `judge_disagreements` entries also carry `response_id`: run, model and question do not single out an answer of a run with rounds.
- `low_but_present` also leaves out an answer the weighing gives to a namesake: its alias finds a name the subject shares, and a low score on it is right.

## M52: The deck is assembled from a fixed catalogue of slides, chosen by the data ✅

**Why:** DECK.md runs to about 540 lines of rules for a fixed form. After M47–M51, the figures, labels and charts come from the code, and the rules that police them by hand can go. The reviews of 2026-12-10 warned against an agent that chooses windows, tests and explanations differently each period.

**Approach:**
- The code chooses slides from a catalogue by the state of `record`:
  - a chart per project;
  - labelled headline figures;
  - fact rows;
  - the cells `screen` ranks first.
- Each finding the writer fills in `deck.json` has three fields: `observed`, `trend`, and `explanation`.
  - `trend` is copied from a label in `record`.
  - `explanation` says which sources entered or left, never what caused an answer.
- `check` refuses a trend word that `record` does not label.
- The reasoning checks join the existing audit brief. The open M43 items are triaged again, and DECK.md loses every rule the code now enforces.

**Decisions of 2026-12-11 (operator):**
- Catalogue, in this order: the opening; one slide of what changed per project with a common basis (no common cell: no slide, and one sentence on the opening says the two buckets are not compared); the block slides; the facts slide when the study has facts; sources; actions; method; appendix. The code decides which slides are drawn; the writer cannot add, drop or reorder them.
- A finding (`changed.<key>` and each block slide's read) has `observed`, `trend` and `explanation`. `trend` equals the `record` label of the figure the finding names (`changed`, `stable`, `cannot tell`, `provisional`) or is empty. `explanation` says only which cited sources entered or left between the buckets, and `check` refuses causal words in it, from a list per language. The deck prints them as today's read. A `deck.json` of the old shape still renders.
- A trend word in a finding's `observed` or `explanation` passes only where the named figure is labelled `changed`.
- On a `provisional` bucket (3 runs or fewer), `check` refuses ranking words for the project's questions, assistants and competitors, and the deck draws no ordering by figure that reads as a ranking.
- M43 item on the "122 of 273" count stays open: it needs the operator's go.

**Tasks:**
- [x] Test: unit — the slides drawn follow `record`: a project with no common cells gets no slide of what changed.
- [x] Test: unit — `check` refuses "rose" on a figure `record` labels `cannot tell`, and a causal verb in `explanation`.
- [x] Test: unit — a finding's `trend` must be the label of the figure it names; a `deck.json` with `read` instead of the three fields renders and passes `check`.
- [x] Test: unit — no question, assistant or competitor is ranked weakest, strongest or by position from a `provisional` bucket (held-out: four first reports rested on one run per project).
- [x] Triage the open M43 items: each done here, moved, or closed with its reason.
- [x] DECK.md pruned (583 lines to 361, QUICK.md 135 to 123); CHANGELOG; full suite green.
- [x] Test: unit — an earlier deck that proposed no action draws no slide of earlier actions (an empty one was drawn on the golden deck).
- [x] Release 0.16.0 (2026-12-11).

**Done when:** a golden study's deck draws every slide from `record`, and DECK.md holds no rule the code enforces.

**Deviations:**
- The actions proposed the last time (`earlier`) keep their slide just before the suggested actions, where the code drew them.
- The writer still splits a block over one or more slides by dimensions or questions, within the bounds `check` sets.
- `trend` is not printed: the table beside the finding prints the label.
- The quick deck follows the ranking rule of a provisional bucket too.

## M53: Four labels a reader of a snapshot deck could not read ✅

**Why:** a reader test of a snapshot deck (2026-12-11) stopped on four things the code draws, not the writer:
- The facts slide draws a column of answers stating only an old figure. When no fact of the block has an outdated term, the column is 0 on every row. Its head, legend and summary caption also call a fact dated years back "today's figure".
- A topic where no monitored competitor is named prints "0" in the competitors column of the reach table. The sources table prints "0" the same way when no other site is cited.
- The sources table's column of answers citing other sites read 117 of 117. Almost every answer with sources cites some third-party page, so the column told the reader nothing.
- The method table's column "Times asked" read "1, no schedule, 3 rounds each" on a snapshot. It does not say how many times each question was put to each assistant.

**Approach:**
- Facts: a block whose questions hold no outdated term draws no column, legend part or bar part for an old figure. Its head, legend, summary caption and excerpt captions then say "the figure", not "today's figure". A block with an outdated term on any question draws the slide as today.
- An empty list of competitors or sites says what is missing: "no competitor named", "no other site cited". M25 replaced a bare "none" with 0 because "none" read oddly under a count of answers; a bare 0 beside no name read oddly too.
- Sources: the third column counts the answers that cite only other sites: no page of the subject and none of a competitor. `figures.md` gives that count beside the existing one, and `check` accepts it as a figure the slide draws.
- Method: the column gives how many times each question was put to each assistant over the period's runs, then the number of runs when there are several and it differs, then the schedule. A snapshot prints no schedule, and its single run is already on the cover. Example: "3 times to each assistant".

**Tasks:**
- [x] Test: unit — a facts block with no outdated term draws four columns and no "today's"/"di oggi" wording; a block with one draws five, as today.
- [x] Test: unit — a reach row with no competitor named and a sources row with no other site say "no competitor named" and "no other site cited", never "0".
- [x] Test: unit — the sources table draws the answers citing only other sites; `check` accepts that count in a title.
- [x] Test: unit — the method cell of a snapshot of 1 run of 3 rounds reads "3 times to each assistant", with no schedule. A monitored study of 4 weekly runs of 1 round reads "4 times to each assistant, scheduled every week".
- [x] Implement; CHANGELOG; full suite green.

**Done when:** the snapshot deck of a study whose facts hold no outdated term renders with none of the four labels above.

**Deviations:**
- A snapshot's method cell gives no count of runs: its single run is on the cover, and "in 1 reading" put one study's appendix over its word budget.
- The test of M25 that required "0" for an empty list now requires the phrase that says what is missing.

## M54: The title of a slide of what changed says what the comparison shows ✅

**Why:** a client reader of a monthly deck could not tell from the titles of the slides of what changed whether anything had changed:
- "On Acme, favourable answers are 48% in October and 52% in November" printed two figures the figures file labelled provisional, since the October bucket held one run. The title said nothing of it.
- The explanations listed domains that entered or left the sources, such as a careers subdomain, which tell the reader nothing.
- DECK.md's "Never say why a figure moved" read to writers as "print the two figures and nothing else".

**Approach:**
- Under each project compared, the figures file gives the runs of each bucket on the answers both share: `- runs compared: October 2026: 1 run; November 2026: 3 runs`.
- A title of a slide of what changed that gives figures says, for each figure it names, what the comparison shows, in a word of that figure's label: changed (a direction allowed), stable, cannot tell, or provisional.
  - `check` reads those words from a vocabulary per label and per language, built as the trend words are.
  - It refuses a title with figures and no such word, and a word of a state the label is not.
  - A word of cannot tell fits a provisional figure too: one run cannot confirm a gap. A word of another state inside a clause of cannot tell ("cannot tell whether it rose") says nothing of its own.
- A count of runs in the text of a slide of what changed must be one of the two buckets' counts. "La prima rilevazione" names a run and ranks nothing.
- DECK.md: for provisional and cannot tell, the title or `observed` gives the reason: the runs of the bucket that holds too few, or a gap too small for how much the runs vary. Still no cause. `explanation` names a site only when the reader can tell what it publishes, and otherwise stays empty.

**Tasks:**
- [x] Test: unit — the figures file gives each compared bucket's runs: "September 2026: 1 run; October 2026: 1 run".
- [x] Test: unit — `check` refuses a changed title with figures and no word of their state, and accepts it with "provisional", "cannot confirm" or "non si può dire"; short titles of the form the reader's report suggested pass, in English and in Italian.
- [x] Test: unit — `check` refuses "stable"/"stabile", "held", "rose"/"sale" and "changed"/"cambiato" on a provisional figure and "provisional" on one labelled cannot tell, accepts each label's own words, and accepts "cannot tell whether it rose" on a provisional figure.
- [x] Test: unit — a count of runs in a changed text passes when it is a bucket's and is refused otherwise; "la prima rilevazione" on a provisional bucket ranks nothing.
- [x] Implement; DECK.md (The second edition, Findings), ARCHITECTURE.md, CHANGELOG; version 0.16.1; full suite green.

**Done when:** on a provisional comparison, a changed title with two figures and no word of their state fails `check` with a message saying what to write, and titles such as "Acme: 51% favourable in October, 49% in November, a gap one October run cannot confirm" pass.

**Deviations:**
- The Italian title the reader's report suggested runs to 27 words, over the limit of 20; DECK.md gives a 19-word form of it.
- The bound of the provisional label ("3 runs or fewer", "3 run o meno") is not read as a count of runs, so a writer who copies the label is not refused.
- The second edition's test fixture said the data "stayed the same" on a provisional comparison; it now says the comparison is provisional.
- The tag `v0.16.1` is left to the release.

## M55: A page an action cites lists names, and "cannot be compared yet" says cannot tell ✅

**Why:**
- An action's `pages[].shows` written as one sentence rendered on the slide as single letters ("avenello.example/results lists R, e, s, u, not Avenello"). `check` passed it, so a deck reached its reader with those letters.
- "Le cifre di ottobre e novembre non si possono ancora confrontare" says what a provisional comparison shows, and 0.16.1 refuses it as a title with no word of its label. The writer has to switch to "non si può dire se è cambiato".

**Approach:**
- `check` refuses a page whose `shows` is not a list of non-empty strings. The message names the action and the address and gives the list form.
- The words of cannot tell gain "cannot (yet) be compared" and "non si può / non si possono (ancora) confrontare". As with the other words of cannot tell, they fit a provisional figure too.

**Tasks:**
- [x] Test: unit — `check` refuses `shows` given as a string, or as a list holding an empty or non-string item, and accepts a list of names; the action slide prints the names.
- [x] Test: unit — "the figures cannot be compared yet" and "non si possono ancora confrontare" pass on a provisional and on a cannot tell figure, and are refused on a changed or a stable one.
- [x] Implement; DECK.md (actions, The second edition), CHANGELOG; version 0.16.2; full suite green.

**Done when:** a deck whose action page gives `shows` as a sentence fails `check` with the list form in the message, and a provisional comparison titled "Avenello: 51% favourable in October, 49% in November; the two months cannot be compared yet" passes.

## M56: A name inside a longer listed name counts for the longer one, and a foil can be the category's own word ✅

**Why:** a study of an appellation needs to count the answers that recommend the category's generic word instead of the subject's name, such as "a good Avena" where the subject is "Valle Avena Superiore" and a foil is "Avena Classica":
- Listed as a foil, the generic word "Avena" is found inside "Valle Avena Superiore" and inside "Avena Classica". An answer that names only the subject then counts as naming the foil, and the generic word's count measures nothing.
- `design` refuses an unbranded question holding a foil's name, so a question asking for "the best Avena" cannot be written once "Avena" is a foil, although the question names no brand.

**Approach:**
- Presence, position and the foils named count an occurrence of a name only where it does not lie inside an occurrence of a longer name of the study (any alias of the subject or of a foil) that contains it. "Avena" in "Valle Avena Superiore" counts for the subject alone. The same holds between two aliases of different foils ("Avena" in "Avena Classica"). Two aliases of the same party need no rule.
- A foil may carry `"category": true`: its names are the category's own words. `design` accepts them in a question with `branded: false`, and the foil is counted in the answers as any other.
- DESIGN.md says when to use it: a subject whose name contains the category's word, when the reader needs the answers that give the word without the subject's name.

**Tasks:**
- [x] Test: unit — with subject "Valle Avena Superiore" and foils "Avena" (category) and "Avena Classica", an answer naming only the subject counts for the subject and for no foil; one naming "Avena Classica" counts for that foil alone; one saying "un buon Avena" counts for the category foil; the subject's position counts only foils named before it outside longer names.
- [x] Test: unit — `design` accepts an unbranded question that names a category foil, and still refuses one naming another foil or the subject.
- [x] Implement in the matching shared by presence, position and the foils named; DESIGN.md (foils), ARCHITECTURE.md, CHANGELOG; version 0.16.3; full suite green.

**Done when:** a study whose foil is the generic word of the subject's own name counts that foil only in answers that give the word outside every longer name, and its unbranded questions may say the word.

## M57: A partial snapshot run gives way to a complete run of the same snapshot ✅

**Why:** a snapshot run can end `completed_with_warnings` with a researcher's answers missing (an oat-drink study: 38 of 81 answers, two assistants of three mostly silent). The operator runs the snapshot again, and `period` pools every run of a snapshot with no floor, so the partial run drags each dimension's judged share under 80% (40 of 54) and the deck shows the dimensions without a figure, though the new run is complete. The only way out today is to move the partial run's file out of `history/runs/` by hand.

**Approach:**
- For a snapshot, `period` applies the run floor (90% of expected answers judged) whenever at least one run of that snapshot meets it: the runs under it are left out and named, with their judged share, in what the operator is told. When no run of the snapshot meets the floor, every run is pooled, as today.
- SNAPSHOT.md step 8: a run ended with partial researcher data is run again on the operator's go after its estimate, and step 9 says the partial run is left out once a complete one exists.

**Tasks:**
- [x] Test: unit — a snapshot with a run at 38 of 81 judged and a later run at 81 of 81 pools only the later one, and the period's lines name the run left out; a snapshot whose only runs are under the floor pools them all.
- [x] Implement in `period` (snapshot branch of the run selection); SNAPSHOT.md steps 8 and 9, ARCHITECTURE.md, CHANGELOG; full suite green.

**Done when:** a snapshot run again after a partial run gets a period and a deck from the complete run alone, without a file moved by hand.

**Deviations:**
- `resume` and `promote` read a deck's runs from its `reports.json` entry, so a run its period left out stayed unread and sent the folder back to step 9 on every call. `_unread` now counts the runs that period left out under the floor as read; tested.

## M58: A settings change bound after the run it shaped is dated at that run ✅

**Why:** an operator changes a snapshot's rounds in Sentl (3 to 1, so that smaller runs get through a provider outage) and starts a run before `bind` records the change. `bind` dates a settings-only version at the bind, because a settings change leaves the questions' `updated_at` as it was (`_saved_at`). `ingest` then matches the run against the previous version: an oat-drink study's complete 1-round run read as 27 judged of 81 expected, under the judged floor, and the period fell back to pooling it with the partial run M57 leaves out. Today only a hand edit of the version file fixes it.

**Approach:**
- `bind --run <file>`, when the version it records or finds unchanged differs from the one before only in settings: if the run started after the previous version's date and before the new version's, and the rounds and models the run observed (`observed()` in ingest) match the new settings and not the previous ones, the new version is dated at the run's start. The existing `_to_match_again` then names the runs to ingest again, and `ingest` matches them against the new version.
- A run whose observed rounds and models match the previous version leaves the date as it is.
- SNAPSHOT.md and SETUP.md: after `update-project-settings-tool`, bind the saved project before the next run.

**Tasks:**
- [x] Test: unit — version 2 with rounds 3; rounds changed to 1; a run started before the bind that observed round 1 only; `bind --run` dates version 3 at the run's start and names the run to ingest again; after ingesting it again its expected answers are 27. A run that observed 3 rounds keeps the version at the bind date.
- [x] Implement in `setup.py` (`bind`); SNAPSHOT.md, SETUP.md, ARCHITECTURE.md, CHANGELOG; full suite green; version 0.16.5.

**Done when:** a run started between a settings change in Sentl and its bind is matched against the settings it ran with, without a file edited by hand.

**Deviations:**
- Answers of round 1 alone fit 3 rounds as well (a run stopped after round 1), so a lowered rounds count is told only by Sentl's `expected` count: `bind` takes an optional `--runs` (list-runs-tool), whose rows are candidates too, so a run not yet ingested dates the version. The answers of `--run` and of `history/runs/` decide only when they hold a model or a round one of the two settings lacks. Tested, with the partial run.
- The move applies also when `bind` finds the version unchanged, so a folder bound before 0.16.5 is corrected by a second `bind --runs`; tested as found live.
- A run of the previous settings started after the first run of the new ones leaves the date and is named in a note; tested.
- `ingest.plan_of` computes a version's plan and expected count for `ingest` and `bind`.
