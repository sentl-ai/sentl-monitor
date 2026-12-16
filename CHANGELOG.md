# Changelog

Each release of sentl-monitor, newest first. The version is `metadata.version` in
`skills/sentl-monitor/SKILL.md`.

## 0.16.5 (2026-12-17)

- A change of models or rounds alone bound after a run it shaped is dated at the start of the first run that ran with
  it, so that run is matched against the settings it ran with. A snapshot's rounds lowered from 3 to 1 before a run
  that `bind` recorded later made that complete run read as 27 judged of 81 expected; it now reads 27 of 27. `bind`
  takes the new optional `--runs`, the list-runs-tool response read now, whose expected count of each run tells which
  settings it ran with; the answers of the run given with `--run` and of the runs already ingested tell it when they
  hold a model or a round only one of the two settings has. `bind` names the runs already ingested to ingest again,
  and it does so too when it finds the version unchanged, so a folder bound before this release is corrected by a
  second `bind` with `--runs`.
- A run whose answers fit both settings, as a run of 3 rounds stopped after round 1 fits 1 round, is told by the
  expected count alone; without it the version keeps the date of the `bind` and a note names the run. A run of the
  previous settings started after the first run of the new ones also keeps the date, and a note names both runs.
- SETUP.md step 5 and SNAPSHOT.md step 8: after `update-project-settings-tool`, bind the saved project before the next
  run starts; when a run started first, bind with `--runs`.

## 0.16.4 (2026-12-17)

- A snapshot run with under 90% of its expected answers judged, such as a run that ended `completed_with_warnings` with
  a researcher's answers missing, is left out of the period once another run of the same snapshot meets that floor.
  `period` names it with its judged share ("run 7001, 47% of expected answers judged (38 of 81), under the 90% floor").
  When no run of a snapshot meets the floor, every run of it is pooled, as before. `resume` and `promote` count a run
  the deck's period left out as read by that deck.
- SNAPSHOT.md step 8 runs a snapshot again after a run with a researcher's answers missing only on the operator's go
  after its estimate; step 9 says the partial run is left out once a complete one exists.

## 0.16.3 (2026-12-16)

- A name inside a longer name of the study counts for the longer one. With the subject "Valle Avena Superiore" and the
  foils "Avena" and "Avena Classica", an answer naming only the subject counts for no foil, one naming "Avena Classica"
  counts for that foil alone, and the subject's position counts only the foils named outside longer names. Presence,
  position, the foils named and the former names read the rule. A study with no name inside another counts as before.
- A foil may carry `"category": true` when its names are the category's own word. `validate` accepts them in a question
  with `branded: false`, and still refuses there the subject's aliases and those of any other foil. The answers count
  a category foil as any foil.

## 0.16.2 (2026-12-15)

- `check` refuses an action page whose `shows` is not a list of non-empty strings. A sentence there printed on the action's
  slide as single letters. The message names the action and the page address and gives the list form. A page with no
  `shows`, or an empty list, is accepted as before.
- "Cannot (yet) be compared", "can't / can not (yet) be compared", "non si può (ancora) confrontare" and "non si possono
  (ancora) confrontare" are words of cannot tell: they fit a provisional figure, start a clause of cannot tell, and are
  refused on a changed or a stable one.

## 0.16.1 (2026-12-15)

- The title of a slide of what changed that gives figures says what the comparison shows for them, in a word of their
  label: which way a changed figure moved, that a stable one held, that a cannot tell one cannot be told, that a
  provisional one rests on too few runs. `check` refuses such a title with none of those words, and a word of a state the
  label is not, such as "stable" or "stabile" on a provisional figure, and says what to write. A word of cannot tell fits a
  provisional figure, and a word inside its clause ("cannot tell whether it rose") is not read as a trend.
