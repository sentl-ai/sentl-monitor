# deck

Turns one period of monitoring into one short slide deck for the person who decides what a brand, an
organisation or a category does about it. The deck is the only thing the reader receives: no attachment and no
second file. Reads only: no Sentl write, no credit spent.

`<skill>` is this skill's directory, `$S` the study folder, `D` the period's date (`YYYY-MM-DD`). Run every command
with `--study "$S"`. Exit 5 or 6 from any command: stop as `report/REPORT.md` says.

## The reader

The marketing manager of the company the deck is about. They know their market, their products and their competitors,
and that the company monitors what AI assistants say about it; they have never seen the questions, the ratings or the
project names. They have five minutes: the first four slides must let them tell their boss what was done, what was found
and what to do. Read each sentence to that manager out loud: if they would answer "what questions?", "what do you mean?"
or "so what?", rewrite it.

## What the code does and what you write

The code places each question in a block, chooses the slides and draws every figure, chart, table and label. You write
only the text in `reports/D.deck.json`, never HTML; a figure that looks wrong goes to the operator. A block appears only
if it has questions, and a category or a method as subject leaves `reach` empty.

| Block | The manager's question | A question belongs here when | The block's figure |
|---|---|---|---|
| `reach` | Do people who ask without naming the subject find it? | it names no subject | named in x answers of y, beside the competitors the same answers name |
| `description` | What do people who ask about the subject hear? | every other question | favourable answers, x of y |
| `facts` | Are the subject's facts right? | it has recorded facts, and stays in its own block too | answers stating today's figure, x of y; "the figure" when no fact holds an outdated term |

The code draws the slides in this order, and you cannot add, drop or reorder one: the cover, **what this report shows**,
**In short** (the summary), **what changed** (one slide per project whose bucket before shares answers with this one; for
a project sharing none the opening says why), the evidence block by block (one to three slides each, four above eight
topics), the sources, **the actions proposed** the last time (when a final deck comes before), the suggested actions, and
the appendix: the method and the questions. `check` refuses what breaks a rule the code can read (a figure, a count or
its base, a label, a trend or ranking word, a cause, a length, a word of the study, an address, an excerpt) and says what
to change. This playbook holds what `check` cannot judge.

## 1. Preflight

**Keep your work on file.** A long session gets compacted, and one near its limit can stop with nothing written:

1. Write a first draft early: run `deck`, read the figures file once, and write `found` and `actions` into
   `reports/D.deck.json` before you open an answer or a page.
2. Write one section per command: `opening`, `found`, `actions`, each block, `sources`, `method`.
3. Keep `history/deck/D.notes.md`: after each step, what you found, each page you read and what it holds, each action and
   why. When the file exists as you start, you are resuming: read it and `reports/D.deck.json` first, and go on from where
   the notes stop.
4. Leave the skill's code alone: write, run `check`, fix. `deck` prints how many texts are left, and `check` names them.

```bash
python3 <skill>/scripts/monitor.py doctor --study "$S"
```

When `doctor` reports a web sandbox and this conversation has not unpacked the study yet, the host has no lasting
folder: unpack the study's pack before any other command, as `report/REPORT.md` step 1 says.

```bash
python3 <skill>/scripts/monitor.py unpack --study "$S" <pack>
```

No file in `history/periods/` for the runs of the period: follow `report/REPORT.md`, which builds the period and comes
back here in its step 7. A period built by an earlier version of the skill: `deck` says so; run `period` again
with the same date and `--models inbox/models.json`.

## 2. Place the questions

```bash
python3 <skill>/scripts/monitor.py deck --study "$S" --date D
```

It writes `history/deck/D.figures.md`, which you read whole, and, the first time, `reports/D.deck.json`, the text you
fill; run again, it keeps what is written. `history/material/D.md` holds every answer: search it, never read it whole.
Three settings of `reports/D.deck.json` are yours, and `deck` runs again after you change one:

- `same_audience`: `true` when the projects address the same people in the same market (`narrative.audience`), the usual
  case: the reader sees one figure per block. `false` when the study splits its projects by audience or market, since
  audiences and markets are never added up.
- `by_market`: `true` when the topics of `reach` are different markets, such as two home cities and a customer segment:
  the first slide of presence then gives one position per topic.
- `moved`: `{"<question key>": "description"}` for a question that names no subject and scores a position in a debate
  rather than whether the subject is found. Move nothing else.