- The figures file gives, under each project compared, each bucket's runs on the answers both share: `runs compared:
  October 2026: 1 run; November 2026: 3 runs`. `check` accepts those counts in the text of the slide of what changed
  ("one October run", "una sola rilevazione") and refuses a count no bucket holds. "La prima rilevazione" and "l'ultima
  rilevazione" no longer read as a ranking on a provisional bucket.
- DECK.md: a provisional or cannot tell title, or its `observed`, gives the reason the reader needs, and an explanation
  names a site only when the reader can tell from its name what it publishes.
- `check` accepts on the facts slide the totals over its rows: answers stating today's figure beside an old one, answers with only an old figure, and silent answers.
- When no fact of a period holds an outdated term, the facts slide draws no column of answers with only an old figure, and its head, legend, summary caption and excerpt captions say "the figure" instead of "today's figure".
- A topic with no monitored competitor named prints "no competitor named", and a block citing no other site "no other site cited", instead of "0".
- The sources table's third column counts the answers citing only other sites, with no page of the subject or of a competitor. `figures.md` gives that count beside the answers citing any other site, and `check` accepts it.
- The method table gives how many times each question was put to each assistant, the number of runs when there are several and it differs, and the schedule. A snapshot prints no schedule: "3 times to each assistant" replaces "1, no schedule, 3 rounds each".

## 0.16.0 (2026-12-11)

Each headline of a period is labelled changed, stable or cannot tell, from the runs of both buckets.

- A run is the unit. A run's value of a metric is the mean over the cells both buckets hold of each cell's value in that
  run, its rounds pooled first, each cell weighing the same. A headline compares the mean of the run values of the two
  buckets, with a Welch 95% interval.
- `study.json` takes `margins`, `{"mean": 0.3, "share": 0.10}` when left out; `validate` refuses a value that is not a
  positive number. A headline is changed when its whole interval lies beyond the margin and the Benjamini–Hochberg
  procedure at 0.10 holds it over the period's headlines, stable when the interval lies within the margin, and cannot
  tell otherwise. A bucket of 3 runs or fewer, on either side, is provisional: both figures and the difference, with no
  label.
- Each project's `record` gains `headlines` (the project's mean, presence, favourable and current shares, and each
  dimension's mean) and `screen` (the cells ranked by their difference, unlabelled). The material lists both, and
  `period`'s `Record of` line names the headlines labelled changed or says the record is provisional.
- The slide of what changed shows each row's label, or "provisional: 3 runs or fewer". `check` refuses "rose", "fell",
  "improved", "worsened" and their Italian equivalents on a project with no row labelled changed.
- `compare` labels each row of two snapshots the same way, on their runs' values; a snapshot of one run is provisional.
- The period file loses `comparison`: the range of four earlier periods, the change thresholds and the verdict changes
  are gone. `previous`, `design_changes`, `cited` (the domains cited new or lost) and `presence_sources` move to the top
  level and are set against the period before alone; `presence_sources` follows a presence headline labelled changed.
  `period` prints `Since the period of` in place of `Compared with the period of`.
- The slide of what changed shows, for each row with a headline, the headline's own before and now, the run values its
  label is computed from, in place of the pooled figures of the record, which differ when runs answer a cell unequally.
  The difference on a row is that of the two figures shown, so 42% and 43% read "+1 point". Its
  basis sentence reads "The table compares only the answers asked and judged the same way in both months: 3 of 3
  questions, from 2 of 2 assistants". The cover and footer of a deck name its bucket ("December 2026", "week 2026-W49",
  "Q4 2026"), not the span from the first run to its end; a period file with no bucket keeps the span.
- A project whose replacement was answered otherwise since the period before was built has its design changes and cited
  domains left out, and `period` says so; its record reads that bucket again from its runs.

Facts have days, and each run is read against the fact that held on the day it started.

- A fact in `study.json` takes `valid_from` and `valid_to` (`YYYY-MM-DD`, UTC, both included); a fact with neither holds
  always. `validate` refuses a `valid_from` after its `valid_to`, and two facts of one question that hold on a common
  day; `period` refuses a day that is not a date. The judge's instructions give a dated fact's days.
- `period` reads each run against the facts that held on its day, so a bucket a fact starts in counts its earlier runs
  against the fact before it. A question's `facts` gains `held`, each fact read with its days and runs, when a fact has
  days; the material prints it.
- An outdated term stated only in sentences that mark it as past ("has left", "former", "until March 2026", "l'ex",
  "non è più", "fino a settembre 2026") counts as the current fact. The phrases are those of the market's language,
  and a fact may add its own in `former`.
- Under `continue`, when each project records a fact the other lacks, the old project's fact holds up to the day before
  the replacement and the successor's from it. The deck no longer refuses the two facts, and no fact is removed by hand.
- `monitor.py fact --question <key> --verified YYYY-MM-DD` records the day a fact's page stated it (`verified_at`), and
  `fact --conflict "<text>" --source <url>` appends what a page states against it to `conflicts`. Neither changes the
  fact, its terms or its days, and neither changes the criteria or the deck.
- `report` gains step 5, before the period: the agent reads each fact's page, records the check or the conflict, and
  tells the operator of a conflict. Steps 5 to 7 become 6 to 8.

An answer that names the subject beside a namesake is listed for the operator, with the scores the answers' text
contradicts.

- In a study recording namesakes, an answer to a question naming the subject is mixed when it names the subject by an
  alias no namesake's label holds and bears a mark of a namesake (its place, product, listing, domain, or an inline
  citation of its page). It is about no namesake, so the namesake figures and `namesake_answers` leave it out.
- A mixed answer counts as the weighing assigns it, the subject's, in the record's cells as in the period's own cells,
  so a deck never shows two presence figures for one bucket; the namesake figures leave it out. Each record row counts
  its `mixed` answers, which no figure reads.
- The period file gains `mixed` per project: the count of the period's bucket, the count of the bucket before from the
  record (null when that bucket was counted before this release), and each mixed answer's run, answer id, model,
  question, score and cited addresses. `period` prints `Mixed answers of K: n`.
- The period of a report gains `judge_disagreements` per project: an answer scored 1 or 2 that names the subject, is
  neither mixed nor about a namesake and, on a question with a fact that day, states only the current term
  (`low_but_present`); an answer scored 4 or 5 that states only an outdated term or is mixed (`high_but_wrong`). Each
  quotes the judge's report whole, or null when Sentl sent none. `period` prints `Judge disagreements of K: n`.
- REPORT.md has the agent show both to the operator in the chat, who decides whether to edit a rubric or tell Sentl.
  The deck shows neither.

The code decides the deck's slides, and each finding is written in three fields `check` reads against `record`.

- A deck whose earlier deck proposed no action draws no slide of earlier actions.
- The slides follow a catalogue the writer cannot change: the opening, one slide of what changed per project whose two
  buckets share a cell, the evidence block by block, the sources, the earlier actions, the suggested actions, the method
  and the questions. A project whose buckets share no cell gets no slide of what changed, and the opening says why;
  `check` refuses a `changed.<key>` for it.
- `changed.<key>` and each evidence slide hold `observed`, `trend` and `explanation` in place of `read`, printed as one
  paragraph. `check` refuses a trend other than the label of the figure named, a word saying a figure rose or fell
  unless the trend is changed, a causal word in the explanation, and an explanation naming a site that neither entered
  nor left the sources. A `deck.json` with `read` still renders and passes; `deck` run again moves it into `observed`.
- On a bucket of 3 runs or fewer the deck and the quick deck give no position, list the competitors in the study's
  order, and `check` refuses a word ranking questions, assistants or competitors (weakest, strongest, best, worst, first,
  last, leads, trails, and the Italian ones) outside a quotation.
- M43 defects fixed: a model Sentl no longer lists keeps the public name an earlier period recorded; when the projects
  ask different numbers of assistants, the opening says each asks its own in place of one count; `check` reads "1 of its
  21" as a count and holds a count of any site or page the sources slide prints; "about-us" is no first person and
  checking a listing is no request for one; a page counts once per answer, and a bare host is not printed among the
  pages; a reason counting a page draws no whole-site count under it.
- `report/DECK.md` drops the rules `check` and the code enforce (583 lines to 361), and `report/QUICK.md` likewise.

## 0.15.0 (2026-12-11)

Each run keeps what it measured, and each period says which runs it lacks.

- `pending` and `runs` build no period while a run started in its bucket is not final yet: `nothing_new` names the
  open runs, and the next invocation reads them, so a run open at the bucket's end is no longer lost.
- A run snapshot keeps `observed`: the models that returned an answer and the highest round Sentl numbered. Each judged
  answer keeps `judge_report`, the judge's reason for its score, when Sentl sends it as a text. Run files ingested
  before keep their content and are read as before.
- `ingest` records a `failed` or `stalled` run in `history/ended.json`, with its start, end and Sentl's error, and exits
  0. It wrote nothing and exited 2 before. A second ingest of the same run adds nothing. `runs` lists the ended runs of
  the window not recorded yet on a `Record:` line, and `pack` carries the file in both modes.
- `detect` records a change of schedule or of activation in Sentl with its values before and after. Neither starts a
  new baseline or changes a figure of the period, and `setup payload` does not refuse a project that differs from its
  latest version only there.
- `period` writes `health` per project into the period file and prints a `Health of` line for the operator: the
  completed runs of the period, the ended runs that started in it, and, on a daily or weekly schedule, the ISO weeks
  with no completed run. The deck shows none of it.

A period is a whole calendar bucket, and each project's record compares it with the bucket before on the same cells.

- `study.json` takes `bucket`: `week` (ISO, Monday to Sunday), `month` or `quarter`, `month` when absent. Bucket
  boundaries fall at UTC midnight. `period --date D` builds the latest bucket complete by D, named by D; a first period
  rebuilds the K buckets before it, each named by its last day. A study with no `bucket` now gets monthly periods,
  whatever its `report_every`.
- A bucket an earlier report covers is not built again: `period` exits 2 and says when the next bucket completes, and
  `pending` returns `nothing_new`. A weekly schedule with monthly buckets builds nothing until a month completes.
- The period file gains `bucket: {size, start, end}` and `record`, one per project: the bucket and the bucket before,
  the answers, mean, presence, favourable and current-fact counts per cell (exact model id, question key, criteria
  hash) and per run, the cells common to both buckets, and the project, dimension and question figures on those cells
  with fixed weights. With no common cell the record says so and gives no delta. `period` prints a `Record of` line
  per project. `comparison` is kept as it was; the deck still reads it.
- The bucket before is counted from the runs in `history/runs/` under the rules of the running version whenever every
  run the earlier period file lists for the project is there; only when some are missing is it read from that file's
  cells, and `period` prints `Bucket before of K read from the period file of D: its counts follow the version that
  wrote it.` A slim pack keeps the period file of the bucket before, so the next record needs no run file of that
  bucket. `before` of the record gains `read`: `runs` or `period file`.
- A later period starts at its bucket's start, or after the last run of the previous period when that run falls
  inside the bucket, as after a period built by 0.14.0 or earlier or after a followed snapshot. A run that started in a
  bucket an earlier report covers is read by no later period; `runs` no longer fetches it.
- The halves of a first period are gone: no `.first.json` or `.second.json` file is written, and the material says
  previous period and this period. `unpack` still takes the halves files of a pack written by 0.14.0 or earlier.
- `design` counts the runs per period by `schedule` and `bucket`.

The deck's slide of what changed reads the period's `record` and draws a chart of the history.

- The record of the report's period carries `series`: per bucket in history, each vendor's mean rating, answers and
  exact models. A bucket with no completed run is a gap. `period` carries it forward from the latest earlier period
  file.
- One slide of what changed per project whose bucket before holds answers, right after the opening slide, drawn
  whether or not that bucket has a deck. It holds a line chart of each maker's mean rating over the buckets, with a ring
  and the model's name where a maker answers with a new model and the two buckets compared shaded, a table of both
  buckets' figures on the answers they share with the difference of each, and a sentence on how many assistants and
  questions those answers are of. With no answer shared, the slide says why and shows no table. The 20-point step is
  gone: nothing on the slide is labelled as changed.
- The writer fills `changed.<project key>.title` and `.read`. `earlier` keeps only `date`, `actions_title` and `now`;
  `deck` moves a title and a read filled under `earlier` to the first project's slide. `check` accepts the counts of the
  bucket before, an assistant's included, when the record holds both numbers, and refuses any other.
- The method slide states the models that answered and the rounds each run returned, from the runs' `observed`, and a
  range ("1 to 3 rounds each") when the runs differ.
- `nothing_new` names the bucket a run is open in as `period` names it ("the month 2026-03, 2026-03-01 to
  2026-03-31").

Golden studies and a held-out run test the periods of a whole series.

- `tests/python/goldens.py` drives a fictional study's twelve weekly runs through `adopt`, `detect`, `ingest`,
  `period` and `check`, in seven cases that each change one thing: an assistant replaced, a rubric edited, a stalled
  run, a first period of one run, a fact's outdated term, answers about a namesake, and a page cited in one
  week. `tests/goldens/<case>.json` holds the values the two period files must hold at the paths that read the change
  right today; `python3 tests/python/goldens.py --write <case>` writes a file again on request. The series runs
  from 22 October; its two periods are November and December, and the criteria hashes in the goldens are numbered
  labels.
- `python3 tests/heldout/run.py --studies <folder> --out <folder>` copies study folders kept outside the repository,
  builds their periods again at the dates of their reports, in order, and writes `summary.json` and `summary.md`: per
  date, what each period was compared with, the changes it called, `health`, and what `period` printed or refused. It
  writes nothing into the source folders.

## 0.14.0 (2026-12-10)

A study whose projects are replaced by new ones, asking the same questions of newer assistants, no longer counts those
questions twice. The operator chooses, per replaced project, whether it leaves the study or its successor carries on its
series, or answers that the new project replaces nothing.

- `monitor.py replace --project OLD --by NEW --series exclude|continue|apart [--date D]` records the answer and its
  date on the old project in `study.json` and, for `exclude` and `continue`, in `sentl.json`. `--series` has no
  default; a second call changes the answer and says what changed. `D` is written YYYY-MM-DD and defaults to the local
  day, as `period` takes it. The old project, its runs and its versions are kept. `replace` refuses a project not yet in
  `sentl.json`, and a second `continue` into a successor another project already continues into.
- `apart`: the new project replaces nothing; both are separate series, and `period` stops asking about the pair.
- `exclude`: every period dated from the replacement on leaves the old project out, its last runs included. The cover,
  the summary, the slides and the question list count the new project's questions only, and `runs`, `pending` and
  `pack` stop reading the old project's later runs.
- `continue`: the old project's runs are read as the new one's. A question worded the same in both (whitespace and case
  aside) is one question with the answers of both, a topic of the same name one row, and a question only one project
  asks keeps its own row. Each period matches the questions against the versions its runs were asked under, by text
  and, where a text is asked under two topics, by topic name too; `period` names the old project's questions that stay
  rows of their own. Answers the old project's runs gave to a matched question under other criteria than the new
  project's are left out, as a project's own runs judged under earlier criteria are, and `period` says so. A matched
  question holds the facts recorded on both projects' questions, the new project's record winning on the same fact.
  Where the assistants differ, the method slide, and the quick deck's method line, say from which date the questions
  are put to which assistants, and to which before, when this period or the one it is compared with holds the old
  project's runs. The first period's rebuilt periods and halves read the series across the change.
- Two projects of a study where more than half of one's questions are worded as the other's are a pair the operator
  answers for. `adopt` asks at once, for every project already in the study that the new one pairs with, and gives the
  three answers. With no answer recorded for a pair, in either direction, `period` stops with exit 2 naming the pair,
  the three answers and the command, whatever the two projects' runs, dates or state in Sentl, and also when neither
  has a run in the period. Unattended, `report` stops there. A study adopted before 0.14.0 that holds such a pair, two
  projects for different audiences asking the same questions for example, stops once, at its next `period`, until the
  operator answers (`apart` for separate series). `deck` refuses a period built before the answer was recorded or
  changed. A later period is not compared with an earlier one built under another answer for the replaced project,
  nor for its successor where `continue` is the answer then or now, and `period` says so.
- In Italian, the article or preposition before a date on the 8th or the 11th is elided: «dall'8 ottobre», «dell'11
  novembre».
- With `same_audience`, rows of two projects sharing a topic's name or a question's text carry the project's name.

## 0.13.1 (2026-12-07)

The repository is now github.com/sentl-ai/sentl-monitor; the old address redirects to it.

- The plugin marketplace is `sentl-ai/sentl-monitor`: `claude plugin marketplace add sentl-ai/sentl-monitor`. A
  marketplace added from `GuidanceStudio/sentl-monitor` keeps working through GitHub's redirect.
- The copyright holder and the plugin's author are Guidance S.r.l., the company that publishes Sentl.
- The README and SKILL.md say that Claude Code, opencode and Codex are tested, as the recorded runs show.
- The repository's history starts from this release. The changes of earlier releases are listed below.

## 0.13.0 (2026-11-17)

A snapshot is designed exactly as a study is, and differs from it only in schedule, report cadence and the cost shown.

- `snapshot` starts from `brief`, with what a prospect gives: with no client material the themes come from the
  operator's remarks, the search suggestions and a probe (the new origin `probe`), and the personas are a list, as in a
  study. It hands over to `design` steps 2 to 9, the one rule for both: themes with their origins, five to seven
  dimensions per project, each fed by a theme, two or three questions each, projects split by persona group and by
  naming the subject or no brand, and the funnel offered as a default for spreading each persona's questions.
- `validate` runs the study's checks on a snapshot, plus the absence of a schedule and of a report cadence. A snapshot
  folder of the earlier shape (four or five dimensions of one question, no themes) keeps its rules, and `period`,
  `deck` and `compare` still read it.
- Each project of a snapshot is one snapshot in Sentl with `rounds`, 3 proposed; `payload` sends them as the last
  bullet of this section says.
- Models: two families or more, one that searches the web, the audience's assistants; `review` prints each project's
  models with their tariff per call and the credits of one run, and warns on a project of one family.
- Cost: `review --monthly-credits --credits-available` sets a study's credits per 30 days against the plan, and a
  snapshot's credits per run, at its rounds and at 1 round, against the credits available. `snapshot` shows
  `estimate-run-tool` before each snapshot's run.
- Several snapshots in one folder: `resume` takes one run listing per snapshot and names the snapshot each step
  concerns; the snapshots run one after the other, each on its own go; `period` pools every completed run of every
  snapshot, a snapshot run again by hand included, and the deck counts the answers from what it pooled. `close` takes
  `--project`. `compare` refuses a folder of several snapshots.
- Following the subject: `promote` adds a schedule, `rounds` and `report_every` to the same `study.json`, keeps the
  snapshots' bindings under `snapshots` in `sentl.json`, and `setup` creates each project. `bind` of a project created
  for a key asked before keeps its questions comparable, so the first report compares with the snapshots' period.
- `ingest` refuses a run whose `project_id` is not the project `--project` is bound to, with exit 2 and both ids; after
  `promote`, a run of a snapshot set aside under `snapshots` is refused the same way.
- A run ingested after a snapshot's deck passed, such as one run again by hand, brings `resume` back to the period and
  the deck, and `promote` refuses it until then. The snapshot's new deck replaces the earlier one in
  `history/reports.json` and is no second edition of it.
- `period` on a snapshot folder leaves out a snapshot never created or never run, and names it, where it stopped on
  an error. `resume` does not read the listing of a closed snapshot, and a folder whose snapshots were all closed
  before a run was ingested ends at `done`, saying that no deck is written.
- `brief` keeps the fallback for a host with no network: questions with no `suggestion`, and the operator told. The
  `snapshot` playbook says that every start of a snapshot run sends `confirm: true`, after the operator's yes on that
  run's estimate.
- `download` and `import` read an `export-runs-tool` file of `schema_version` 2, where a snapshot's project has no
  `schedule_frequency` and no `is_active`; `get-project-tool`'s response of that shape is read too. A later version is
  still refused with exit 5.
- `bind` dates a version at the time Sentl saved its questions (`updated_at`), not at the time it runs, so a project or
  snapshot bound after its runs has those runs matched against its questions. A `bind` that finds the project
  unchanged corrects a version recorded late in the same way, and names the runs ingested under the version before.
  `ingest` of a run already ingested matches it again when the version in force at its start changed, and says so.
- A theme that feeds several dimensions, its `dimension` a list of keys as `validate` accepts, no longer stops `deck`
  and `deck --quick` with exit 6; `review` lists its keys.
- A project named as a snapshot, `Snapshot · <subject> · <project> · <date>`, is shown in both decks by its project
  part, without "Snapshot", the subject or the date. The summary's ceiling counts the writer's texts only, 70 words on
  either deck (`SUMMARY_WORDS`), so the labels and figures the code draws for several projects no longer take the
  writer's room; the check of each slide's height still keeps the summary on its page. A facts row whose label carries
  its source and date counts as two lines, so a facts slide of five such rows is drawn dense, and a dense slide of long
  labels keeps their smaller type.
- On the summary, a block that draws a figure per project puts each project's name on a line of its own above its
  figure, under a caption that leaves out the subject ("risposte favorevoli"), and such a summary draws its rows
  tighter: with two figures in two of its three blocks, a one-line title, three found answers of two lines and a first
  action of two lines, it fits a page. A summary that still runs over with each of the writer's texts cut to one word
  is reported as the code's ("the figures the code draws on slide 3 run over the page by themselves: report it") in
  place of asking the writer to shorten.
- The sources slide draws the column of answers citing competitors' pages only when a foil in `study.json` carries
  `domains`; without them it printed "0 of 120" beside a competitor's site listed among the other sites. `deck` names
  the foils without domains, whose sites count among the third parties. The line under the table lists every action
  naming a site ("avenello.example (azioni 1 e 3)"), where it kept the first one only. On a quick summary of several
  projects the caption of the favourable answers leaves out the subject ("risposte favorevoli"), as on the full deck;
  the answers naming the subject keep it, and a quick summary of one project is drawn as before.
- `payload` always puts a snapshot's `rounds` in `create-snapshot-tool`, 1 included, since Sentl creates a snapshot of
  5 rounds when they are left out, and in every `update-project-settings-tool` call on a snapshot, as on a project.
  Sentl takes 1 to 10 rounds on a snapshot since 2026-11-17; the skill sets no limit of its own, and a refusal stops
  the route with Sentl's code and message. The `snapshot` playbook no longer has the operator run a snapshot of 1 round
  several times by hand to reach several answers; a snapshot run again by hand is still read.

## 0.12.0 (2026-11-16)

Both decks open with a summary, and the quick deck closes on suggested actions.

- The full deck's slide 3, "In sintesi" ("In short"), gives the main finding, then each group of questions with its
  figure and one sentence on what lies behind it, then the first suggested action and the slide that lists them all. It
  draws no chart, and holds at most 120 words with what the code draws on it (`SUMMARY_WORDS`); a figure said more than
  twice there is refused.
- The subject's position among the names monitored moves from the found slide to one line under the chart of the first
  slide of presence. That the questions about the subject were not asked about the competitors is said on the method
  slide.
- The full deck's order: cover, what this report shows, the summary, the evidence, the sources, "Azioni suggerite"
  ("Suggested actions"), then an appendix with the method and the list of questions, each page of it marked "Appendice"
  ("Appendix"). What changed follows the summary; the earlier edition's actions come just before the suggested ones.
- The quick deck opens with a summary (each project's figure, its rows added up, and one sentence) and closes, before
  the sites and method, on one to three suggested actions: work on the subject's own pages, or a check of a page the
  answers cite, each resting on a count a row draws. `check` refuses a request to a third party. The schema is
  `sentl-monitor/quick@2`; `deck --quick` adds the summary and the actions to a `quick@1` file and keeps its slides.

## 0.11.0 (2026-11-14)

The full deck says each thing once, in fewer words.

- The text under a card on "what we found" may not restate the card's figure: `check` refuses it and asks what lies
  behind it. The presence card's note is one line: the subject's position, and the names a few answers away with how
  many more or fewer they have.
- An evidence slide numbers the questions of its table; an excerpt on one of them points to its row instead of printing
  the question again, and excerpts on one question outside the table print it once. An excerpt holds at most 30 words.
- Evidence slides and the found slide name their group in a few words ("Questions about Avenello"); slide 2 alone prints
  each group's question, with one example question per column.
- Slide 2 lists the assistants once, in the line on how questions are asked, and says how an answer is rated; the method
  slide no longer repeats the scale and notes a competitor's count that leaves out the questions naming it.
- The sources slide gives one count beside each site; how many of a site's answers name the subject is shown only beside
  a site an action names. The note on how the columns add up is gone.
- The action strip on an evidence slide no longer repeats the site's count, and the actions slide leaves out the code's
  line on a site when the action's why already gives that count.
- Word limits `check` names: a title 20, a slide's read and a found answer 25, an action's what and why 20 each, a
  content slide 230 counting what the code draws (`WORD_LIMITS`, `SLIDE_WORDS`). Over the ceiling, `check` names the
  slide's longest texts.
- The quick deck: a row's sentence holds at most 25 words and may not restate the count its row draws; excerpts hold at
  most 30 words.

## 0.10.0 (2026-11-14)

The full deck's fixes from an independent read of three client decks, and answers about a namesake counted apart.

- The question with the most unfavourable answers is drawn as a row of its own with one of those answers quoted; the
  deck never says a topic has no action, and the reason goes to the operator.
- `found.block` names the block the title of "what we found" is about; `check` refuses a first action of another block.
- The facts slide draws no rating; under each excerpt it prints whether the answer states today's figure, an old one,
  both or neither.
- Labels readers stopped on are rewritten: the overlap note, the spread line, the description card's note, the cover's
  kind (first report, update, single reading) and the method's "times asked"; one project's figure has no name over it.
- A deck of one block draws its card across the slide; a one-row evidence slide holds up to three excerpts, one per
  assistant.
- `subject.namesakes` in `study.json` (label, places, products, domains, listings). `period` marks an answer to a
  question on the subject as about a namesake when the namesake's marks outweigh the subject's; the favourable figure
  counts only answers about the subject, and namesake answers are a part of the bar of their own, in the full and the
  quick deck. `design` adds to anchor 1 of those questions' rubrics that an answer describing a namesake rates 1;
  `adopt` asks for namesakes and `demand namesakes` proposes candidates.
- `by_market` in the deck draws one position per topic on questions naming no subject, never a rank pooled across
  markets.
- With fewer than six answers per question, slide 2 says the answers show which assistants name the subject, not how
  often, and the card lists those assistants; `check` refuses a comparison resting on a difference of one answer.
- The sources slide names the sites the actions are about and the subject's own pages, and groups review sites on one
  line.
- A block above eight topics may hold a fourth evidence slide.
- `subject.former` marks an alias as a former name; `period` counts answers carrying only that name and the pages they
  cite, and the deck shows the count.

## 0.9.0 (2026-11-14)

A quick deck of the same period, with no actions: `report --quick`, `deck --quick`, and the snapshot's choice of deck.

- `deck --quick` writes `reports/<date>.quick.json` and the figures file: one slide per project of the period, split
  evenly when a project has more than six topics, one row per topic with answers. The code draws each row's figure
  (answers naming the subject beside the competitor named most, or favourable answers beside the neutral and
  unfavourable ones), the cover and a last slide with the sites cited most and how the answers were read. The writer
  fills each slide's question and title, and each row's sentence and excerpt (`report/QUICK.md`).
- `check` on a `.quick.json` refuses slides or rows other than the period's, texts over their length, an excerpt not
  verbatim in that assistant's answers to a question of the row's topic or cut inside a sentence without `[…]`, a figure
  the period does not hold, all-or-nothing words the figures do not bear out, the study's and the machine's words, and a
  slide taller than its page. A quick deck that passes records its period in `history/reports.json`, as a deck does; a
  full deck of the same date that passed stays the record, and a quick deck is never the earlier edition a later deck
  compares its actions with.
- `pdf --quick` prints `reports/<date>.quick.html` and `.pdf`, one page per slide, and copies the PDF to `reports/share/`
  under the quick deck's name ("summary", in Italian "sintesi").
- `report --quick` builds the period and goes on into the quick deck; `snapshot` asks at step 9 which deck the reader
  receives.
- `pack` carries the deck an entry names, full or quick, and a draft of either.

## 0.8.0 (2026-11-11)

The deck is the only report: `report` and `snapshot` build the period and go on into the deck, and the long report is
no longer written, printed or offered.

- A deck that passes `check` is the record of its period in `history/reports.json`: with no report of its date, its entry
  holds the period's runs, so the next period starts after them and compares with it. A long report an earlier version
  wrote keeps its entry, with the deck beside it.
- `check --unattended` on a deck that fails records `draft` in `history/last-report.json` with the problems found and, when
  the date has no entry yet, the period as a draft in `history/reports.json`, so the next invocation finds no new run. The
  same deck checked again and passing makes the entry final and records `written`.
- The deck's `check` writes the entry of its date again from the period it read, on a redo and on an entry an earlier
  version wrote, so a run ingested since is not pooled again by the next period. A long report named in the entry stays
  named while its file is in the folder. A deck that passes makes a draft entry final and records `written`.
- `check --unattended` on a deck that fails, on a date that already has an entry, records the period's runs in it and keeps
  its status; the message after it says what the entry holds.
- `snapshot resume` and `promote` treat a folder whose only record is a long report an earlier version wrote as a folder
  still to deck: a deck passed `check` when the entry names it in `deck`, or names a deck as its final `file`.
- `pack` carries the deck the latest entry holds as an unattended draft and the material of its period, so the draft can
  be fixed after `unpack`.
- The line a deck prints under a page an action asks, and the checks on what that page lists, find the subject by its
  aliases as well as its label: a page naming it by an alias no longer reads as one that leaves it out.
- An excerpt that starts right after a Markdown rule (`---`) starts a sentence, and needs no `[…]`.
- After the site said to be cited most, a count after "by" ("by 25 answers", "da 25 risposte") is that site's count and
  is refused when the site has no such count, as DECK.md's own example writes it.
- DECK.md, SKILL.md and README ask for three to five actions, fewer when the evidence slides allow fewer: each action
  needs an evidence slide of its own, and a block holds at most three.
- Playbooks, README, ARCHITECTURE and the messages of `pdf` write `pdf`, not `pdf --deck`; `--deck` stays accepted.
- The line under a page an action asks shows at most four of the names the page lists; when the subject is among them
  past the fourth, it takes the fourth place, so the line never reads as a page that leaves it out.
- A snapshot's deck promises no next report: slide 2 says it is a single reading and what asking the same questions
  again would show, and so does the note under the actions. Every deck says a new reading, not the next report, can
  reverse the order of two close names.
- `period`, `runs`, `pending`, `pack` and `unpack` say "period" in the chat where they said "report", and the material's
  heading reads "Material for the period of <date>".
- The copy to send is named in the study's `report_language`: in Italian, `<Subject> + Sentl.ai - deck di monitoraggio
  (dal <start> al <end>)`.
- A snapshot's method slide says it ran once with no schedule, where it showed Sentl's daily setting; slide 2 says each
  question was asked once when every project ran once, one round; the rating scale is explained only when the description
  or facts block draws it.
- The found slide of a deck with one block keeps its card as tall as its content, with the figure under the finding.
- A deck checks on a snapshot's one run: a test builds, checks and prints it.
- The deck is the only thing the reader gets. `report` builds the period and goes on into `report/DECK.md` in the same
  invocation; no playbook writes or prints `reports/<date>.md` any more. Unattended, the deck is written and checked with
  `--unattended`, and the reader's test and the audit are left to the operator before the deck is sent.
- `snapshot` ends with the deck of its one run: step 9 builds the period and follows `report/DECK.md`, and `resume`
  prints `Next step: deck` where it printed `report`. `promote` needs a deck that passed `check`.
- `deck` refuses a study with a field only the operator can answer (the purpose, the audience, the origins of a theme and
  the others `adopt` asks for), naming each field, as `method` did before the long report.
- On a host without a lasting folder, the pack follows the deck's last `pdf`, and the deck's copy to send is offered with
  it (`report/DECK.md` step 9).
- `report/INSIGHTS.md`, the long report's guide to its findings, is removed.
- `pdf` prints the period's deck with or without `--deck`, which stays accepted. A date whose only document is a long report
  an earlier version wrote gets no page, PDF or copy to send: `pdf` exits 2 and names the deck to write.
- The commands `charts` and `method` are removed, with the long report's code: its sections, its check, its page and its
  charts. A theme's `footer`, which only the long report's page printed, is no longer read.
- `pdf` says when a theme's logo cannot be read and the deck carries Sentl's mark, as the long report's `pdf` did.
- `check` on a long report, `reports/<date>.md` or `.draft.md`, exits 2 and says that the deck is what gets checked.
  `check` on a deck or on a comparison of two snapshots works as before.
- On a host without a lasting folder, `pdf` prints the reminder to run `monitor.py pack` and to offer the pack and the
  deck's copy in `reports/share/` for download, once the deck prints. `check` printed it before.
- `examples/`, the sample long report and its charts, is removed.

## 0.7.2 (2026-11-10)

- The deck's `check` records the deck as `deck` in the entry of its date in `history/reports.json`, beside the report's
  `file`, where it used to write the deck's path over the report's. A report's `check` keeps the deck. An entry an earlier
  version left with the deck in `file` loses that `file` at the deck's next `check`.
- REPORT.md says how to redo the latest report of its date: copy it aside, run `period` and `method --force` with the same
  date, write the text again and run `check`. It lists what stays (the runs, the versions, the earlier reports, the deck's
  text) and what is written again (the period, the material, the report and its entry in `history/reports.json`).
- The deck's `check` refuses a slide whose text runs over its page, before any PDF: "slide 5 runs over its page by about
  3 lines of text: shorten the title, read or excerpts of reach slide 1, or the what of action 1". It lays each slide out
  with the deck's style sheet and Arial's widths (`fit.py`); the lists of questions are left out, since the code flows
  them. `pdf --deck` no longer runs that estimate, and its page count stays the final word.
- The slide estimate counts a fixed table cell's and a growing flex item's padding, breaks lines where Chrome breaks them
  (after a hyphen or a dash before a letter, around an em dash or an inline block), balances columns as Chrome does, and
  reads `line-height: normal`, percentages, `rem` and other units without stopping. On sixteen trial decks it lands within
  half a pixel of Chrome on every slide.
- A deck that passes `check` beside a report saved as a draft says it is recorded in the entry of its date, where it used
  to say "recorded as final": the report stays a draft, and `last-report.json` keeps saying so. The next deck finds it as
  the deck before, and a pack holds its text.

## 0.7.1 (2026-11-10)

- The engines that ran chromium and google-chrome with `--no-sandbox` are gone, so a browser prints only with its sandbox.
  Where a browser cannot start its sandbox ("No usable sandbox", as on hosts where AppArmor restricts unprivileged user
  namespaces), the next engine is tried, and when none prints, `pdf` and `pdf --deck` exit 1 naming the cause and what to
  install: Google Chrome from Google's package, or weasyprint. `doctor` prints which engine prints a test page here.
- A question whose criteria changed in a detection window is no longer lost from a run that can be placed. `ingest` settles
  it by the rubric and instructions the run's answers carry, when they are one version's, or by the project read saved in
  the inbox when the question was last edited (`updated_at`) before the run started. The run records it in
  `criteria_settled`; `period` settles runs on file the same way and names a question no run of the period keeps.
- A phone number or another code is matched on its digits, whatever separates them: "800 123 456" now counts "800123456"
  and "800-123-456".
- The deck's `check` refuses a count in a slide's text on as many answers as a row its chart draws, when the chart does not
  draw that count, and a question holding two facts. "un'altra azienda" is no longer read as one answer, and a quoted
  label such as «Lavora con noi» is no longer read as the writer speaking.
- The deck's labels say what they count: the cover's total names its two parts; a name close to the subject's says how many
  answers it has more or fewer; a site's count beside an action takes the base of the action's reason and names the row;
  a site named like the subject that the study does not own is labelled as another organisation; the method table says
  how many times each project ran in the period, beside its schedule.
- `method` writes every dimension heading at `###`, as REPORT.md asks, with several projects too. The figures file gives no
  sources line for the facts block, and `deck` prints the facts block's real number of questions.

## 0.7.0 (2026-11-09)

- `brief` builds a persona inventory beside the theme inventory. `seeds.json` may list `personas` (id, label, group, situation,
  decision, the questions each types and its search seeds) and `sources_to_watch` (regulators, consumer associations, the
  press: cited by the assistants, never asked as). `demand autocomplete` sends persona seeds as it sends theme seeds and
  records the suggestions under `personas` in `search-demand.json`; `demand summary` prints them and marks a persona with no
  suggestion as without search evidence. `brief.md` gains a persona table and a list of sources to watch.
- `design` copies the brief's personas into `study.json`. With an audience of `personas`, `stakeholders` or `mixed`, a
  question's `persona` is an id of that list, and `validate` refuses one that is not. `review` prints each persona with its
  situation, its search evidence and its questions; the report's dimensions section names each persona with its situation
  and its questions, and the questions section names who asks each question by label. DESIGN.md groups projects by the
  personas they serve. A study with no `personas` list keeps its free-text personas and validates as before. `validate`
  refuses a question's `suggestion` that `search-demand.json` records under no theme and no persona.
- `snapshot` asks who will read the report (`narrative.reader`) and the persona behind each question, and sends one seed per
  dimension to `demand autocomplete`; each question starts from the top suggestion and records it in `suggestion`. The
  report's questions section gives the suggestion beside each question. When the folder holds `seeds.json` and
  `search-demand.json` is missing or holds no suggestion, it says that Google's suggestions could not be collected; a
  snapshot made before this release says nothing about them. `validate` in snapshot mode refuses a question with no
  persona, a `suggestion` that `search-demand.json` does not record under the question's dimension, and a question with
  no `suggestion` when its dimension has suggestions there.