## 3. Find the results

Start from the comparison the figures file gives for `reach`: the answers naming the subject beside those naming each
competitor, and its position among the names monitored. **A figure alone says nothing: 72 of 120 is weak or strong only
against what the others get.** Second of ten is doing well, eighth of eleven is far behind: say so.

**A provisional bucket ranks nothing.** When a project's bucket holds 3 runs or fewer, the figures file says so: one
answer more or less reorders its questions, assistants and competitors. The deck gives no position there and lists the
competitors in the study's order. Give each figure in the order of the questions, placing no name above another.

Then read in `material` every answer rated unfavourable on a question naming the subject, then the answers behind the
lowest and the most surprising figures. Look at what those answers describe and at the domains they cite: an answer about
a company with a similar name is `confused`, whatever its rating. Give each result one class:

| `class` | What the answers do | What to do, in general |
|---|---|---|
| `not_named` | The subject is absent from a question about its field | Get listed on the comparison pages the models use, or publish a page that answers the question |
| `named_by_name_only` | Described well by name, absent from the matching open question | Put the case on the category pages the models use |
| `passed_over` | Named, and a competitor is chosen over it | State the grounds of the comparison in public, with facts |
| `no_information` | The answer says it found no details on the subject | Publish the missing details where they can be read |
| `named_with_warning` | The answer raises a doubt or advises against | Correct the subject's own pages, ask the owners of the others to update theirs |
| `wrong_fact` | The answer contradicts a fact recorded in `study.json`, or names the subject only by a former name | Put the current figure and its date on the subject's page, ask the publishers the models use to update theirs |
| `confused` | The answer describes someone else | Make the identity clear on the subject's own pages; ask for a correction only on a page that mixes the two |
| `holds` | The answers are favourable and correct | Keep it: one line in the block, no action |

`passed_over` needs answers that actually choose: one saying the choice depends on the need splits it, on what it says,
and "a competitor at first, the subject once volumes grow" is written as such. A count of unfavourable answers means what
the question's rubric says for those scores: read it before naming it. A page on the subject's own domains is the
subject's, whatever the answer calls it; `confused` is what the answer attributes to someone else.

## 4. Choose the actions

**Open every third-party page before you ask it for anything.** An action naming a third party carries `pages`, one record
per site, written after reading with `monitor.py page` the page the answers cite. Write what the page says of itself: "puts
affiliated products first", never "sells its places". A listing may be a commercial deal and a directory may rank who pays:
say it in the action, or choose another page. Search the site for the subject before you say it is missing. A sheet the
site invites its publisher to claim is the reader's to claim and correct: say that, never "ask them to add it".

```json
"pages": [{"url": "guide.example/best-oat-drinks", "shows": ["Avoria", "Oatfield", "Campo Avena"]}]
```

`shows` is a list of names, one string each, never a sentence: `check` refuses a string. It holds what you read there,
never what the answers say: the providers the page lists, or, on a `wrong_fact`, the wrong figure as the page writes it. The slide prints it beside the action. A seller's own catalogue lists nobody else:
asking it earns a laugh. A page that will not open has `"shows": []`, and its action starts with what the reader checks.
A `wrong_fact` action holds at least one page showing the wrong figure, since an answer citing a page does not mean the page
holds it: open the pages the answers with the old figure cite until one shows it, and when none does, leave the action out
and say on the facts slide that the pages opened no longer show it. A page still carrying a former name of the subject
(`subject.former`) can take a `wrong_fact` action, with `shows` holding the former name as the page writes it.

Write three to five actions; fewer when the evidence slides allow fewer, since each needs an evidence slide of its own.
A wrong fact or a confusion comes first, then the largest gaps, where the subject is absent or a competitor is chosen,
then what is missing on topics mostly favourable: "0 of 18" before "12 of 18 favourable". Within that, rank by how many
answers and how much of the reader's purpose (`narrative.purpose`, each project's `decision`) they touch, and break ties
on search volumes when `themes` or `search-demand.json` carry them. Choose the first action, then write `found.title`
about the finding it answers. The summary prints its `what` before the evidence: write it so it reads alone. At least one
action acts on the subject's own pages, the only ones the reader controls: look for it in what the answers about the
subject lack, such as a price given in different versions or a doubt the site leaves open, in the neutral and
unfavourable answers of the description block even when its figure looks good.