- `snapshot`, `setup`, `adopt` and `report` ran on Sentl on a test organization with 0.6.0: a snapshot, its run and report,
  then a project for the same subject, its run and the report on opencode and on Codex. The README's support table says so
  for opencode and Codex. Codex run with `codex exec` needs `--approve-for-me` and network access in its sandbox.
- The live test of `snapshot` reads how a snapshot was closed (`kept`, `archived` or `deleted`) instead of a pause.

## 0.6.0 (2026-11-07)

- `validate` refuses a question with neither judge instructions nor facts. Sentl refuses its save with `invalid_argument`,
  because it treats empty `additional_instructions` as missing, and the refusal used to come at the first write.
- A name counts in the answer's text, not in a link's address: a link keeps its label and loses its address, a link whose
  label is a domain or an address goes whole, and so do bare addresses. A domain written in a sentence stays a name. An answer
  whose only trace of the subject was a citation such as `[example.it](https://example.it/page)` counted as naming it. Periods
  built from now on record the rule as `names_counted_in`; periods on file are read as they are and not rebuilt, a deck drawn
  from one counts names as it did, and `period` tells the operator when it compares with one.
- The deck prints the actions in the writer's order and marks each as work on the subject's own pages or a request to a
  third party. It used to print the own pages first, which put the largest gap of one study, 0 answers of 18, third. `check`
  still requires one action on the subject's own pages.
- The sources slide is headed "How many answers cite each source" ("Quante risposte citano ogni fonte"), and a note under its
  table says that an answer can cite more than one kind of source when its columns overlap. A cell under a count of answers
  with nothing to count prints 0 instead of "none".

## 0.5.2 (2026-11-07)

- The deck playbook stops at two readers and two audits per session, however much the text changes after them, and the session
  ends on a deck that passes `check`. A deck that passed at minute 14 went on through five readers and five audits until the
  90-minute limit cut it inside a rewrite.

## 0.5.1 (2026-11-07)

- The deck playbook has the writer draft `found` and `actions` from the figures file alone and write one section per command. A
  deck written from zero on a three-project study failed twice with its text blank, holding everything back for one final write.
- `check` names the fields of a deck left to write.

## 0.5.0 (2026-11-07)

- A deck that follows a final deck is a second edition: one slide with each block's figure on both dates, on the questions the
  same assistants answered in both, and one with the earlier actions, their figure then and the same figure now. `check` refuses
  a stated cause, because the deck does not know whether the client acted. A pack carries the text of the final decks.
- The deck playbook has the writer keep `history/deck/<date>.notes.md` and fill the deck as soon as the actions stand, and `deck`
  prints the texts left and names the notes. A session the host compacted used to lose what it had read and start again.