An action rests on at least three answers, from more than one assistant or question; `wrong_fact` and `confused` on two,
from one assistant too, since an error can be checked on a page and a view cannot. A result resting on fewer goes in the
notes to the operator. Each action has `class`, the result it answers; `what`, what to write and on which page, naming the
pages or domains the answers cite ("strengthen" or "optimise" name no work); `why`, one sentence on what the assistants do
today and why this action bears on it, with the figure it starts from and, for a third party, why that site ("the site
cited most on these questions, by 25 answers"); `read_next`, the figure the next report reads, with its value today; and
`block`, the block whose slide holds the evidence, whose `action` is set to the action's number.

**Look at the subject's site first**, since the manager's answer to "publish a page on X" is "we already have one". Read
the pages the answers cite and the page closest to the action with `monitor.py page --url <address>`, which prints the
tooltips and closed answers a web tool leaves out. Complete what exists, naming the page and what is missing; text only
in a tooltip moves into the page's text. An old landing page or a stale title is the subject's to fix, and often where an
old price comes from. A page you cannot open gets what it must say, without claiming it is missing. When open questions
do not name the subject, its own site is rarely the gap: aim at the comparison articles and directories cited there.

**Which sites.** The subject's own pages, and third parties that list or compare others: comparison sites, directories,
review sites, the press. Read what each domain is before naming it, and start from those cited most on the action's
questions, passing over a top one only for being another seller or an authority. Any seller in the field is a site to
read, never one to act on; a public authority's goes in the notes to the operator. Choose a site of the subject's market,
even one cited less. Name the page; what it covers is what its address or title says.

**What an action asks.** What to publish, stating as fact only what `study.json` records: "say what happens to the funds
if the company closes", never the answer. Say what a page lacks, never that it "only says" something; assign no
department and promise no outcome. Ask a third party to correct only a page shown saying something false about the
subject. On a page you could not open the reader checks: "check whether guide.example lists Avenello among the oat
drinks, and ask to add it". A reason comes from the figures or `narrative.purpose`, never from what buyers think.

**An old figure has a source the deck can show**: the pages the answers with the old figure cite and those with today's
hardly ever do, which the facts slide draws. Rest the action on them, the subject's own first, once opened; one you could
not open is to check: "check the price on guide.example/compare/a-vs-b, cited by 23 of the 99 answers with the old figure
and hardly ever by those with today's". Competitors' pages among them stay on the facts slide. Answers citing an official
register or the subject's own page against a recorded fact, and a fact's `conflicts`, go in the notes to the operator.
Give a namesake's count where it bears on the finding ("8 of the 40 answers on jobs describe Avenello Arredi, a furniture
maker in Borgoverde"), never as a flaw of the measure.

## 5. Write the text

| Field | What it holds |
|---|---|
| `opening.who` | Who asks, as the cover's sentence needs it: "as {who} would ask them". Plain and short: "parents of small children and nutritionists" |
| `opening.questions.<block>` | The question this block answers, in the manager's words, about their own market. It ends with "?", has a subject of its own ("People looking for an oat drink without naming Avenello: which names do they find?") and never says "block", "presence" or "description". It holds no count: the summary draws it |
| `opening.examples.<block>` | The key of one real question of the block, the one the manager would recognise at once, among those the deck shows |
| `found.title` | The single most important finding, as a full sentence the manager could repeat to their boss: "Avenello is eighth of the eleven names monitored when people ask without naming it, and most answers about it by name are favourable". It says who asks in words: "without the name" means nothing yet |
| `found.block` | The block `found.title` is about: `reach`, `description` or `facts`. The first action is of that block |
| `found.answers.<block>` | One sentence answering that block's question, saying what lies behind the figure the summary draws beside it. The `reach` one names who stands ahead and, on a bucket that is not provisional, the subject's position in words ("eighth of eleven"), in each market with `by_market`: the reader must be able to say whether it is good or bad. Names the chart marks as level are "level with", never "ahead of" |
| `actions_title` | What to do first and why, as a full sentence with a verb of doing. It starts from the first row the slide prints, the subject's own pages when an action is on them, and never announces the list. A subject with an entry on a site and missing from one of its lists is never "got onto" that site |
| `blocks.<block>` | One slide per finding, and one slide showing the topics of the block. Put together only what one title can say |
| `slide.title` | What this slide found, in the manager's words |
| `slide.observed`, `slide.trend`, `slide.explanation` | The slide's finding (**Findings**, below). A slide with an action says, here or in the title, the result the action rests on. Never write that what the slide shows has no action: why goes in the notes to the operator |
| `slide.dimensions` | The topics this slide draws; empty draws them all. Across a block's slides every topic is drawn |
| `slide.questions`, `slide.rows` | The keys of the questions this slide draws, whenever the text cites a question's figure: a slide about one finding draws that finding. `rows` is `dimensions`, or `questions` for one row per question |
| `slide.excerpts` | At most two, each `{"text", "question", "assistant"}`; a slide drawing one row holds up to three, each from a different assistant. A slide with an action shows what the action rests on, in the assistant's words |
| `slide.action` | The number of the action this slide supports, or `null` |
| `sources.title`, `sources.read` | Which sites the assistants read for what, in a full sentence. Say what a site publishes or leaves out only if you opened the pages the answers cite on it, each of them: one page says nothing of the others. A site with many answers and few naming the subject, which the slide prints beside a site an action names, is where to look for an action. Give counts rather than saying one site overtakes another. Why a site has no action goes in the notes to the operator |
| `method.limits` | Only a limit that changes what the reader may conclude, such as a question type not measured |
| `method.ask` | Two or three questions the reader can put to Claude or ChatGPT through Sentl's connector about these results |

**Findings.** Each evidence slide and each slide of what changed holds one finding, printed as one or two sentences:
`observed`, what the answers do, with the figures the slide draws; `trend`, the label the figures file gives the figure
`observed` names (changed, stable, cannot tell, provisional; for an evidence slide, a topic it draws), or empty, which the
slide does not print; and `explanation`, empty or which of the sites listed under the project entered or left the
sources. A word saying a figure rose, fell, improved or worsened needs the trend changed: give a stable figure as held,
and any other with both figures, no direction and the words of its label (**The second edition**, below). A site cited
more causes nothing the reader can check: name it and say no more. Name a site only when the reader can tell from its
name what it publishes, such as a newspaper, a review site or a competitor's shop; a subdomain or an address the reader
does not know tells them nothing, and the explanation stays empty. A `deck.json` written before these fields holds `read`, which renders as it stands and `deck` moves into
`observed`.

**Voice.** The deck is written about the subject by whoever prepared it. Name the subject: never "we", "us" or "our" for
it. In Italian keep one gender for the subject in every sentence: "Avenello lo trova" and "la citano" in one deck read as
two companies.

**Words.** The manager's words, never the study's. Each column shows what to write instead:

| Never | Instead |
|---|---|
| block, dimension, project, Discovery, category questions | who asks and what about: "people looking for an oat drink without naming a brand" |
| score, rating 4 or 5, band, mean | favourable, neutral, unfavourable |
| current fact, outdated fact | today's price, the old price, the fact itself: «2,10 €» |
| "the platform names it in 0 of 18" (a topic as subject) | "none of the 18 answers on platforms names it" |
| "the figure reaches 35 of 75" | what the answers do: "35 of the 75 answers on the app are favourable" |
| "the verdict of those asking about X" | "102 of the 127 answers to questions on X are favourable": people ask, the answers judge |
| "second of the ten names the assistants cite", "second of ten providers" | "second of the ten names monitored": the assistants cite others too |
| "answers naming X", of the favourable figure | "answers to questions on X": other answers name it too |

A topic name is a label in the chart; in a sentence, say what people ask about, and in a title use the chart's word for a
row. "Questions" means what a person would type. The reader calls this document a report: never write "deck".

**Length.** A slide says each thing once: one fact per sentence, and never a figure its chart already draws. Over a
ceiling, cut the longest texts `check` names first, then an excerpt to the clause that shows the finding.

**Titles.** Plain declarative sentences with a subject and a verb, saying what was found in the manager's words: "People
looking for an oat drink find Avoria and Oatfield long before Avenello", not "Avenello appears in 14 answers of 90". A
title stays true beside its own figure and for every row its slide draws, or names the rows it speaks of. It claims no
more than its evidence: "preferred" only for answers that choose, "behind" only where each comparison goes that way, and
what assistants reply, never what people think. A comparison stays on one question or topic. On a slide of some
questions it speaks of those, and it does not repeat the summary's title. No slogans, rhetorical questions, metaphors or
contrast built for effect: delete any sentence that loses no information when removed.

**Figures.** Cite the figures of `history/deck/D.figures.md` as they stand, each with what it counts: a topic's figure
carries the topic, a question's the question. Write "x of y", and "none of the 18 answers" or "all 9 answers" at 0 or y.
A figure per assistant only when the difference between assistants is the finding. Answers stating today's figure can get
the rest wrong: never call them correct. The old-figure count holds the answers with an old figure alone: write "only the
old £21", and say how many of today's stand beside an old one, per question or for the whole slide ("122 of 273"). A price or term from `facts` goes in «».

**Excerpts.** A slide saying the answers are favourable shows a favourable answer, and across the deck the excerpts show
what holds as well as what does not: five against the subject beside a favourable headline read as bias. Draw the question
with the most unfavourable answers as a row of its own, with one of them; quote a doubt from a neutral or unfavourable
answer. Show more than one assistant wherever more than one answers. Copy verbatim from `material`, at most 30 words, with
`[…]` where you cut, keeping a condition or a comparison whole ("if", "while", "but"): read the sentences around it
first. Pick the excerpt that shows the finding at a glance: on a `reach` slide, what the assistant recommends instead.

**A fact keeps the name `study.json` gives it**, since a word added to it is the first thing the reader catches: an
"issuer" does not become a "bank", nor a "plan" a "subscription".

**Framing.** Neutral. A sentence about a set holds for the whole set: if one comparison of three goes well, write two of
three and name the third. Count the answers of a question before saying what they do: "the answers say" stands for most,
"some answers" for fewer. What the answers say about the subject stays theirs unless `study.json` records it: "some
answers say the price list is not published". Call a fact wrong only against `study.json`; otherwise say the answers
diverge. A competitor being preferred is a result, not an error. Never mention the model that rates the answers, ids,
credits, readings or how the deck was built, apart from the runs a slide of what changed names. Write in the study's `report_language`. An answer whose rating and fact
disagree counts by its fact, and goes in the notes to the operator.

### The second edition

For each project whose bucket before shares answers with this one, `deck` adds `changed.<project key>` to fill, and the
figures file gives each figure with its label, each bucket's runs (`runs compared`), each assistant's counts in both
buckets and the sites that entered or left the sources. Fill `title`, what the table shows, and the finding
(**Findings**, above).

The title names a figure and says in words what the comparison shows for it, by that figure's label: changed, with its
direction ("rose", "fell"); stable ("held"); cannot tell; provisional. Two figures alone leave the reader unable to tell
whether anything happened, and `check` refuses them. For provisional and cannot tell, the title or `observed` gives the
reason the reader needs: the runs of the bucket that holds too few ("Avenello: 51% favourable in October, 49% in
November, a gap one October run cannot confirm"; "Avenello: favorevoli 51% a ottobre e 49% a novembre, con una sola
rilevazione a ottobre non si può dire"; "the two months cannot be compared yet"; "i due mesi non si possono ancora
confrontare"), or a gap too small for how much the runs differ from each other. Never say why a
figure moved: the deck does not know what the client or a site did.

When a deck that passed `check` comes before this one, `deck` adds `earlier`: `actions_title`, what the figures of the
earlier actions show, as a sentence; and `now`, one text per earlier action, in their order, of at most 70 characters:
the figure its `read_next` named, on this period, saying what it counts. The deck does not know whether the client acted:
write no cause. A snapshot's deck has no second edition.

## 6. Reread, check and render

First go through every sentence that says what the answers do: count in `material` the answers that do it, and keep it
only if the count supports it. For a choice, find the sentence of each answer that makes it: "it depends" is no choice,
and a name in a list of candidates is no preference. Take out a sentence that tells the reader nothing about the results.

```bash
python3 <skill>/scripts/monitor.py check --study "$S" reports/D.deck.json
python3 <skill>/scripts/monitor.py pdf --study "$S" --date D
```

Fix the text `check` names and run it again until it passes, never by changing a figure the code draws. When it says the
summary's figures run over the page by themselves, report it to the operator and leave the texts. A count beside a
name must be that name's: take one of the counts the refusal prints that fits the sentence, never a rewording that slips
past it. A site's count is not its page's: "guide.example is cited by 9 of the 12, and its list by 3 of them". After the
site said to be cited most, "by 25 answers" is that site's count on the answers the sentence speaks of. Name what a base
counts: "19 of the 141 answers to the questions on prices".

`pdf` refuses a deck that fails `check` or a slide that runs over its page, and writes `reports/D.deck.pdf` and the copy to
send, in `reports/share/`. Where no browser sandbox can start, it exits 1 and says what to install. On a host without a
lasting folder, the pack comes after the last `pdf` (step 9).

## 7. The reader's test

`check` knows whether a sentence is allowed, never whether it is understood, and you cannot judge what you wrote. Give the
deck to a reader who has seen nothing: a fresh agent if the host can start one, with only the text of the PDF
(`pdftotext -layout reports/D.deck.pdf -`) and this brief.

> You are the marketing manager of the company named in this document. You know your market and your competitors. You know
> your company monitors what AI assistants say about it, and nothing else. You have five minutes. Reading only slides 1 to
> 4, answer in your own words: What was done, and by whom? What do the numbers count? What is the main result, and is it good
> or bad, compared with whom? What should you do first, and why? Then read the rest and quote every sentence you had to read
> twice, every number or label you cannot explain, and every chart that does not show what its title says. Do not be polite.

The deck passes when the four answers are right and nothing is quoted on slides 1 to 4. Rewrite what fails, render
again, and give the new text to a new reader. Two readers in the whole session are enough, however much the text changes
after them: tell the operator what the second one still quotes. With no way to start a fresh agent, answer the brief
yourself slide by slide, and tell the operator the test was not independent.

## 8. The audit

The reader tells you what is not understood, never what is false. Give the deck to a second fresh agent, or, with no way to
start one, audit it yourself and tell the operator the audit was not independent. Its brief:

> You audit a client deck against its data, and change nothing. Read `reports/D.deck.json`, the figures file and
> `study.json` in full, and search the answers in `history/material/D.md` with grep. `check` has held every count in digits
> beside a name to that name: spend your time on what each sentence claims from its count, on counts written in words, and
> on counts of a word or a fact in the answers. A sentence that generalises holds on every row and question it covers: go
> through them and name any it leaves out. A comparison holds on both names' counts; "chosen" needs answers that choose; an
> excerpt says what the sentence beside it claims. An action rests on three answers or more and asks for nothing its page
> already has: open the subject's pages it names, and every third party (a paid directory, a site foreign to the market or
> one no answer drew on is no place to send the reader). When the main result is an absence and no action touches the pages
> read on those questions, report it, with the sites that list providers. A sentence on what a site holds needs every page
> the answers cite on it read with `monitor.py page`; a site's count clears no page of it. Two totals under one word need
> what each counts; a term from an old document, its date; an absence from a site, a search for the entry there. A tie is
> no "most". Report two problems joined as if one caused the other. Then search the answers for what the deck leaves out:
> a wrong fact, a confusion with another company, a doubt several assistants repeat. Report only what is false, overstated
> or left out, with the field, the exact words and the real count. No praise and no rewrites.

`history/deck/D.audit.md`, when it exists, is this report from an agent the operator ran: work from it. Check each point
against the answers and the pages, and rewrite every sentence that does not hold. A wrong fact or a confusion left out
becomes an action when it rests on the answers; a biggest gap with no action gets one, or its slide says why none holds.
Then run `check` and `pdf` again, keeping what the audit does not report.

Two audits in the whole session are enough: every new agent finds something else to report, so the rounds never end.
Give the second one the deck as the first one's corrections left it, and tell the operator what it reports and you could
not settle.

The session ends on a deck that passes: `check` and `pdf` are its last commands, with no change to the text after them.

## 9. Tell the operator

On a host without a lasting folder (SKILL.md), after the last `pdf`, write the pack:

```bash
python3 <skill>/scripts/monitor.py pack --study "$S" --out <folder the host offers for download>
```

Copy the deck's copy to send, in `reports/share/`, to the same folder and offer both for download. Tell the user to keep
the deck and the new pack and, when the host has Projects, to put the pack in the Project's files in place of the
previous one: the next conversation reads it from there.

In the chat, never in the deck: where the copy to send is, why a result shown has no action, the choices open to doubt,
anything in the data that looks wrong, what you could not check on the subject's site, what the reader's test and the last
audit left open, the results left out for resting on too few answers, and the foils `deck` names as having no domains (the
sources slide then draws no column of competitors' pages). After `report`, add what `report/REPORT.md` step 8 lists. The
operator sends the deck: never send it yourself.