- A refused count in a sentence naming an assistant says that its base is that assistant's answers alone, and the deck playbook
  asks the writer to name what a base counts.
- `compare <folder> <folder>` writes what changed between two snapshots of one subject that were not promoted: each dimension's
  score and presence on both sides, a change by the rule for a single earlier period, and the limit that two single runs are no
  trend. Questions are matched by id within a project and by text across two, and `check` reads the report.
- The skill reads Sentl's nine run statuses. `researching` and `judging` are open runs, followed at the next invocation; they
  used to stop `ingest` with exit 5. `failed` and `stalled` are final with no results: listed with Sentl's error, left out of the
  period, and counted by an unattended report.
- `ingest` reads `round` from each answer and matches by `question_id`, by text, then by `dimension_id` and text, so a renamed
  dimension keeps its answers. An answer with null ids and a text no version holds is listed as deleted in Sentl.
- `runs` without `--saved` prints the arguments of `list-runs-tool` for the report's window, reads a listing in pages and refuses
  one with runs missing, naming the page. A run the listing shows under the 90% floor costs no read.
- A saved error is refused with its code and message. `internal` is called once more, `not_found` stops and names the id,
  `invalid_argument` stops because the skill needs an update.

## 0.4.1 (2026-11-07)

- `check` on a deck reads every count in digits: "9 delle 12" and "9 of the 12" went unread, and so did any pair with no word
  for answers nearby, on three trial decks 40 of 73. Reports read the two new forms as well.
- A count beside a site, a page, an assistant or a competitor must be that name's. A count in the period's figures used to
  pass beside any name. A refusal prints the counts the name has.
- A site's count beside a page is refused, and a count beside a site needs its base. Where a grounding redirect hides the page,
  its count is a range.
- A site said to be cited most comes first, alone, among the sites the sentence speaks of, and a tie is refused. The title of
  the sources slide says it of any site it names as cited.
- A count of a site's or a page's stands in an action's reason and over a chart: no chart draws it.

## 0.4.0 (2026-11-06)

- The deck is rewritten for its reader, the client's marketing manager. It opens with what was done and a slide on what the
  report shows: the questions it answers, real questions as examples, how to read a figure. The next slide answers the same
  questions in the same order, and every evidence slide carries the question it belongs to. Every presence figure sits beside
  the competitors the same answers name, with the subject's position, and a competitor the question itself names does not
  count there. Labels are in the reader's words: favourable, neutral and unfavourable replace scores and means, a facts row
  states the fact with its source, one row per fact, and block, project and result-class names leave the slides. The actions
  table holds what to do and why. A slide can draw exactly the questions it speaks of, and a list of every question closes
  the deck. Schema `sentl-monitor/deck@2`: `opening`, `found.answers`, `actions[].why`, `slide.questions`.
- A question with recorded facts stays in its own block and shows in `facts` as well, so a topic's figure no longer leaves
  out its hardest question. Each count stands beside its bar, where a thin part cannot lose it. The opening says where the
  questions come from and how many answers a question gives, and the method says the assistants are asked with no account
  or history.
- `check` on a deck also refuses a figure in a read that its chart does not draw, the block's figure over a chart of part of
  the block, a title of more than two figures, a figure repeated on the first slides, a presence figure with no comparison, a
  subject among the first played down, words of the study, project names, a topic as the subject of a sentence, and an
  action that names no work. "None" and "all" pass beside the count that says so.
- Every count in the deck rests on one base: the answers the slide's block judges, the same on the cover, the cards, the
  charts and the method. The cover says how many questions went to which assistants, as whom, and how many answers were
  collected. The cards say what favourable means and that it is not measured on competitors.
- A name a few answers from the subject is said to be close on the chart: the next report can reverse the order.
- The facts slide shows the pages cited by the answers with an old figure and hardly ever by those with today's, by who wrote
  them: a site usually feeds both kinds of answer, so only a page says where an old figure comes from. An excerpt on a question
  about the subject says how its answer was rated. The sources slide shows every site an action names and the subject's most
  cited pages. An action on a third party prints how many answers on its slide cite that site, and its slide the page they cite
  most; the figures file lists the other pages cited most. The method table says the frequency is the planned one.
- `check` also refuses a description slide with no excerpt, a deck whose excerpts all come from one assistant on questions
  several answer, the first person for the subject, an action with no site or on a site no answer cites, a request to be
  listed on a site the answers already cite, an action's reason its own slide does not draw, an action telling the reader to
  edit a page they do not own or asking a third party to check, an action dictating a fact the study does not record, a site not
  cited on the questions of the action's slide or by fewer than five answers, or one in twenty, there, a deck whose actions all ask third
  parties, two slides of the same rows, a row or an excerpt of a question with fewer than three answers, a deck with unfavourable
  answers and no excerpt of one, a count in an opening question, and a title saying what people think. It also refuses an
  opening example with too few answers or standing on two cards, a doubt quoted from a favourable answer, an amount no excerpt
  of its slide shows and no fact records, a site said to overtake another, the third party cited most with no action and no
  reason, an action named by its number, and favourable answers described as those naming the subject.
- An action on a third party carries `pages`: the page the answers cite, opened, with what it shows. `check` refuses a page the
  answers do not cite and one listing fewer than two others, and the slide prints what the page lists or the wrong figure it
  shows. A page that does not open is one the reader checks. A correction carries the same record on the subject's own pages,
  and at least one page in it shows the wrong figure: an answer citing a page does not mean the page holds that figure. A site
  the answers already cite can be asked for a listing once its page has been read and leaves the subject out.
- The playbook ends with an audit: a fresh agent checks every sentence against the figures and the answers, and reports what is
  false, overstated or left out. It runs on its own on a deck that passes.
- `monitor.py page --url <address>` prints what a page's HTML holds, title, description, tooltips and closed answers included, with
  no script of the site running: a web tool leaves those out, and an action said a page lacked what it showed. The playbook reads
  pages with it, and looks for old versions of a page still online. `history/deck/D.audit.md` holds an audit run by another
  agent: the writer works from it instead of starting one. The facts slide says "only an old figure": the count leaves out
  the answers giving both.
- The sources slide and the figures file say, for each site cited on the questions without the name, how many of the answers citing
  it name the subject: a site with many answers and few naming the subject is where an action belongs. `check` also refuses an
  action whose reason rests on one answer and a judgement given to the people asking. The card of a block sharing questions with
  another says they are among those of the other columns.
- The actions on the subject's own pages come first and the slide says so: the order no longer rests on a weight the reader
  cannot see. The count beside an action says which slide's questions it covers.
- The facts slide and the figures file say how many of the answers with today's figure also give an old one. A finding of two
  cards is set in larger type. Slide 2 says what favourable, unfavourable and neutral mean: unfavourable also covers an answer
  that does not find what the question's criterion asks.
- The playbook keeps an action's claim in the shorter title, tells a site's count from a page's, and no longer lets a site's count
  clear a page that many answers cite and that leaves the subject out. A page putting affiliated products first stays an action,
  and the deck says so of it.
- A wrong figure's slide prints every figure a page shows, and a page's line names what it lists and then the subject it leaves out,
  which stays true when the subject is only a related link there.
- The playbook asks to look at the subject's site before an action, and ends with a reader's test: a fresh reader sees only
  the PDF and must understand the first four slides.

## 0.3.0 (2026-11-05)

- The `deck` route turns a period into one slide deck for whoever decides, the only thing a client needs to read:
  what was found, what to do, the evidence block by block, the sources, the method on the last slide. `monitor.py
  deck` places each question in a block by its type (reach, description, facts) and writes
  `history/deck/<date>.figures.md`, the figures with the answers taken out, and `reports/<date>.deck.json`, the text
  to fill. The code draws the cover, tiles, charts, tables, sources and method table from the period, so a figure
  or a layout cannot be written wrong. `monitor.py check` on `.deck.json` refuses a deck with no action, an action
  with no evidence slide, a figure missing from the period, an excerpt not verbatim, attributed to another question
  or assistant, or cut inside a sentence with no mark, and a text longer than its slide holds. `monitor.py pdf
  --deck` writes 16:9 pages and refuses a slide that runs over its page. `check` also refuses a claim of all or
  nothing in place of a count, a page address neither cited by an answer nor recorded as a fact's source, the word "correct" for answers carrying the current fact, a score band named in words, a slide with an action
  and no excerpt, and a title citing a figure its chart does not draw; a facts row shows how many answers scored 4
  or 5. A fact a later project records with other terms no longer counts as current: its question moves to the
  description block, the figures file names the later record, and `check` refuses its term.
- The material prints "Who wrote the sources" on every dimension whose answers cite a source, when the study lists
  its competitors' domains, and no longer only when a competitor's page is cited; and it counts the answers naming
  each competitor, by dimension and by question (`foils` in each cell of the period). A period built earlier is built
  again with `period`.

- The share copy of a report whose period is a single day is named with that day once, not `(day to day)`.

- The recap table of `setup` counts credits per 30-day cycle, as Sentl bills from 2026-10-29: one figure
  per project (daily 30 runs, weekly 4.3, monthly 1), no worst month. The playbooks no longer say judging
  adds credits: a run costs the researcher models' credits, as `estimate-run-tool` returns.

## 0.2.0 (2026-10-29)

- `monitor.py pdf` writes the report in Sentl's look by default (white page, orange #FF850D and #B85C00, text
  #2C2C31, Sentl's mark embedded, no network). A theme replaces it: `--theme <file>`, the `theme` key of
  `study.json`, `theme.json` or `theme.css` in the study folder or in `~/.config/sentl-monitor/`; a JSON
  theme sets `colors`, `font`, `font_url`, `logo` and `footer`, a CSS theme overrides the `--sl-*`
  variables. The copy in `reports/share/` is the themed page. README: "Make it yours", the connectors that
  move the files, and the MCP server named "Sentl MCP" at `https://app.sentl.ai/mcp`.
- `monitor.py pdf` also writes the copy to send, `reports/share/<Subject> + Sentl.ai - monitoring
  report (<start> to <end>).pdf` (the page as `.html` when no PDF engine is installed), and the
  `report` and `snapshot` routes and the pack step attach that file instead of `reports/<date>.pdf`.
  Characters a file system refuses in the subject become spaces.
- The skill follows Sentl's MCP of 2026-10-29. `SKILL.md` opens with a table of what the operator
  may want and the route for each, and no longer repeats the tools' parameters, roles or limits.
  `snapshot` creates a snapshot in Sentl (`create-snapshot-tool`: no project slot, no schedule, one
  round) and ends by keeping it, deleting it with `delete-snapshot-tool`, or following the subject
  with `brief` and `design`; `monitor.py close` records `closed_at` and `how` (`kept`, `archived`
  or `deleted`) and `--deleted` needs no saved project. `setup` stops on `project_limit_reached`,
  offers archiving a project the operator names, and gains a step to stop a project with
  `archive-project-tool`. Errors are shown with their code and message; only the internal server
  error is called once more. A run that ends `stalled` is not charged and is triggered once more
  on a go. `get-project-tool`'s `kind` and `archived` are read; `payload` refuses an archived
  project. `monitor.py pdf` writes a report as a print-ready page and as a PDF when an engine is
  installed.

- `setup` ends its estimate step with a recap table: a row per project with its dimensions and
  question counts, the models with their credits per answer, the rounds with their frequency, and the credits per month as a median month
  with the worst month in parentheses (daily 30 and 31 runs, weekly 4 and 5, monthly 1 and 1).
- `snapshot <subject>` runs a small study of a subject on Sentl once, in a folder of its own, and
  leaves no project running. The playbook designs four or five dimensions from the catalogue
  with one question each, creates one project paused with no schedule, shows `estimate-run-tool`
  in credits, starts one run only on the operator's go, writes a report in its own order (what
  was done, the dimensions, the questions, the scoring, the findings, and what a single run
  cannot show), then pauses the project and gives the operator the panel link to archive it,
  since Sentl's MCP cannot archive a project. `validate`, `review`, `payload`, `bind`, `period`,
  `method` and `check` have a snapshot mode: `validate` refuses other than four or five
  dimensions, a dimension with other than one question, an unknown catalogue id, rounds above
  one and a schedule; `check` refuses a changes section and a figure for the whole project.
  `monitor.py resume` names the step a folder is at, from its files and the run listing, and
  `monitor.py close` records `closed` with `archive: operator` in `sentl.json`.
- `report` runs unattended when a scheduler starts it. `monitor.py pending` reads the run
  listings the assistant saved and records `nothing_new` when no completed run is new, so two
  invocations on the same runs write one report. `period` records `below_floor` when no run
  has 90% of its answers judged. `check --unattended` keeps a report that fails as
  `reports/<date>.draft.md`, counted as the previous report. `history/last-report.json` holds
  the outcome of the latest invocation: `written`, `draft`, `nothing_new` or `below_floor`. The
  README gives two recipes: a local scheduler starting a headless assistant with an API token,
  and a cloud scheduled agent whose study folder is a private repository.
- `setup` creates the study's projects in Sentl, paused, and saves their questions without
  cutting the link between a question and its past results. `monitor.py payload` prints the
  arguments of `create-project-tool`, `update-project-settings-tool` and
  `save-project-questions-tool` from `study.json`, every id taken from `sentl.json`; a new
  question or dimension is sent without an id, a dropped dimension is sent archived, a text that
  differs from Sentl's only by quotes or spacing is sent as Sentl has it, and `delete_missing`
  is never set. It refuses while a completed run has not been ingested (a run recorded as
  unavailable does not block) and when the project in Sentl differs from its latest recorded
  version. `bind` records the ids and a `setup` version from a saved `get-project-tool`
  response, and refuses a saved project that lacks a text of the latest run or does not hold
  `study.json`. The playbook asks for the operator's go before every write, dry run included,
  and starts a run or a schedule only after `estimate-run-tool`.
- `design` turns the approved themes into a study: dimensions taken from a catalogue
  (`design/catalogue.md`, with question patterns, rubric anchors, the facts each dimension needs
  and the stance and fidelity axes), projects, who asks, questions with 1-5 rubrics and a
  narrative. `monitor.py validate` refuses a study that breaks Sentl's field limits or the design
  rules (a dimension fed by no theme, an alias in a question marked as naming no brand, a
  dimension leaning one way in search without a question of the opposite framing, a malformed
  pair, duplicate keys or texts, a model Sentl no longer offers) and warns about the rest.
  `review` writes `study-review.md` with the narrative, the theme inventory, every question and
  rubric and a credit estimate from the models' tariffs. `revise` records each changed
  question as reworded (same key), new intent (new key, old key retired) or criteria.
- `brief <subject>` lists the themes to monitor with the origin of each, collects how people
  search for them and writes `brief.md`. `monitor.py demand` sends each seed query, as typed and
  with each question stem, to Google's suggestions (the skill's only network call; exit 1 lists
  the prefixes that failed), merges search volumes that a keyword-data server returned or that an
  export file holds, classes every keyword as subject, foil, component or generic, and prints
  each theme's summary. Volumes are stated for each class and never added across classes.
- The report's themes section gives each theme's distinct Google suggestions and, when a volume
  source was used, its monthly searches for each class; without one it says what the counts measure.
- `import` writes the project, the run listing and the runs of Sentl's run export into the
  study folder; `download` fetches the export's link first. The link is fetched with no
  credential, only over https from Sentl's own hosts, and a file over 64 MB is refused. Exit 7
  means the link does not answer.
- `ingest --pages` joins the pages of one run, each checked by its `content_sha256` (RFC 8785).
- A response that carries `question_id` is matched to its question by id; one without it, by text.

## 0.1.0 (2026-10-19)

The first release. It reports on Sentl projects that already exist; the routes that design a
study and create projects in Sentl are planned (README, "Planned").

- `adopt <project>` takes an existing Sentl project into a study folder and asks for what Sentl
  does not hold: the research question and purpose, who asks, the subject and its competitors
  with their websites, the facts to track with their current and outdated values, the market,
  the report's language, the report cadence and where each theme came from. It only reads from
  Sentl.
- `report` writes a dated report on the runs of the last week or month: how the study was built,
  a summary, what the assistants say per dimension with verbatim excerpts and the cited domains,
  and what changed since the previous period. It only reads from Sentl and spends no credits.
- The first report compares with up to four earlier periods rebuilt from the project's runs, or,
  on a project younger than one period whose runs span at least 14 days, the second half of its
  period with the first.
- Each figure comes with what explains it: whether the answers state a fact as it is now or as
  it was, the pages cited with each, how many of the answers are independent (the rounds of a run
  that cite the same pages count as one), movements inside a period and the day they started, the
  subject's presence run by run, answers that found no evidence, and whether the cited pages are
  the subject's own, a competitor's or a third party's.
- Questions edited in the Sentl web panel are detected; a reworded question keeps its
  comparison, and a question that now asks something else starts a new one.
- `monitor.py check` refuses a report whose quotes are not verbatim, whose figures are not the
  period's, whose sections are out of order, or which shows an internal id, a file name or a
  credit figure.
- `monitor.py charts` writes a report's figures as chart tables for a deck in
  [md2](https://github.com/GuidanceStudio/md2), which turns Markdown into HTML presentations.
- `monitor.py doctor` checks Python and the study folder; `monitor.py --version` prints the
  version.
- `monitor.py pack` and `unpack` carry a study between conversations on a host that deletes its
  files when the conversation ends.
- Reports in English or Italian; Linux, macOS and Windows through WSL.
- Install as a Claude Code plugin, with `install.sh` for Claude Code, Codex and opencode, or as a
  zip for claude.ai and ChatGPT. Tested in Claude Code only. On claude.ai, ChatGPT and Codex the
  skill installs, but a report needs Sentl's run export, which is not available yet.
- A sample report on a fictional brand, in `examples/`.
