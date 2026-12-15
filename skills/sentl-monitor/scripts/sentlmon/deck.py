"""`deck`: one period as one short slide deck for the marketing manager of the company it is about.

The manager knows the market and the competitors, and has never seen the questions, the ratings or the project names.
So the deck says what it shows before any figure, sets each figure beside what it compares with, and writes every label
in the manager's words. The code places each question in a block by its type and draws every tile, chart and table from
the period; the writer fills only the text of `reports/<date>.deck.json`, which `check` reads against the period
(ARCHITECTURE.md §The deck). The page holds no script and no network reference.
"""

import html
import json
import math
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

from . import fit
from . import labels
from . import pdf as report_pdf
from . import theme as sentl_theme
from .adopt import missing_answers
from .check import (COUNT, DECIMAL, ELLIPSIS, OTHER_UNIT, PERCENT, QUOTED, _allowed, _figures, _pieces, _plain, _quoted_in, _ratio, _shown, _stops_matching, _unquote,
                    leaks)
from .common import (MONTHS, REDIRECT_HOSTS, Refused, Study, first_mention, fmt_date, fmt_decimal, fmt_percent, fold,
                     is_owned, load_json, match_key, measured, parse_time, passed_deck, require_language,
                     round_half_up, snapshot_parts, span, theme_dimensions, write_json, write_text)
from .i18n import DECK, fill, join
from .facts import held
from .insights import TOP_SOURCES, classify, fact_terms, tight
from .insights import page_of as cited_page
from .period import METRICS, Reader, _answers_to, _authors, _pooled_ids, _runs_of
from .replace import applied, changed_since

SCHEMA = "sentl-monitor/deck@2"
BLOCKS = ("reach", "description", "facts")
CLASSES = ("not_named", "named_by_name_only", "passed_over", "no_information", "named_with_warning", "wrong_fact",
           "confused", "holds")
TODO = "[[...]]"
MAX_ACTIONS, MAX_SLIDES, MAX_BLOCK_SLIDES, MAX_EXCERPTS, MAX_EXAMPLES, MAX_ROWS, MAX_WORDS = 5, 12, 3, 2, 1, 8, 30
MANY_TOPICS = 8  # above this many topics a block may hold one more slide, which the deck's ceiling adds
# A slide drawing one row has room under it for an answer of each assistant, three at most.
MAX_ONE_ROW_EXCERPTS = 3
# Figures a sentence holds before it stops being read, and how often the first slides may repeat one.
MAX_TITLE_FIGURES, MAX_READ_FIGURES, MAX_REPEATS = 2, 3, 2
# The list of questions: lines a column holds, and the characters of one line.
COLUMN_LINES, TIGHT_LINES, LINE_CHARS = 27, 31, 80
READ_LINE = 19 * 1.35  # one line of a slide's read, in px: .read in STYLE
# The pages a facts row shows behind the old term, per kind of author, and what makes a page one of them: answers with the
# old term cite it this many times as often as those with today's, and at least this many answers do.
SITES_SHOWN = 3
PAGE_NAMES = 4
TELLING_RATIO = 4
TELLING_ANSWERS = 3
CLOSE_SHARE = 0.02
MIN_ANSWERS = 3
FEW_ANSWERS = 6  # below this many answers a question, one answer more or less reverses any order of names
MIN_SITE_SHARE = 0.05
MIN_SITE_ANSWERS = 5
THIRD_PAGES = 12
# The characters each text may hold for its slide to stay on one page.
LIMITS = {"title": 125, "answer": 170, "read": 210, "what": 175, "why": 175, "read_next": 70, "limit": 170, "ask": 120,
          "who": 90, "question": 90}
# The words each text may hold, and a content slide in all: past them a sentence says more than one thing, and a slide
# more than the reader takes in at a glance.
WORD_LIMITS = {"title": 20, "answer": 25, "read": 25, "what": 20, "why": 20}
SLIDE_WORDS = 230
# The words of the writer's texts on a summary, read in half a minute: the full deck's title, found answers and first
# action's what; the quick deck's title and projects' sentences. The labels and figures the code draws are not counted,
# since they grow with the projects (about 50 words beside three figures, near 80 for two projects in two blocks): 70 is
# the room three figures left of the 120 words that counted them. The page-fit check guards the layout.
SUMMARY_WORDS = 70
WORD = re.compile(r"[^\W_]+(?:['’.,/:-][^\W_]+)*")
UNSAID = re.compile(r"\b(giudic\w*|judge\w*|letture|readings?|instabil\w*|unstable|deck)\b", re.I)
# The words that say a figure moved one way, per language: allowed on the slide of what changed only when the record
# labels one of its project's headlines `changed`.
MOVED = {"en": (r"ros[ea]", r"risen", r"rising", r"fell", r"fallen", r"falling", r"improv(?:ed|es|ing)",
                r"worsen(?:ed|s|ing)?", r"increas(?:ed|es|ing)", r"decreas(?:ed|es|ing)", r"declin(?:ed|es|ing)",
                r"dropp(?:ed|ing)", r"grew", r"grown"),
         "it": (r"salit[aoie]", r"sale", r"salgono", r"sces[aoie]", r"scende", r"scendono", r"migliorat[aoie]", r"migliora",
                r"migliorano", r"peggiorat[aoie]", r"peggiora", r"peggiorano", r"aumentat[aoie]", r"aumenta", r"aumentano",
                r"diminuit[aoie]", r"diminuisce", r"diminuiscono", r"cresciut[aoie]", r"cresce", r"crescono",
                r"calat[aoie]", r"cala", r"calano")}
TREND_WORD = re.compile(r"\b(" + "|".join(p for ps in MOVED.values() for p in ps) + r")\b", re.I)
PROVISIONAL = "provisional"
# The words that say what a comparison shows, per label of `record` and per language. The title of a slide of what
# changed that gives figures holds a word of the label of each figure it names, and no text of that slide holds a word
# of a state the label is not. A clause of cannot tell runs to the next punctuation mark ("cannot tell whether it
# rose"): a word of another state inside it says nothing of its own.
STATES = {
    labels.CHANGED: {"en": (*MOVED["en"], r"changed"), "it": (*MOVED["it"], r"cambiat[oaie]")},
    labels.STABLE: {"en": (r"stable", r"steady", r"unchanged", r"held", r"(?:stay|remain)(?:ed|s)? (?:level|flat|steady|the same)",
                           r"(?:did|does|has|have) not (?:change|move)", r"didn't (?:change|move)", r"no change"),
                    "it": (r"stabil[ei]", r"invariat[oaie]", r"(?:si )?mantien[ei]", r"si mantengono",
                           r"(?:rimast[oaie]|rimane|rimangono|rest(?:a|ano|at[oaie])) (?:ugual[ei]|invariat[oaie]|quell[oaie]"
                           r"|lo stesso|la stessa|gli stessi|le stesse|ferm[oaie])",
                           r"non (?:è|e'|sono) cambiat[oaie]", r"nessun cambiamento")},
    labels.CANNOT_TELL: {"en": (r"(?:cannot|can't|can not) (?:yet )?(?:tell|say|confirm|show)",
                                r"(?:cannot|can't|can not) (?:yet )?be compared", r"too (?:early|close|small) to (?:tell|say|call)",
                                r"(?:within|inside) the margin of error"),
                         "it": (r"non si (?:può|possono) (?:ancora )?(?:dire|sapere|stabilire|confermare|confrontare)",
                                r"non (?:è|e') (?:ancora )?possibile (?:dire|sapere|stabilire|confermare)",
                                r"non bast(?:a|ano) (?:a|per) (?:dir|confermar|stabilir)\w*", r"(?:è )?troppo presto per dir\w*",
                                r"entro il margine (?:d'|di )errore")},
    PROVISIONAL: {"en": (r"provisional(?:ly)?", r"preliminary", r"too few runs", r"not enough runs"),
                  "it": (r"provvisori[oaie]", r"preliminar[ei]", r"(?:troppo )?poche rilevazioni", r"(?:troppo )?pochi run",
                         r"rilevazioni insufficienti")}}
STATE_WORD = {state: re.compile(r"(?<!\w)(" + "|".join(p for ps in words.values() for p in ps) + r")(?!\w)"
                                + (r"[^,.;:!?]*" if state == labels.CANNOT_TELL else ""), re.I)
              for state, words in STATES.items()}
# The states whose words fit a figure of each label: a provisional figure is one the runs cannot tell either.
FITS = {labels.CHANGED: {labels.CHANGED}, labels.STABLE: {labels.STABLE}, labels.CANNOT_TELL: {labels.CANNOT_TELL},
        PROVISIONAL: {PROVISIONAL, labels.CANNOT_TELL}}
# What check asks a title to write for each label, in the report's language.
SAY_STATE = {"en": {labels.CHANGED: '"rose", "fell" or "changed"', labels.STABLE: '"held" or "stable"',
                    labels.CANNOT_TELL: '"cannot tell", with the reason',
                    PROVISIONAL: '"provisional", or that the runs of the bucket that holds too few cannot confirm the gap '
                                 '("a gap one October run cannot confirm")'},
             "it": {labels.CHANGED: '"è salito", "è sceso" or "è cambiato"', labels.STABLE: '"stabile" or "invariato"',
                    labels.CANNOT_TELL: '"non si può dire", with the reason',
                    PROVISIONAL: '"provvisorio", or that the runs of the bucket that holds too few cannot confirm the gap '
                                 '("con una sola rilevazione a ottobre non si può dire")'}}
# A count of runs: "1 run", "3 rilevazioni", "one October run", "una sola rilevazione". The bound of the provisional label
# ("3 runs or fewer", "3 run o meno") counts no bucket.
RUN_COUNT = re.compile(r"(?<![\w.,])(\d+|(?:a |only |just )?(?:one|single)|una sola|un solo|un unico|un['’]unica|una|un)\s+"
                       r"(?:[^\W\d]+\s+)?(?:runs?|rilevazion[ei])(?!\w)(?!\s+(?:or fewer|or less|o meno)\b)", re.I)
CAUSED = re.compile(r"\b(grazie a\w*|per effetto|a causa d\w*|in seguito a\w*|thanks to|as a result of|because of|due to|caused by)\b", re.I)
# The words that give a cause, per language: a finding's explanation says which cited sources entered or left between the
# two periods, never why an answer changed.
CAUSAL = {"en": (r"because", r"due to", r"caus(?:e|ed|es|ing)", r"le(?:d|ads?) to", r"drove", r"driv(?:en|es|ing)",
                 r"thanks to", r"as a result", r"owing to", r"result(?:ed|s)? in", r"explains?"),
          "it": (r"perch[ée]", r"poich[ée]", r"a causa d\w*", r"grazie a\w*", r"(?:ha|hanno) (?:portato|causato|fatto)",
                 r"causat[oaie]", r"dovut[oaie] a\w*", r"per effetto d\w*", r"in seguito a\w*", r"spiega(?:no)?")}
CAUSAL_WORD = re.compile(r"(?<!\w)(?:" + "|".join(p for ps in CAUSAL.values() for p in ps) + r")(?!\w)", re.I)
# A finding: what the answers say, the record's label of the figure it names, the cited sources that entered or left.
FINDING = ("observed", "trend", "explanation")
TRENDS = (labels.CHANGED, labels.STABLE, labels.CANNOT_TELL, "provisional")
# The words that order questions, assistants or competitors: refused on a bucket of PROVISIONAL_RUNS runs or fewer, where
# one answer more or less reorders them. "First" and "last" of a time ("the first month") order nothing.
RANKING = re.compile(r"(?<!\w)(?:weakest|strongest|best|worst|leads?|leading|trails?|trailing"
                     r"|(?:first|last)(?!\s+(?:time|month|week|quarter|year|period|report|run|edition)s?\b)"
                     r"|più (?:debol|fort)[ei]|(?:miglior|peggior)[ei]|in testa|in coda|insegu\w*|primo posto"
                     r"|(?:è|sono|risulta|risultano|arriva|arrivano|il|lo|la|i|gli|le|l')\s*prim[oaie]"
                     r"(?!\s+(?:volt|mes|settiman|trimestr|ann|period|report|run|rilevazion|edizion)\w*)"
                     r"|ultim[oaie](?!\s+(?:volt|mes|settiman|trimestr|ann|period|report|run|rilevazion|edizion)\w*))(?!\w)", re.I)
QUOTES = re.compile(r"«[^»]*»|“[^”]*”|\"[^\"]*\"")
SWEEPING = re.compile(r"\b(nessun[aoe]?|assent[ei]|tutt[ei]|mai|sempre|absent|none|never|always|no (?:answer|assistant)s?"
                      r"|rest\w+ fuori|fuori dalle risposte|left out|missing from"
                      r"|every (?:answer|assistant)|all (?:the |\d+ )?(?:answers|assistants))\b", re.I)
# "None of the 18 answers" and "all 9 answers": the count is said in words, and the figures bear it out or not.
NONE_OF = re.compile(r"\b(?:nessun[ao]? (?:delle|dei|degli) |none of the )(\d+)\b", re.I)
ALL_OF = re.compile(r"\b(?:tutt[ei] (?:le |i |gli )?|all (?:the )?)(\d+)\b", re.I)
# The chart's word is "neutre": a second word for the same answers reads as a second kind of answer.
BAND_WORD = re.compile(r"\bneutral[ie]\b", re.I)
# A topic as the subject of "favourable": the answers are favourable, and they say how many.
FAVOURABLE_IN = re.compile(r"\b(?:is|are|è|sono)\s+(?:favourable|favorevol[ei])\s+in\b", re.I)
# The deck is written about the subject by whoever prepared it: "we" there is the author, never the subject.
FIRST_PERSON = re.compile(r"(?i:\b(?:noi|nostr[aoei]|(?:nominar|citar|trovar|cercar|consigliar)ci|ci (?:nomin|cit|trov|consigli)\w*"
                          r"|we|our|ours)\b)|(?<![\w/.-])us(?![\w/-])")
# Asking to be listed: a site the answers already cite on questions about the subject probably lists it.
EDITED = re.compile(r"^\s*(?:aggiorn|aggiung|corregg|modific|updat|add\b|correct|edit\b|chang)", re.I)
ASK_TO_CHECK = re.compile(r"\b(?:chiedere a (?:\S+(?:,| e)\s+)*\S+ (?:di (?:verificare|controllare)|se)"
                          r"|ask (?:\S+(?:,| and)\s+)*\S+ (?:to (?:check|verify)|whether|if))\b", re.I)
LISTING = re.compile(r"\b(?:sched[ae]|listings?|listed|list it|elencat[aoie]|inser(?:it[aoie]|ire|irl[aoie]|imento))\b", re.I)
# A page's content the action dictates: after a colon, or after "say that".
ASSERTED = re.compile(r"(?::\s|\b(?:dicendo|dica|dire|spiegando|spieghi|spiegare|scrivendo|scrivere|say|says|saying|state|states|"
                      r"stating|explain|explains|explaining)\s+(?:che|that)\s)[^.;]*\b(?:sono|è|viene|vengono|are|is)\b", re.I)
# What the answers cannot show: they say what assistants reply, not what anyone makes of it.
SITE_RANK = re.compile(r"\b(?:super(?:a|ano)|sorpass\w*|davanti a|overtak\w*|outrank\w*|ahead of)\b", re.I)
MOST_CITED = re.compile(r"\b(?:il sito più citato|the most cited site|the site cited most)\b(?! (?:di terzi|esterno|among third))", re.I)
DOUBT = re.compile(r"\b(?:non ho trovato|non trovo|non risulta|non (?:è|e') (?:chiaro|verificabile|possibile verificare)|non sono riuscit\w+|"
                   r"non posso (?:valutar|confermar|verificar|dir)\w*|non compare nei risultati|"
                   r"could(?: not|n't) find|did(?: not|n't) find|can(?:not|'t) (?:verify|assess|confirm)|not clear|unclear)\b", re.I)
AMOUNT = re.compile(r"(?<![\w.,])(?:[€£$]\s?\d[\d.,]*|\d[\d.,]*\s?(?:€|£|\$|euro\b|eur\b|sterline\b|pounds?\b|dollari\b|dollars?\b))", re.I)
ACTION_NUMBER = re.compile(r"\b(?:azion[ei]|actions?) \d", re.I)
NAMING_FAVOURABLE = re.compile(r"(?:risposte che (?:l[ao] |\S+ )?nomin\w+|answers (?:that )?nam\w+)[^.;]*\b(?:favorevol|favourabl)", re.I)
CHECK_FIRST = re.compile(r"^\s*(?:verific|controll|check\b|verify\b)", re.I)
ADDS = re.compile(r"\b(?:includ\w*|aggiung\w*|inser\w*|add\b|list\b)", re.I)
ONE_ANSWER = re.compile(r"\b(?:(?:un['’]altra|una(?: sola)?) (?:risposta|descrive|dice|riporta|racconta|segnala|cita|avverte)|"
                        r"one (?:answer|describes|says|reports|warns))\b(?! (?:su|in|of|out of) (?:\d|due|tre|quattro|cinque|dieci|two|three|four|five|ten))", re.I)
ASKER_JUDGES = re.compile(r"\b(?:giudizio|opinione|parere) di chi\b|\b(?:verdict|opinion|view) of (?:those|people|anyone|whoever)\b", re.I)
REACTION = re.compile(r"\b(convinc\w*|conquist\w*|persuad\w*|win\w* over|won over)\b", re.I)
# Verbs that name no work: an action says what to write, and where.
VAGUE = re.compile(r"\b(rendere|rafforzare|presidiare|ottimizzare|valorizzare|potenziare|migliorare|strengthen|optimi[sz]e"
                   r"|leverage|improve|enhance)\b", re.I)
OVERSTATED = re.compile(r"\b(corrett[aeio]|correct|accurat[aeio]?|esatt[aeio])\b", re.I)
# Words of the people who build the study, which the reader does not have.
JARGON = re.compile(r"\b(blocc[oh]i?|blocks?|dimension[ei]|dimensions?|punteggi[oa]?|scor(?:e|es|ed|ing)|fasci[ae]|bands?"
                    r"|domande di categoria|category questions?|dat[oi] corrent[ei]|dat[oi] superat[oi]|current facts?"
                    r"|outdated facts?|rubric\w*)\b", re.I)
# A topic made the subject of a sentence: "the platform names it in 0 answers" says nothing a reader can picture.
THEME_VERB = (r"\s+(?:l[aoei]\s+(?:nomin|cit|menzion)\w*|è a\b|sono a\b|sta a\b|stanno a\b|reach\w*|sits? at\b|is at\b|are at\b"
              r"|names? \w+|mentions? \w+)")
# Words that read a figure as low: wrong of a subject among the first of the names monitored.
# An order of names, and a position among them: what one answer more or less reverses.
COMPARING = re.compile(r"\b(?:davanti a\w*|dietro\b|prima di\b|dopo di\b|precede\w*|supera\w*|sorpass\w*|più di\b|meno di\b"
                       r"|più (?:spesso|volte|risposte)|meno (?:spesso|volte|risposte)|ahead of|behind|before\b|after\b"
                       r"|outrank\w*|overtak\w*|more often|less often|more than|fewer than|more answers|fewer answers)", re.I)
RANKED = re.compile(r"\b(?:(?:(?:prim|second|terz|quart|quint|sest|settim|ottav|non|decim|undicesim|dodicesim)[oaie]|first|second"
                    r"|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth)\s+(?:dei|degli|delle|tra|fra|of|among)"
                    r"\s+(?:(?:i|gli|le|the)\s+)?(?:\d+|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici|tredici"
                    r"|quattordici|quindici|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen)\b"
                    r"|posizion[ei]\s+\d+|position\s+\d+|al primo posto|in first place)", re.I)
PLAYED_DOWN = re.compile(r"\b(solo|soltanto|appena|poco|poche|pochi|debole|scars[ao]|only|just|barely|few|weak|low)\b", re.I)
# A count stands beside what it counts when it is said to cite: "X è citato in 9 delle 12", "19 citano X", "X (39)".
CITING = re.compile(r"\b(?:citat[aoie]|cit(?:a|ano)|cited|cites?|citing)\b", re.I)
BARE_COUNT = re.compile(r"(?<![\w.,/-])(\d+)(?=\s+(?:rispost[ae]\b|answers?\b|citazion[ei]\b|citations?\b|cit(?:a|ano)\b|cites?\b))"
                        r"|\b(?:citat[aoie]|cited)\s+(?:da|in|by|on|su)\s+(\d+)\b|\((\d+)\)", re.I)
CUE_REACH = 12
PAGE_WORD = re.compile(r"\b(?:pagin[ae]|sched[ae]|guid[ae]|list[ae]|articol[oi]|pages?|sheets?|guides?|lists?|articles?)\b", re.I)
RIVAL_VERB = r"(?:(?:è|sono|viene|vengono|is|are|appears?|compare|compaiono|nominat\w+|menzionat\w+|named|mentioned)\s+){0,3}"
BARE_RIVAL = re.compile(r"\d{1,3}(?!\d)")
# After a competitor's bare count, a word that keeps it a count: "in 12 e Finom in 11", never "in 3 paesi".
AFTER_BARE = re.compile(r"\s*(?:[,;.)]|$)|\s+(?:rispost[ae]|answers?|e|ed|and|mentre|while|sul\w*|on)\b", re.I)
SITE_SUFFIX = {"co", "com", "org", "net", "ac", "gov"}
# Platforms whose pages are reviews of a company or its products: the sources slide groups them on one line.
REVIEW_SITES = frozenset({"trustpilot", "glassdoor", "indeed", "tripadvisor", "yelp", "feedaty", "kununu", "sitejabber",
                          "trustedshops", "ekomi", "reviews"})
MOST = re.compile(r"\b(?:soprattutto|più citat[aoie]|cited most|most[- ]cited|mainly|above all)\b", re.I)
# "the site cited most on these questions, by 25 answers": the count after "by" is the count of the site said to lead.
MOST_BY = re.compile(r"\b(?:più citat[aoie]|cited most|most[- ]cited)\b[^.;:]{0,60}?\b(?:by|da|con)\s+$", re.I)
THIRD_WORD = re.compile(r"\b(?:terz[ie]|estern[aoie]|altri siti|third|external|other sites)\b", re.I)
PAGE = re.compile(r"(?<![\w@/.-])(?:https?://)?((?:[a-z0-9-]+\.)+[a-z]{2,}/[\w%~+-][\w%~+./-]*)", re.I)
DOMAIN = re.compile(r"(?<![\w@/.-])(?:https?://)?(?:www\.)?((?:[a-z0-9-]+\.)+[a-z]{2,})(?![\w-])", re.I)
SENTENCE = re.compile(r"(?<=[.!?;])\s+")
# A sentence starts at the answer's start, after a stop, a list marker or a Markdown rule (---).
SENTENCE_START = re.compile(r"(?:^|[.!?:;]|(?:^|\s)(?:[-•]|-{3,}|\d+[.)]))\s*$")
SENTENCE_END = re.compile(r"[.!?:;…]$")
# The printers a deck takes: the page lays its slides out with flex and grid, which wkhtmltopdf does not read.
ENGINES = tuple(e for e in report_pdf.ENGINES if e[0] not in ("weasyprint", "wkhtmltopdf"))
ENGINES += tuple(e for e in report_pdf.ENGINES if e[0] == "weasyprint")

STYLE = """
:root { --sl-good: #2F6F8F; --sl-mid: #C4C9D1; --sl-bad: #B8453A; --sl-rival: #8B95A5;
  --sl-series-1: #257de0; --sl-series-2: #f47230; --sl-series-3: #00b894; --sl-series-4: #f2a600;
  --sl-series-5: #ee7fac; --sl-series-6: #008a17; --sl-series-7: #6a4ce2; --sl-series-8: #ec4647; }
@page { size: 13.333in 7.5in; margin: 0; }
html, body { margin: 0; padding: 0; background: #fff; }
body { font: 20px/1.4 var(--sl-font); color: var(--sl-text); -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.slide { box-sizing: border-box; width: 100%; min-height: calc(7.5in - 1px); padding: 32px 56px 20px; display: flex;
  flex-direction: column; gap: 14px; break-after: page; }
.slide:last-of-type { break-after: auto; }
h1 { font-size: 30px; line-height: 1.2; color: var(--sl-deep); margin: 0; font-weight: 700; }
.kicker { font-size: 15px; line-height: 1.2; font-weight: 600; color: var(--sl-muted); margin-bottom: -8px; }
.read { margin: 0; font-size: 19px; line-height: 1.35; }
.foot { margin-top: auto; padding-top: 8px; display: flex; justify-content: space-between; align-items: center;
  font-size: 13px; color: var(--sl-muted); border-top: 1px solid var(--sl-line); }
.foot img { height: 16px; vertical-align: -3px; margin-right: 6px; }
.cover { padding: 0; flex-direction: row; gap: 0; }
.band { width: 34px; background: var(--sl-primary); }
.cover-body { flex: 1; padding: 56px 72px; display: flex; flex-direction: column; justify-content: center; gap: 20px; }
.cover-body img { height: 54px; width: auto; align-self: flex-start; margin-bottom: 18px; }
.cover h1 { font-size: 54px; line-height: 1.12; }
.cover-what { font-size: 27px; line-height: 1.32; color: var(--sl-text); max-width: 1020px; }
.cover-kind { font-size: 21px; color: var(--sl-text); font-weight: 600; margin-top: 10px; }
.cover-line { font-size: 19px; color: var(--sl-muted); }
.cards { display: flex; gap: 16px; flex: 1; align-items: stretch; }
.card { flex: 1 1 0; min-width: 0; box-sizing: border-box; background: var(--sl-tint); border-radius: 10px; padding: 15px 18px;
  display: flex; flex-direction: column; gap: 9px; }
.card-q { font-size: 20px; line-height: 1.24; font-weight: 700; color: var(--sl-deep); }
.opening .cards { flex: 0 1 auto; }
.opening .reading { margin-top: auto; }
.three .card-q { font-size: 18px; }
.three .card-ex { font-size: 16px; gap: 7px; }
.card-count { font-size: 15px; color: var(--sl-muted); font-weight: 600; }
.card-ex { margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 10px; font-size: 18px; line-height: 1.3; }
.summary { display: flex; flex-direction: column; gap: 14px; }
.sum-row { display: grid; grid-template-columns: 230px 260px 1fr; gap: 0 26px; align-items: center; background: var(--sl-tint);
  border-radius: 10px; padding: 18px 24px; }
.sum-group { font-size: 17px; line-height: 1.25; font-weight: 700; color: var(--sl-deep); }
.sum-figs { display: flex; flex-direction: column; gap: 2px; }
.sum-fig { font-size: 46px; line-height: 1.05; font-weight: 700; }
.sum-fig small { font-size: 23px; font-weight: 600; color: var(--sl-muted); }
.sum-fig span { font-size: 15px; font-weight: 600; color: var(--sl-muted); }
.many .sum-fig { font-size: 32px; }
.many .sum-fig small { font-size: 19px; }
.sum-cap { font-size: 15px; line-height: 1.25; color: var(--sl-muted); }
.sum-name { font-size: 15px; line-height: 1.2; font-weight: 700; color: var(--sl-muted); margin-top: 4px; }
.sum-name:first-child { margin-top: 0; }
.summary.several { gap: 10px; }
.several .sum-row { grid-template-columns: 230px 240px 1fr; padding: 12px 24px; }
.sum-a { margin: 0; font-size: 22px; line-height: 1.3; font-weight: 600; }
.one .sum-row { padding: 28px 30px; }
.one .sum-fig { font-size: 64px; }
.one .sum-fig small { font-size: 30px; }
.one .sum-a { font-size: 27px; }
.sum-action { margin: 6px 0 0; padding: 4px 0 4px 16px; border-left: 4px solid var(--sl-primary); font-size: 20px; line-height: 1.3; }
.sum-action b { color: var(--sl-deep); }
.sum-action span { color: var(--sl-muted); white-space: nowrap; }
.ranking { font-size: 15.5px; line-height: 1.3; color: var(--sl-text); }
.ranking p { margin: 0 0 2px; }
.ranking .me { color: var(--sl-primary); }
.reading { background: #F6F7F9; border-radius: 10px; padding: 11px 18px; }
.reading h2 { margin-bottom: 5px; font-size: 16px; }
.reading ul { margin: 0; padding: 0 0 0 18px; columns: 2; column-gap: 30px; font-size: 16px; line-height: 1.3; }
.reading li { margin-bottom: 4px; break-inside: avoid; }
table { border-collapse: collapse; width: 100%; font-size: 16px; line-height: 1.3; }
th { text-align: left; font-size: 14px; background: var(--sl-tint); color: var(--sl-deep); padding: 8px 10px; }
td { padding: 9px 10px; border-bottom: 1px solid var(--sl-line); vertical-align: top; }
td.num { font-weight: 700; text-align: center; }
td.class { font-weight: 700; }
.actions table { table-layout: fixed; flex: 1; }
.earlier table { table-layout: fixed; }
.actions th:nth-child(1), .actions th:nth-child(4) { width: 52px; }
.actions th:nth-child(2) { width: 43%; }
.actions td { font-size: 17px; padding: 9px 10px; }
.few-actions td { font-size: 19px; padding: 14px 10px; }
.many-actions td { font-size: 15.5px; padding: 5px 10px; line-height: 1.25; }
.note { margin: 0; font-size: 15.5px; color: var(--sl-muted); }
.site-why { font-size: .9em; color: var(--sl-muted); }
.who { font-size: .85em; font-weight: 700; color: var(--sl-muted); }
.sources table { font-size: 17px; }
.sources th { font-size: 14.5px; }
.sources td { padding: 18px 10px; }
.method table { font-size: 16px; }
.sources .small-meter { height: 12px; }
.chart { display: flex; flex-direction: column; gap: 8px; margin-top: 6px; }
.rows { display: grid; column-gap: 18px; row-gap: 9px; align-items: center; font-size: 17px; line-height: 1.25; }
.reach-rows { grid-template-columns: 290px 1fr 84px 340px; }
.reach-rows.former { grid-template-columns: 270px 1fr 84px 120px 280px; }
.description-rows { grid-template-columns: 370px 1fr 92px 70px 92px; }
.description-rows.namesakes { grid-template-columns: 330px 1fr 92px 70px 92px 92px; }
.facts-rows { grid-template-columns: 340px 1fr 92px 84px 84px; }
.facts-rows.plain { grid-template-columns: 340px 1fr 92px 84px; }
.rows small { display: block; font-size: 13px; line-height: 1.25; color: var(--sl-muted); }
.long { font-size: 15px; }
.head { font-size: 14px; line-height: 1.2; font-weight: 600; color: var(--sl-muted); }
.head i { display: inline-block; width: 11px; height: 11px; border-radius: 3px; margin-right: 5px; }
.group { grid-column: 1 / -1; font-size: 15px; font-weight: 700; color: var(--sl-deep); margin-top: 4px; }
.fig { font-weight: 700; white-space: nowrap; }
.foils { font-size: 15px; color: var(--sl-muted); }
.bar { display: flex; gap: 2px; height: 28px; }
.few .bar, .few .meter { height: 40px; }
.dense { row-gap: 5px; font-size: 16px; }
.dense.long { font-size: 15px; }
.dense .bar, .dense .meter { height: 22px; }
.seg { display: flex; align-items: center; justify-content: center; font-size: 14px; font-weight: 600; overflow: hidden; min-width: 0; }
.seg:first-child { border-radius: 4px 0 0 4px; }
.seg:last-child { border-radius: 0 4px 4px 0; }
.seg:only-child { border-radius: 4px; }
.good { background: var(--sl-good); color: #fff; }
.mid { background: var(--sl-mid); color: var(--sl-text); }
.low { background: var(--sl-bad); color: #fff; }
.namesake { background: repeating-linear-gradient(135deg, var(--sl-rival) 0 2px, #fff 2px 5px); color: var(--sl-text); }
.meter { height: 28px; background: var(--sl-line); border-radius: 4px; overflow: hidden; }
.meter span { display: block; height: 100%; background: var(--sl-primary); border-radius: 0 4px 4px 0; }
.small-meter { height: 10px; margin-top: 5px; }
.quotes { display: flex; gap: 20px; }
.quote { flex: 1; margin: 0; padding: 2px 0 2px 14px; border-left: 3px solid var(--sl-primary); }
.quote blockquote { margin: 0 0 5px; font-size: 16px; line-height: 1.3; }
.quote figcaption { font-size: 13px; line-height: 1.3; color: var(--sl-muted); }
.strip { background: var(--sl-tint); border-radius: 8px; padding: 9px 14px; font-size: 16.5px; line-height: 1.3; }
.strip b { color: var(--sl-deep); }
.row-n { font-weight: 700; color: var(--sl-muted); }
.method-cols { display: flex; gap: 28px; flex: 1; }
.method-cols > div { flex: 1; }
h2 { font-size: 18px; color: var(--sl-deep); margin: 0 0 4px; }
.method-cols p, .method-cols ul { font-size: 16px; line-height: 1.32; margin: 0 0 12px; }
.method-cols ul { padding-left: 18px; }
.question-cols { display: flex; gap: 30px; flex: 1; }
.question-cols > div { flex: 1 1 0; min-width: 0; font-size: 14.5px; line-height: 1.28; }
.tight > div { font-size: 13px; line-height: 1.22; }
.q-group { font-size: 16px; font-weight: 700; color: var(--sl-deep); margin: 7px 0 2px; }
.q-theme { font-weight: 700; margin: 5px 0 1px; }
.q-line { margin: 0 0 2px; }
.trend { display: flex; gap: 28px; align-items: flex-start; }
.trend-chart { flex: 0 0 640px; display: flex; flex-direction: column; gap: 6px; }
.trend-side { flex: 1 1 0; min-width: 0; display: flex; flex-direction: column; gap: 12px; }
.trend-legend { display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: 14px; line-height: 1.2; }
.trend-legend i { display: inline-block; width: 14px; height: 3px; border-radius: 2px; margin-right: 6px; vertical-align: 4px; }
.trend-plot { height: 236px; }
.trend-plot svg { display: block; width: 640px; height: 236px; overflow: visible; }
.trend-cap { margin: 0; font-size: 13.5px; line-height: 1.3; color: var(--sl-muted); }
.trend-band { fill: var(--sl-tint); }
.trend-grid { stroke: var(--sl-line); stroke-width: 1; }
.trend-y, .trend-x { font-size: 12px; fill: var(--sl-muted); }
.trend-now { font-weight: 700; fill: var(--sl-text); }
.trend-line { fill: none; stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; }
.trend-dot { stroke: #fff; stroke-width: 2; }
.trend-change circle { fill: none; stroke-width: 2; }
.trend-change text { font-size: 11.5px; font-weight: 600; fill: var(--sl-text); }
.trend-end { font-size: 12.5px; fill: var(--sl-text); }
.trend-table td:first-child { font-weight: 600; }
"""


def esc(value):
    return html.escape(str(value), quote=False)


# --- the blocks -------------------------------------------------------------

def words(text):
    """The words of a text as the reader counts them: a figure, an address or an elided article is one; a sign is none."""
    return len(WORD.findall(text or ""))


def _short(name, subject):
    """A project's name with the subject it opens on taken off: the deck is about the subject already. A snapshot named
    `Snapshot · <subject> · <project> · <D>` is its project, whatever its subject part says."""
    parts = snapshot_parts(name) or []
    if len(parts) > 1:
        return " · ".join(parts[1:])
    return re.sub(rf"^{re.escape(subject)}\s*[·:–-]\s*", "", name)


def _block(study, reader, text):
    """The block a question belongs to. A question naming no subject measures whether the subject is found; a category
    or a method has no presence to measure. A question with recorded facts stays in its block and shows in `facts` as
    well: its answers still say something of the subject, and a topic's figure that left them out would flatter it."""
    kind = (study.get("subject") or {}).get("kind")
    return "reach" if not reader.position(text) and kind not in ("category", "method") else "description"


def _later_record(study, question):
    """The fact another project records later for this question, with other current terms: the earlier
    record no longer says what is current, whatever the period's answers were read against."""
    mine = fact_terms(question)
    if not mine:
        return None
    dated = max(f.get("date") or "" for f in question["facts"])
    text = match_key(question["text"])
    for project in study["projects"]:
        for d in project["dimensions"]:
            for q in d["questions"]:
                terms = fact_terms(q)
                if terms and match_key(q["text"]) == text and set(terms["current"]) != set(mine["current"]):
                    later = [f for f in q["facts"] if (f.get("date") or "") > dated]
                    if later:
                        return later[-1]
    return None


def _rivals(items, reader):
    """The answers naming each competitor, left out where the question itself names it: an assistant repeating a name
    it was given says nothing of who it finds."""
    counts, left_out = Counter(), False
    for question, scope in items:
        named = set(reader.foils_named(question["text"]))
        left_out = left_out or any(k in named for k in scope["total"]["foils"])
        counts.update({k: n for k, n in scope["total"]["foils"].items() if k not in named})
    return counts, left_out


def _subject_bands(cell):
    """A cell's bands on the answers about the subject: those about a namesake (`period`) are drawn apart."""
    apart = (cell.get("namesakes") or {}).get("bands") or {}
    return {k: n - apart.get(k, 0) for k, n in cell["bands"].items()}


def _row(project, dimension, label, items, reader):
    """A row of a chart. Its bands count the answers about the subject, and `namesake` those about a namesake: together
    they add up to `judged`, all the rated answers."""
    cells = [scope["total"] for _, scope in items]
    rivals, left_out = _rivals(items, reader)
    namesakes, by_model, former = Counter(), {}, Counter()
    for c in cells:
        namesakes.update((c.get("namesakes") or {}).get("labels") or {})
        former.update(dict((c.get("former") or {}).get("pages") or []))
    for _, scope in items:
        for model, c in (scope.get("by_model") or {}).items():
            held = by_model.setdefault(model, [0, 0])
            held[0] += c["presence"]["named"]
            held[1] += c["presence"]["given"]
    return {"project": project, "dimension": dimension, "label": label, "judged": sum(c["judged"] for c in cells),
            "named": sum(c["presence"]["named"] for c in cells), "given": sum(c["presence"]["given"] for c in cells),
            "bands": {k: sum(_subject_bands(c)[k] for c in cells) for k in ("1-2", "3", "4-5")},
            "namesake": sum(namesakes.values()), "namesakes": dict(namesakes.most_common()),
            "foils": sorted(rivals.items(), key=lambda kv: (-kv[1], kv[0]))[:3], "rivals": rivals, "left_out": left_out,
            "by_model": by_model, "former": sum((c.get("former") or {}).get("answers", 0) for c in cells),
            "former_pages": sorted(former.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP_SOURCES]}


def _fact_name(question):
    """What a fact says to the reader: the fact, with the current terms its words do not hold, each once."""
    parts = []
    for fact in question.get("facts") or []:
        text, seen, terms = fact.get("fact", "").rstrip(". "), set(), []
        for term in fact.get("current") or []:
            same = re.sub(r"\D", "", term) or match_key(term)
            if same not in seen and tight(match_key(term)) not in tight(match_key(text)):
                terms.append(term)
            seen.add(same)
        parts.append(text + (": " + ", ".join(terms) if terms else ""))
    return "; ".join(parts)


def _sites_by_term(question, responses, lang=None):
    """The pages cited by the answers carrying the old term, and by those carrying today's, each answer read against the
    facts that held on its run's day. A page, because a site usually feeds both kinds of answer: only a page says where
    the old term comes from."""
    sites = {"old": Counter(), "new": Counter()}
    for r in responses:
        terms = fact_terms(question, r.get("day"), lang)
        kind = classify(r["answer"], terms) if terms else None
        if kind:
            # One answer citing a page twice is one answer citing it.
            sites["old" if kind == "outdated_only" else "new"].update(set(filter(None, map(cited_page, r["sources"]))))
    return sites


def _telling(row, author):
    """The pages the answers with the old term cite and those with today's hardly ever do, by who wrote them."""
    old, new = row["sites"]["old"], row["sites"]["new"]
    found = {"owned": [], "third": [], "foil": []}
    for page, n in sorted(old.items(), key=lambda kv: (-kv[1], kv[0])):
        share, against = n / max(row["outdated"], 1), new.get(page, 0) / max(row["current"], 1)
        # A bare host is a whole site's count, or a redirect's: it does not stand among the pages.
        if "/" in page and n >= TELLING_ANSWERS and share >= TELLING_RATIO * against:
            kind = author(page.split("/")[0])
            found[kind if kind in found else "foil"].append((page, n))
    return found


def _pages_shown(row):
    return [p for pages in (row.get("telling") or {}).values() for p in pages[:SITES_SHOWN]]


def _fact_row(project, dimension, question, scope, responses=(), lang=None):
    """A question's row of the facts chart. It names the facts that held on its answers' days, and `claims` is the most
    facts that held on one of those days."""
    c = scope["facts"]["total"]
    total = scope["total"]
    days = sorted({r["day"] for r in responses if r.get("day")})
    shown = [f for f in held(question) if any(held({"facts": [f]}, d) for d in days)] if days else held(question)
    last = (shown or [{}])[-1]
    return {"project": project, "dimension": dimension, "key": question["key"], "label": question["text"],
            "fact": _fact_name({"facts": shown}), "source": last.get("source"), "date": last.get("date"), "given": c["given"],
            "current": c["current_only"] + c["both"], "both": c["both"], "outdated": c["outdated_only"], "silent": c["given"] - c["stating"],
            "judged": total["judged"], "bands": _subject_bands(total), "sites": _sites_by_term(question, responses, lang),
            "claims": max((len(held(question, d)) for d in days), default=len(shown)), "question": question, "lang": lang}


def _by_fact(questions, same_audience):
    """One row per fact: the reader asks whether a fact is carried, whichever question brought it out."""
    rows = {}
    for q in questions:
        key = (None if same_audience else q["project"], q["fact"])
        row = rows.setdefault(key, {"project": q["project"], "dimension": q["dimension"], "dimensions": [], "label": q["fact"],
                                    "source": q["source"], "date": q["date"], "given": 0, "current": 0, "both": 0, "outdated": 0,
                                    "silent": 0, "judged": 0, "bands": {"1-2": 0, "3": 0, "4-5": 0}, "asked": 0,
                                    "sites": {"old": Counter(), "new": Counter()}})
        row["asked"] += 1
        for kind in row["sites"]:
            row["sites"][kind].update(q["sites"][kind])
        row["dimensions"] += [] if q["dimension"] in row["dimensions"] else [q["dimension"]]
        for k in ("given", "current", "both", "outdated", "silent", "judged"):
            row[k] += q[k]
        for k in row["bands"]:
            row["bands"][k] += q["bands"][k]
    return list(rows.values())


def _dimensions(row):
    return row.get("dimensions") or [row["dimension"]]


def _measure(key, row):
    return {"reach": (row.get("named"), row.get("given")), "facts": (row.get("current"), row.get("given")),
            "description": ((row.get("bands") or {}).get("4-5"), row.get("judged"))}[key]


def _parts(key, rows):
    """The parts of a block's figure as its bar draws them: the answers about a namesake are a part of their own."""
    if key == "facts":
        return [(sum(r["current"] for r in rows), "good"), (sum(r["outdated"] for r in rows), "low"),
                (sum(r["silent"] for r in rows), "mid")]
    apart = sum(r.get("namesake") or 0 for r in rows)
    return [(sum(r["bands"][band] for r in rows), kind) for band, kind in (("4-5", "good"), ("3", "mid"), ("1-2", "low"))
            ] + ([(apart, "namesake")] if apart else [])


def _block_figures(key, rows, same_audience, names=0, by_market=False):
    """The figure of a block, one per project: a count across audiences says nothing, so the projects are added up only
    when the deck says they address the same audience and market. Presence carries what it compares with: the answers
    naming each competitor, and the subject's place among the `names` monitored. `by_market` (the writer's) makes each
    topic of presence a market of its own, with its own position: a position over a market where the subject leads and
    one where it is absent describes neither."""
    groups = {}
    for row in rows:
        market = row["dimension"] if by_market and key == "reach" else None
        groups.setdefault((None if same_audience else row["project"], market), []).append(row)
    if len({project for project, _ in groups}) == 1:
        # One project: its name over the figure tells the reader nothing the slide does not.
        groups = {(None, market): members for (_, market), members in groups.items()}
    out = []
    for (project, market), members in groups.items():
        a, b = (sum(_measure(key, r)[i] for r in members) for i in (0, 1))
        rivals, by_model = Counter(), {}
        for r in members:
            rivals.update(r.get("rivals") or {})
            for model, (named, given) in (r.get("by_model") or {}).items():
                held = by_model.setdefault(model, [0, 0])
                held[0], held[1] = held[0] + named, held[1] + given
        ranked = sorted(rivals.items(), key=lambda kv: (-kv[1], kv[0]))
        out.append({"project": project, "a": a, "b": b, "rivals": ranked, "rank": _rank(a, rivals),
                    "names": names, "left_out": any(r.get("left_out") for r in members),
                    "parts": [] if key == "reach" else _parts(key, members), "by_model": by_model,
                    **({"market": market} if market is not None else {})})
    return out


def _rank(a, rivals):
    """The subject's position among the names: those with more answers stand before it, those level share its place."""
    return 1 + sum(n > a for n in dict(rivals).values())


def _figure_label(f):
    return " / ".join(x for x in (f["project"], f.get("market")) if x)


def _review(domain):
    return _site_name(domain).casefold() in REVIEW_SITES


def _sources(responses, reader):
    out = _authors(responses, reader)
    reviewed = [r for r in responses if any(s["domain"] and _review(s["domain"]) and reader.author(s["domain"]) == "third"
                                            for s in r["sources"])]
    review_domains = Counter(d for r in reviewed for d in {s["domain"] for s in r["sources"] if s["domain"] and _review(s["domain"])})
    domains = Counter(d for r in responses for d in {s["domain"] for s in r["sources"] if s["domain"]})
    naming = Counter(d for r in responses if reader.position(r["answer"]) is not None
                     for d in {s["domain"] for s in r["sources"] if s["domain"]})
    ranked = [{"domain": d, "answers": n, "author": reader.author(d), "naming": naming[d]}
              for d, n in sorted(domains.items(), key=lambda kv: (-kv[1], kv[0]))]
    pages = Counter(p for r in responses for p in {cited_page(s) for s in r["sources"] if reader.author(s["domain"]) == "owned"})
    others = Counter(p for r in responses for p in {cited_page(s) for s in r["sources"] if reader.author(s["domain"]) == "third"}
                     if "/" in p)
    return {**out, "answers": sum(r["answer"] is not None for r in responses), "domains": ranked[:5],
            "third_pages": sorted(others.items(), key=lambda kv: (-kv[1], kv[0]))[:THIRD_PAGES],
            "third_domains": [d for d in ranked if d["author"] == "third"][:5],
            "third_all": {d["domain"]: d["answers"] for d in ranked if d["author"] == "third"},
            "third_naming": {d["domain"]: d["naming"] for d in ranked if d["author"] == "third"},
            "owned_pages": sorted(pages.items(), key=lambda kv: (-kv[1], kv[0]))[:4],
            "foil_domains": [d for d in ranked if d["author"] not in ("owned", "third")][:5],
            "reviews": {"answers": len(reviewed), "naming": sum(reader.position(r["answer"]) is not None for r in reviewed),
                        "domains": [d for d, _ in sorted(review_domains.items(), key=lambda kv: (-kv[1], kv[0]))]}}


def _assistant(model, names):
    return (names.get(model) or model).split(": ", 1)[-1]


def _maker_list(models, names):
    """The assistants by who makes them, as the reader knows them: ["Anthropic (Claude Haiku 5.5)", "Perplexity (Sonar)"]."""
    makers = {}
    for model in models:
        maker, _, name = (names.get(model) or model).rpartition(": ")
        if name not in makers.setdefault(maker, []):
            makers[maker].append(name)
    return [item for maker, shown in sorted(makers.items()) for item in ([f"{maker} ({', '.join(shown)})"] if maker else shown)]


def _makers(models, names):
    return ", ".join(_maker_list(models, names))


def _full_deck(entry):
    """Whether the reports.json entry records a full deck that passed check: a quick deck has no actions to read again."""
    return passed_deck(entry) and (entry.get("deck") or entry.get("file") or "").endswith(".deck.json")


def _earlier(folder, date):
    """(date, text) of the latest full deck before `date` that passed check and still has its period. A snapshot's deck
    has none: its period pools every run, those an earlier deck of the snapshot read included, so the new deck replaces
    that one instead of comparing with it."""
    if folder.study.get("kind") == "snapshot":
        return None
    days = {e["date"] for e in folder.reports() if _full_deck(e) and e["date"] < date}
    for day in sorted(days, reverse=True):
        path = folder.path("reports", f"{day}.deck.json")
        if path.is_file() and folder.path("history", "periods", f"{day}.json").is_file():
            text = path.read_text(encoding="utf-8")
            if TODO not in text:
                return day, json.loads(text)
    return None


def _changes(folder, study, period):
    """[{date, before, after, pooled}]: the assistants before and after each change of project whose series goes on,
    where they differ and this period, or the one it is compared with, holds the replaced project's runs; `pooled` when
    this period holds them, so its figures count the answers of both."""
    previous = period.get("previous")
    path = folder.path("history", "periods", f"{previous}.json") if previous else None
    then = load_json(path) if path and path.is_file() else {}
    # A period built under another answer to the replacement is not compared for the successor (`changed_since`).
    broken = changed_since(study, then) if then else {}
    earlier = {c["project"]: c["models"]["before"] for c in then.get("continued") or () if c["by"] not in broken}
    out = []
    for c in period.get("continued") or ():
        before, after = c["models"]["before"] or earlier.get(c["project"]) or [], c["models"]["after"]
        if before and after and set(before) != set(after):
            out.append({"date": c["date"], "before": before, "after": after, "pooled": bool(c["models"]["before"])})
    return out


# The counts a record's cell gives, summed over its runs.
COUNTED = ("answers", "judged", "present", "favourable", "stating", "current")


def _comparisons(study, period):
    """The projects whose bucket before holds answers, as the slide of what changed draws each from the period's
    `record`: both buckets, the project's figures on the cells both hold with the label of each, how many assistants and
    questions those cells are of all the two buckets hold, why nothing is compared when no cell is common, and the points
    of the chart."""
    record, out = period.get("record") or {}, []
    for proj, dims in measured(study, period):
        rec = record.get(proj["key"])
        if not rec or not rec["before"]["cells"]:
            continue
        now, then = rec["bucket"]["cells"], rec["before"]["cells"]
        common, cells = rec["common"], now + then
        shared = {c["model"] for c in now} & {c["model"] for c in then}
        counts = _record_counts(rec, (period.get("asked") or {}).get(proj["key"]) or [])
        keys = {(c["model"], c["question"], c["criteria"]) for c in common}
        out.append({"key": proj["key"], "name": _short(proj["name"], study["subject"]["label"]),
                    # The runs of each bucket that answered the cells both hold: those a provisional label counts.
                    "runs": {side: len({r["run"] for c in rec[side]["cells"] if (c["model"], c["question"], c["criteria"])
                                        in keys for r in c["runs"]}) for side in ("before", "bucket")},
                    "bucket": {k: v for k, v in rec["bucket"].items() if k != "cells"},
                    "before": {k: v for k, v in rec["before"].items() if k != "cells"},
                    "figures": (rec.get("figures") or {}).get("project") or {},
                    "headlines": ((rec.get("headlines") or {}).get("project")) or {},
                    # Each topic's headlines, by the name its rows carry: a block slide's trend is one of their labels.
                    "dimensions": {d["name"]: found for d in dims
                                   if (found := ((rec.get("headlines") or {}).get("dimensions") or {}).get(d["key"]))},
                    "models": (len({c["model"] for c in common}), len({c["model"] for c in cells})),
                    "questions": (len({c["question"] for c in common}), len({c["question"] for c in cells})),
                    "none": None if common else "criteria" if shared else "models",
                    # Each assistant's counts in both buckets, over all their answers: the figures file lists them.
                    "assistants": {model: {side: dict(counts.get((side, "all", "project", model)) or {})
                                           for side in ("before", "bucket")}
                                   for model in sorted({c["model"] for c in cells})},
                    "series": rec.get("series") or []})
    return out


def _record_counts(rec, asked):
    """{(bucket side, basis, scope, model): Counter of COUNTED}: the counts of both buckets of a record, over all their
    cells and over the cells both hold (`common`), for the project, each dimension and each question (`asked` places
    them), all assistants together (model None) and each apart."""
    dimension = {q["key"]: d["key"] for d in asked for q in d["questions"]}
    common = {(c["model"], c["question"], c["criteria"]) for c in rec["common"]}
    out = {}
    for side in ("before", "bucket"):
        for c in rec[side]["cells"]:
            total = Counter()
            for r in c["runs"]:
                total.update({k: r.get(k) or 0 for k in COUNTED})
            bases = ("all", "common") if (c["model"], c["question"], c["criteria"]) in common else ("all",)
            for basis in bases:
                for scope in ("project", ("dimension", dimension.get(c["question"])), ("question", c["question"])):
                    for model in (None, c["model"]):
                        out.setdefault((side, basis, scope, model), Counter()).update(total)
    return out


def _earlier_actions(folder, date):
    """The actions of the deck before this one and the figure each said to read next; None for a first edition, and when
    that deck proposed none, so no empty slide of earlier actions is drawn."""
    found = _earlier(folder, date)
    if not found:
        return None
    day, earlier = found
    actions = [{"what": a["what"], "then": a["read_next"]} for a in earlier.get("actions") or []]
    return {"date": day, "actions": actions} if actions else None


def build_model(folder, study, period, doc=None):
    """What the deck draws, from the period: each block's rows, figures and sources, the method table."""
    doc = doc or {}
    moved = doc.get("moved") or {}
    # Names are counted as the period counted them, so a deck drawn again from a period on file says what it said.
    reader, subject = Reader.of(study, period), study["subject"]["label"]
    names = period.get("names") or {}
    narrative = study.get("narrative") or {}
    blocks = {b: {"rows": [], "questions": [], "placed": [], "responses": []} for b in BLOCKS}
    answers_of, lang = {}, (study.get("market") or {}).get("language")
    method, cache, replaced, models, counted, by_block = [], {}, [], [], {}, Counter()

    def run_of(key, run_id):
        if (key, run_id) not in cache:
            cache[(key, run_id)] = folder.run(key, run_id)
        return cache[(key, run_id)]

    for proj, dims in measured(study, period):
        key, part = proj["key"], period["projects"][proj["key"]]
        runs, name = _runs_of(period, key, run_of), _short(proj["name"], subject)
        for d in dims:
            entry = part["dimensions"][d["key"]]
            here = {b: [] for b in BLOCKS}
            for q in d["questions"]:
                scope = entry["questions"][q["key"]]
                if "foils" not in scope["total"]:
                    raise Refused(f"the period of {period['date']} was built before the deck's figures: "
                                  f"run period --date {period['date']} again")
                later = _later_record(study, q)
                facts = None if later else scope.get("facts")
                if later:
                    replaced.append({"question": q["text"], "fact": q["facts"][-1]["fact"], "date": q["facts"][-1].get("date"),
                                     "later": later["fact"], "later_date": later.get("date"),
                                     "terms": fact_terms(q)["current"]})
                block = moved.get(q["key"]) or _block(study, reader, q["text"])
                here[block].append((q, scope))
                blocks[block]["placed"].append({"key": q["key"], "text": q["text"], "dimension": d["name"],
                                                "names_subject": bool(reader.position(q["text"]))})
                # One base everywhere the reader can add up: an answer counts in a block as its block's figure counts it.
                reach = block == "reach"
                counted[q["key"]] = scope["total"]["presence"]["given"] if reach else scope["total"]["judged"]
                by_block[block] += counted[q["key"]]
                answers_of[q["key"]] = _answers_to(runs, q["key"], about=scope.get("namesake_answers"))
                blocks[block]["responses"] += [r for r in answers_of[q["key"]] if reach or r["score"] is not None]
                if facts and (block == "description" or facts["total"]["stating"]):
                    blocks["facts"]["questions"].append(_fact_row(name, d["name"], q, scope, _answers_to(runs, q["key"]),
                                                                  lang))
            for b in ("reach", "description"):
                if here[b]:
                    blocks[b]["rows"].append(_row(name, d["name"], d["name"], here[b], reader))
                    blocks[b]["questions"] += [{**_row(name, d["name"], q["text"], [(q, s)], reader), "key": q["key"]}
                                               for q, s in here[b]]
        settings = (period.get("settings") or {}).get(key) or {}
        # What the runs answered with, never the version's plan: a run ingested before it kept that reads as planned.
        answered = [run.get("observed") or {"models": (run.get("plan") or {}).get("models") or [], "rounds": None}
                    for run, _ in runs]
        asked = (sorted({m for o in answered for m in o["models"] if m in part["by_model"]})
                 or settings.get("models") or list(part["by_model"]))
        rounds = [o["rounds"] or (run.get("plan") or {}).get("rounds") or settings.get("rounds") or 1
                  for o, (run, _) in zip(answered, runs)] or [settings.get("rounds") or 1]
        models += asked
        pooled = len(_pooled_ids(period, key))
        method.append({"key": key, "name": name, "questions": sum(len(d["questions"]) for d in dims),
                       "assistants": [_assistant(m, names) for m in asked],
                       "answers": sum(counted[q["key"]] for d in dims for q in d["questions"]),
                       "runs": pooled, "rounds": [min(rounds), max(rounds)], "asked": sum(rounds),
                       # A bucket of a few runs orders nothing: one answer more or less reorders its questions, assistants
                       # and competitors. A snapshot has no bucket.
                       "provisional": bool(period.get("bucket")) and pooled <= labels.PROVISIONAL_RUNS,
                       # A snapshot runs once: Sentl's own setting for it is no schedule the reader can count on.
                       "schedule": "none" if study.get("kind") == "snapshot" else settings.get("schedule")})
    provisional = [r["name"] for r in method if r["provisional"]]
    _in_study_order(blocks, provisional, [f["label"] for f in study.get("foils") or []])
    blocks["facts"]["rows"] = _by_fact(blocks["facts"]["questions"], doc.get("same_audience"))
    if doc.get("same_audience"):
        _tag_shared_rows(blocks)
    for row in blocks["facts"]["rows"]:
        row["telling"] = _telling(row, reader.author)
    for key, block in blocks.items():
        block["figures"] = _block_figures(key, block["rows"], doc.get("same_audience"), len(study.get("foils") or []) + 1,
                                          doc.get("by_market"))
        block["sources"] = _sources(block["responses"], reader)
    assistants = {a for row in method for a in row["assistants"]}
    given = Counter(counted.values())
    asked = {d["key"] for _, dims in measured(study, period) for d in dims}
    origins = {o["kind"] for t in study.get("themes") or [] if asked.intersection(theme_dimensions(t))
               for o in t.get("origins") or []}
    changes = [{**c, "before": [_assistant(x, names) for x in c["before"]],
                "after": [_assistant(x, names) for x in c["after"]]} for c in _changes(folder, study, period)]
    return {"blocks": blocks, "method": method, "subject": subject, "replaced": replaced, "names": names,
            "changes": changes,
            "answers_of": answers_of, "author": reader.author,
            "makers": _makers(models, names), "maker_list": _maker_list(models, names), "spread": sorted(given.items(), key=lambda kv: (-kv[1], -kv[0])),
            "purpose": narrative.get("purpose"), "origins": origins,
            "monitored": [f["label"] for f in study.get("foils") or []],
            # A cited site is told a competitor's only by a foil's domains: without any, the competitors' pages count
            # nothing, and the foils lacking them have their sites counted among the third parties.
            "foil_sites": bool(reader.foil_domains),
            "foils_without_domains": [label for label, _ in reader.foil_names
                                      if label not in dict(reader.foil_domains)],
            "repeated": any(r["answers"] > r["questions"] * len(r["assistants"]) for r in method),
            "by": (narrative.get("criteria") or {}).get("by"), "first": not period.get("previous"),
            "snapshot": study.get("kind") == "snapshot",
            # Every question has fewer answers than FEW_ANSWERS: the deck reads which assistants name the subject.
            "few": bool(given) and max(given) < FEW_ANSWERS,
            "fidelity": narrative.get("score_axis") == "fidelity",
            # Without an outdated term no answer can state an old figure: the facts slide draws no column for one (M53).
            "old_figures": any((fact_terms(q["question"]) or {}).get("outdated") for q in blocks["facts"]["questions"]),
            # The slide of what changed reads the period's record; the actions of the deck before, that deck.
            "changed": _comparisons(study, period), "earlier": _earlier_actions(folder, period["date"]),
            # The projects whose bucket holds PROVISIONAL_RUNS runs or fewer, by the name the slides give them.
            "provisional": provisional, "keys": {r["name"]: r["key"] for r in method},
            # The domains cited in this period and not in the one before, or the reverse: all an explanation may name.
            "cited": period.get("cited") or {"new": [], "lost": []},
            "aliases": (study.get("subject") or {}).get("aliases") or [],
            # The namesakes the period told apart, as it recorded them.
            "namesakes": period.get("namesakes") or [],
            # The subject's former names, whose answers the period counted apart.
            "former": period.get("former") or [],
            "totals": {"questions": sum(r["questions"] for r in method), "assistants": len(assistants),
                       "answers": sum(r["answers"] for r in method),
                       "by_block": {b: by_block[b] for b in ("reach", "description")}}}


def _in_study_order(blocks, provisional, monitored):
    """The competitors a row of a provisional project draws beside it, in the study's order: sorted by their answers, they
    read as a ranking one answer reorders."""
    for block in blocks.values():
        for row in block["rows"] + block["questions"]:
            if row["project"] in provisional and row.get("rivals") is not None:
                row["foils"] = [(label, row["rivals"][label]) for label in monitored if row["rivals"].get(label)][:3]


def _tag_shared_rows(blocks):
    """Under `same_audience` the projects' rows are drawn in one list: rows of two projects sharing a topic's name or a
    question's text carry the project's name, so no two rows read the same."""
    for block in blocks.values():
        for kind in ("rows", "questions"):
            projects = {}
            for row in block[kind]:
                projects.setdefault(match_key(row["label"]), set()).add(row["project"])
            for row in block[kind]:
                if len(projects[match_key(row["label"])]) > 1:
                    row["tag"] = row["project"]


def present(m):
    return [b for b in BLOCKS if m["blocks"][b]["rows"]]


def drawn_changes(m):
    """The comparisons the deck draws a slide of what changed for: those whose two buckets share a cell. The others are
    told in one sentence on the opening."""
    return [c for c in m.get("changed") or [] if not c.get("none")]


def _finding(texts):
    """A finding's three fields: `observed`, `trend` and `explanation`. A text written before M52 holds `read`, which is its
    observed, and no trend: its trend is None."""
    texts = texts if isinstance(texts, dict) else {}
    if not any(f in texts for f in FINDING):
        return {"observed": texts.get("read") or "", "trend": None, "explanation": ""}
    trend = texts.get("trend")
    return {"observed": texts.get("observed") or "", "trend": "" if trend is None else trend,
            "explanation": texts.get("explanation") or ""}


def _read(texts):
    """The paragraph a finding prints under its title: what the answers say, then the sources that entered or left. The
    trend is not printed: the table of what changed prints each figure's label."""
    found = _finding(texts)
    return " ".join(x.strip() for x in (found["observed"], found["explanation"]) if str(x).strip())


def _migrated(texts):
    """A finding of the shape before M52 in the three fields, where its read stood: the read becomes its observed."""
    if not isinstance(texts, dict) or any(f in texts for f in FINDING) or "read" not in texts:
        return texts
    out = {}
    for k, v in texts.items():
        out.update({"observed": v, "trend": "", "explanation": ""} if k == "read" else {k: v})
    return out


# --- what the writer fills --------------------------------------------------

def _latest(folder):
    days = sorted(p.stem for p in folder.path("history", "periods").glob("*.json")
                  if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.stem) and not load_json(p).get("rebuilt"))
    if not days:
        raise Refused("no period yet: run period first")
    return days[-1]


def load(root, date=None, kind="deck"):
    """(folder, date, study, period, the text of reports/<date>.<kind>.json or None)."""
    folder = Study(root)
    study = folder.study
    date = date or _latest(folder)
    path = folder.path("history", "periods", f"{date}.json")
    if not path.exists():
        raise Refused(f"no period for {date}: run period --date {date} first")
    period = load_json(path)
    if (period.get("replacements") or {}) != applied(study, date):
        raise Refused(f"the period of {date} was built before the replacement recorded in study.json was chosen or "
                      f"changed: run period --date {date} again")
    folder.require_runs([period], date)
    doc_path = folder.path("reports", f"{date}.{kind}.json")
    if not doc_path.exists():
        return folder, date, study, period, None
    try:
        return folder, date, study, period, json.loads(doc_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise Refused(f"{doc_path} is not valid JSON ({exc})") from None


def _earlier_fields(earlier):
    return {"date": earlier["date"], "actions_title": TODO, "now": [TODO for _ in earlier["actions"]]}


def _comparison_fields(doc, m):
    """`doc` with what the comparisons of `m` ask the writer for and it lacks: `changed` per project the deck draws a
    slide of what changed for, `earlier` for the deck before. The title and read an earlier version asked under `earlier`
    move to the first project's slide; a project whose buckets share no cell has no slide, so its texts go."""
    out = dict(doc)
    earlier = dict(out.get("earlier") or {})
    moved = {k: earlier.pop(k) for k in ("title", "read") if k in earlier}
    undrawn = {c["key"] for c in m.get("changed") or []} - {c["key"] for c in drawn_changes(m)}
    changed = {k: dict(v) if isinstance(v, dict) else v for k, v in (out.get("changed") or {}).items() if k not in undrawn}
    for n, c in enumerate(drawn_changes(m)):
        held = changed.setdefault(c["key"], {})
        if isinstance(held, dict) and not any(f in held for f in (*FINDING, "read")):
            held.setdefault("title", moved.get("title") if n == 0 and moved.get("title") else TODO)
            held.update(observed=moved.get("read") if n == 0 and moved.get("read") else TODO, trend=TODO, explanation="")
    out.pop("changed", None)
    if changed:
        out["changed"] = changed
    out.pop("earlier", None)
    if earlier:
        out["earlier"] = earlier
    elif m.get("earlier"):
        out["earlier"] = _earlier_fields(m["earlier"])
    return out


def migrated(doc):
    """A deck's text with each finding written before M52 in the three fields: the slides of what changed and of each
    block."""
    out = dict(doc)
    if isinstance(out.get("changed"), dict):
        out["changed"] = {k: _migrated(v) for k, v in out["changed"].items()}
    if isinstance(out.get("blocks"), dict):
        out["blocks"] = {k: [_migrated(s) for s in v] if isinstance(v, list) else v for k, v in out["blocks"].items()}
    return out


def _skeleton(date, m):
    slide = {"title": TODO, "observed": TODO, "trend": "", "explanation": "", "rows": "dimensions", "dimensions": [],
             "questions": [], "excerpts": [], "action": None}
    shown = present(m)
    compared = _comparison_fields({}, m)
    return {"schema": SCHEMA, "date": date, "same_audience": False, "by_market": False, "moved": {}, **compared,
            "opening": {"who": TODO, "questions": {b: TODO for b in shown}, "examples": {b: [] for b in shown}},
            "found": {"title": TODO, "block": shown[0] if len(shown) == 1 else TODO, "answers": {b: TODO for b in shown}},
            "actions_title": TODO,
            "actions": [{"class": TODO, "what": TODO, "why": TODO, "read_next": TODO, "block": TODO, "pages": []}],
            "blocks": {b: [dict(slide)] for b in shown},
            "sources": {"title": TODO, "read": TODO},
            "method": {"limits": [], "ask": [TODO]}}


def _listed_pages(pages):
    return ", ".join(f"{p} ({n})" for p, n in pages[:SITES_SHOWN])


def _plan(m, study, date, lang):
    """The figures the deck will draw, block by block, as the writer may cite them."""
    t = DECK[lang]

    def of(a, b):
        return f"{a} {t['of']} {b}"

    def rated(row):
        apart = (f", about a namesake {of(row['namesake'], row['judged'])} ("
                 + ", ".join(f"{label} {n}" for label, n in row["namesakes"].items()) + ")" if row.get("namesake") else "")
        return (f"favourable {of(row['bands']['4-5'], row['judged'])}, neutral {of(row['bands']['3'], row['judged'])}, "
                f"unfavourable {of(row['bands']['1-2'], row['judged'])}{apart}")
    out = [f"# Figures of the deck of {date}", "",
           "What the deck draws. The text may cite these figures as they stand here, and the figures of the sections "
           "that follow. Each question shows its block and its key. Favourable is a score of 4 or 5, neutral 3, unfavourable "
           "1 or 2: the deck says favourable, neutral and unfavourable, never the score.", ""]
    out += _provisional_plan(m)
    out += ["## Blocks", ""]
    provisional = set(m.get("provisional") or ())
    for key in present(m):
        block = m["blocks"][key]
        shown = "; ".join((f"{_figure_label(f)}: " if _figure_label(f) else "") + of(f["a"], f["b"]) for f in block["figures"])
        out += [f"### {key}: {shown}", ""]
        if key == "reach":
            ranked = not any(r["project"] in provisional for r in block["rows"])
            if ranked and len(block["rows"]) > 1 and m["monitored"] and not any(f.get("market") for f in block["figures"]):
                out += ["Each topic below has its own position. When the topics are different markets (cities, regions, "
                        "customer segments), set `by_market` to true: the card then draws one position per topic, since a "
                        "position over all of them adds a market where the subject leads to one where it is absent.", ""]
            for f in block["figures"]:
                if f["rivals"]:
                    where = f" ({_figure_label(f)})" if _figure_label(f) else ""
                    rivals = (f["rivals"] if ranked else
                              [(label, dict(f["rivals"]).get(label, 0)) for label in m["monitored"]])
                    out.append(f"Compared on the same answers{where}: {m['subject']} {of(f['a'], f['b'])}, "
                               + ", ".join(f"{label} {of(n, f['b'])}" for label, n in rivals)
                               + (f". Position: {of(f['rank'], f['names'])} names monitored." if ranked else "."))
            out.append("")
        for row in block["rows"]:
            a, b = _measure(key, row)
            line = f"- {row['project']} / {row['label']}: {of(a, b)}"
            if key == "reach" and row["foils"]:
                line += "; competitors named: " + ", ".join(f"{label} {of(n, row['given'])}" for label, n in row["foils"])
                if row["project"] not in provisional:
                    line += f"; position {of(_rank(row['named'], row['rivals']), len(m['monitored']) + 1)}"
            if key == "reach" and row.get("former"):
                pages = ", ".join(f"{page} ({n})" for page, n in row["former_pages"]) or "none"
                line += f"; only by a former name ({', '.join(m['former'])}): {of(row['former'], row['given'])}; pages they cite: {pages}"
            if key == "description":
                line += "; " + rated(row)
            if key == "facts":
                line += (f"; of which beside an old figure {of(row['both'], row['current'])}; old figure only {of(row['outdated'], row['given'])}, "
                         f"not stated {of(row['silent'], row['given'])}")
                if row["outdated"]:
                    pages = "; ".join(f"{kind}: {_listed_pages(found)}" for kind, found in row["telling"].items() if found)
                    line += f"; pages cited by the answers with the old figure and hardly ever by today's: {pages or 'none'}"
            out.append(line)
        rows = {r["key"]: r for r in block["questions"]}
        out += ["", "Questions (key, topic, text, figure):"]
        placed = block["placed"] if key != "facts" else [{"key": r["key"], "text": r["label"], "dimension": r["dimension"]}
                                                         for r in block["questions"]]
        for q in placed:
            row = rows.get(q["key"])
            shown = (": " + of(*_measure(key, row))) if row else ""
            if row and key == "description":
                shown += f"; {rated(row)}"
            out.append(f"- {q['key']} ({q['dimension']}): «{q['text']}»{shown}")
        s = block["sources"]

        def other(d):
            name = _namesake(d["domain"], m)
            return f"; another organisation named {name}, not the subject" if name else ""

        def listed(domains, others=False):
            return ", ".join(f"{d['domain']} ({d['answers']}{other(d) if others else ''})" for d in domains) or "none"

        def counted(domains):
            return ", ".join(f"{d['domain']} ({d['answers']}, of which {d['naming']} name the subject{other(d)})"
                             for d in domains) or "none"
        if key == "facts":
            # The facts block counts the answers stating a fact, which its questions' blocks already count by source.
            out.append("")
            continue
        # Without a foil's domains no site is told a competitor's: the deck draws no such count, and neither does this.
        foil = f"{s['foil']} competitors' pages, " if m["foil_sites"] else ""
        out += ["", f"Sources: of {s['answers']} answers, {s['owned']} cite the subject's pages, {foil}{s['third']} other sites, "
                       f"{s['third_only']} only other sites.",
                f"other sites cited most: {counted(s['third_domains']) if key == 'reach' else listed(s['third_domains'], True)}",
                "other pages cited most: " + ", ".join(f"{p} ({n})" for p, n in s["third_pages"])]
        out += [f"competitors' domains cited most: {listed(s['foil_domains'])}"] * m["foil_sites"]
        reviews = s.get("reviews") or {}
        if reviews.get("answers"):
            naming = f", {reviews['naming']} of which name the subject" if key == "reach" else ""
            out.append(f"review sites: {', '.join(reviews['domains'])} ({reviews['answers']} answers cite at least one{naming})")
        out.append("")
    out += _namesake_plan(m, of)
    if m["replaced"]:
        out += ["## Facts a later record replaces", "",
                "These questions count by rating, in their block. Their terms no longer say what is current: never write one "
                "as current, and take no action on it.", ""]
        out += [f"- «{r['question']}»: {r['fact']} ({r['date']}), replaced by: {r['later']} ({r['later_date']})"
                for r in m["replaced"]]
        out.append("")
    out += _comparison_plan(m, of)
    earlier = m.get("earlier")
    if earlier:
        out += [f"## The actions of the deck of {earlier['date']}", "",
                "The actions of that deck and the figure each said to read next. Fill `earlier.now`, one per action, with the "
                "same figure on this period. Never say an action moved a figure: the deck does not know whether the reader "
                "acted.", ""]
        out += [f"{n}. {a['what']}. Figure then: {a['then']}" for n, a in enumerate(earlier["actions"], 1)]
        out.append("")
    return out


def _provisional_plan(m):
    """The figures file's note on the projects whose bucket holds PROVISIONAL_RUNS runs or fewer."""
    runs = {r["name"]: r["runs"] for r in m.get("method") or [] if r.get("provisional")}
    if not runs:
        return []
    listed = ", ".join(f"{name} ({n} run{'s' * (n != 1)})" for name, n in runs.items())
    return ["## Provisional", "",
            f"The bucket is provisional, {labels.PROVISIONAL_RUNS} runs or fewer, for: {listed}. One answer more or less reorders their "
            "questions, assistants and competitors, so the deck gives no position and lists the competitors in the "
            "study's order, and check refuses a word that ranks them (best, worst, strongest, weakest, first, last, leads, "
            "trails). Give each figure in the order of the questions.", ""]


def _comparison_plan(m, of):
    """The figures of the slides of what changed, project by project, as `record` holds them, and the sites cited in one
    period and not the other, which an explanation may name."""
    if not m.get("changed"):
        return []
    out = ["## Compared with the bucket before", "",
           "One slide per project below whose two buckets share answers: a chart of the mean rating of each maker's answers "
           "over the buckets in history, and a table of both buckets' figures on the answers they share (the same model, "
           "question and rating criteria), each question and assistant weighing the same, with their difference and its "
           "label. A row is labelled changed when the 95% interval of the difference lies beyond the study's margin, stable "
           "when it lies within it, cannot tell otherwise, and provisional when a bucket holds "
           f"{labels.PROVISIONAL_RUNS} runs or fewer. Fill `changed.<project key>`: `title`; `observed`, what the chart "
           "and the table show; `trend`, the label of the figure `observed` names, as written here (changed, stable, "
           "cannot tell, provisional), or empty; `explanation`, empty or which of the sites listed under the project "
           "entered or left the sources. A title that gives figures says what the comparison shows for them, in a word of "
           "their label: which way a changed figure moved, that a stable one held, that a cannot tell one cannot be told "
           "from no change, that a provisional one rests on too few runs. A provisional title, or its `observed`, names the "
           "runs of the bucket that holds too few, as `runs compared` gives them (\"a gap one October run cannot "
           "confirm\"). A word saying a figure rose, fell, improved or worsened passes only with the trend changed. Counts "
           "of either bucket may be cited as listed here, an assistant's included (\"Acme Chat: 49 of 49, against 17 of 25 "
           "in October\"). A block slide fills the same three fields; its trend is a label of the topics it draws, under "
           "`dimensions`, or empty.", ""]
    for c in m["changed"]:
        then, now = _bucket_words(c["before"], "en"), _bucket_words(c["bucket"], "en")
        out += [f"### {c['key']} ({c['name']}): {now} against {then}", "",
                f"- shared: {of(*c['models'])} assistants, {of(*c['questions'])} questions"]
        if not c["none"]:
            out.append(f"- runs compared: {_runs_compared(c)}")
        if c["none"]:
            out += [f"- nothing is compared: {'the assistants are different models' if c['none'] == 'models' else 'no question was asked and rated the same way'} in both. The deck draws no slide of what changed for it, and the opening says so.", ""]
            continue
        for metric in METRICS:
            f = _row_figure(c, metric)
            if f:
                a, b, diff = _shown_pair(metric, f, "en")
                out.append(f"- {metric}: {a} in {then}, {b} in {now}, difference {diff}; "
                           + _label_words(c["headlines"].get(metric), DECK["en"]))
        for name, found in (c.get("dimensions") or {}).items():
            out.append(f"- topic {name}: " + "; ".join(f"{metric} {_label_of(h)}" for metric, h in found.items() if h))
        for model, sides in c["assistants"].items():
            parts = [f"{_model_name(model, m['names'])}:"]
            for side, when in (("before", then), ("bucket", now)):
                n = sides.get(side) or {}
                if n.get("answers"):
                    parts.append(f"{when} naming the subject {of(n['present'], n['answers'])}, favourable "
                                 f"{of(n['favourable'], n['judged'])}"
                                 + (f", today's figure {of(n['current'], n['stating'])}" if n.get("stating") else "") + ";")
            out.append("- " + " ".join(parts).rstrip(";"))
        for kind, said in (("new", "entered the sources (cited by 2 answers or more now, none before)"),
                           ("lost", "left the sources (cited by 2 answers or more before, none now)")):
            sites = sorted({d["domain"] for d in (m.get("cited") or {}).get(kind) or [] if d.get("project") == c["key"]})
            out.append(f"- sites that {said}: {', '.join(sites) or 'none'}")
        out.append("")
    return out


def _runs_compared(c):
    """Each bucket's runs on the answers both buckets share, the bucket before first: "October 2026: 1 run; November
    2026: 3 runs"."""
    return "; ".join(f"{_bucket_words(c[side], 'en')}: {n} run{'s' * (n != 1)}"
                     for side, n in (("before", c["runs"]["before"]), ("bucket", c["runs"]["bucket"])))


def _label_words(h, t):
    """A headline's label as the slide of what changed writes it: provisional when a bucket holds too few runs."""
    if not h:
        return ""
    if h["provisional"]:
        return t["provisional"].format(runs=labels.PROVISIONAL_RUNS)
    return t["labels"][h["label"]]


def _namesake_plan(m, of, shown=2):
    """The answers about a namesake, question by question, with the sentence of a few that marks the namesake."""
    rows = [r for r in m["blocks"]["description"]["questions"] if r.get("namesake")]
    if not rows:
        return []
    reader = Reader({"subject": {"namesakes": m["namesakes"]}})
    out = ["## Answers about a namesake", "",
           "Answers to a question on the subject that describe another organisation with its name. The deck draws them as a "
           "part of the bar of their own, apart from the favourable, neutral and unfavourable answers, which count the answers "
           "about the subject; all the answers stay the base of every x of y. Give their count where the reader needs it, "
           "and never write that the measure is wrong or unreliable.", ""]
    for row in rows:
        out.append(f"- {row['key']} «{row['label']}»: {of(row['namesake'], row['judged'])} about a namesake ("
                   + ", ".join(f"{label} {n}" for label, n in row["namesakes"].items()) + ")")
        about = [r for r in m["answers_of"][row["key"]] if r.get("namesake") and r["score"] is not None]
        out += [f"  - {_assistant(r['model'], m['names'])}: «{reader.namesake_sentence(r['answer'], r['namesake'], r.get('sources') or ())}»"
                for r in about[:shown]]
    return out + [""]


def _without_answers(material):
    """The material with each answer and its heading taken out."""
    out, inside = [], False
    for line in material.splitlines():
        if line == "~~~~":
            inside = not inside
        elif not inside and not (line.startswith("**") and ", sources: " in line) and not line.startswith("Each answer is between"):
            if line or (out and out[-1]):
                out.append(line)
    return out


def _figures_file(folder, study, date, m, lang, extra=()):
    """history/deck/<date>.figures.md: the figures the deck draws, the lines of `extra`, then the material without the
    answers."""
    material = folder.path("history", "material", f"{date}.md")
    if not material.exists():
        raise Refused(f"no material for {date}: run period --date {date} first")
    figures = folder.path("history", "deck", f"{date}.figures.md")
    figures.parent.mkdir(exist_ok=True)
    lines = _plan(m, study, date, lang) + list(extra) + _without_answers(material.read_text(encoding="utf-8"))
    write_text(figures, "\n".join(lines) + "\n")
    return figures


def write(root, date=None):
    """The figures file and, the first time, the deck's text to fill. A second run keeps what is written, reads its
    `moved` and `same_audience`, and adds what a comparison asks for and the text lacks: `changed` for a project whose
    bucket before holds answers, `earlier` when a deck before this one has become final."""
    folder, date, study, period, doc = load(root, date)
    require_language(study)
    missing = missing_answers(study)
    if missing:
        raise Refused("the deck needs the operator's answers to:\n  " + "\n  ".join(missing))
    lang = study["report_language"]
    m = build_model(folder, study, period, doc)
    path = folder.path("reports", f"{date}.deck.json")
    if doc is None:
        path.parent.mkdir(exist_ok=True)
        write_json(path, _skeleton(date, m))
    elif _comparison_fields(migrated(doc), m) != doc:
        write_json(path, _comparison_fields(migrated(doc), m))
    figures = _figures_file(folder, study, date, m, lang)
    blocks = ", ".join(f"{b} ({len(m['blocks'][b]['questions' if b == 'facts' else 'placed'])} questions)" for b in present(m))
    notes = folder.path("history", "deck", f"{date}.notes.md")
    earlier = f" Notes of an earlier session: {notes}. Read them first." if notes.exists() else ""
    return (f"Blocks: {blocks}. Figures: {figures}. To fill: {path}, {path.read_text(encoding='utf-8').count(TODO)} texts "
            f"left.{_unsited(m)}{earlier}")


def _unsited(m):
    """The operator's line on the foils without domains, whose sites the deck cannot tell from a third party's."""
    if not m["foils_without_domains"]:
        return ""
    column = "" if m["foil_sites"] else ", and the sources slide draws no column of competitors' pages"
    return (f" Foils with no domains in study.json: {', '.join(m['foils_without_domains'])}. Their sites are counted among "
            f"the third parties{column}. Add their domains (foils[].domains) to count them apart.")


# --- the check --------------------------------------------------------------

def _texts(doc):
    """(field, limit name, text) of every text of the deck the reader gets, excerpts apart."""
    opening = doc.get("opening") or {}
    yield "opening who", "who", opening.get("who") or ""
    for key, question in (opening.get("questions") or {}).items():
        yield f"opening question {key}", "question", question
    found = doc.get("found") or {}
    yield "found title", "title", found.get("title") or ""
    for key, answer in (found.get("answers") or {}).items():
        yield f"found answer {key}", "answer", answer
    yield "actions title", "title", doc.get("actions_title") or ""
    for n, a in enumerate(doc.get("actions") or [], 1):
        for field in ("what", "why", "read_next"):
            yield f"action {n} {field}", field, a.get(field) or ""
    for key, texts in (doc.get("changed") or {}).items():
        texts = texts if isinstance(texts, dict) else {}
        yield f"changed {key} title", "title", texts.get("title") or ""
        yield f"changed {key} read", "read", _read(texts)
    earlier = doc.get("earlier") or {}
    if "actions_title" in earlier:
        yield "earlier actions_title", "title", earlier["actions_title"] or ""
    for n, text in enumerate(earlier.get("now") or [], 1):
        yield f"earlier action {n} now", "read_next", text
    for key, slides in (doc.get("blocks") or {}).items():
        for slide in slides:
            yield f"{key} title", "title", slide.get("title") or ""
            yield f"{key} read", "read", _read(slide)
    sources = doc.get("sources") or {}
    yield "sources title", "title", sources.get("title") or ""
    yield "sources read", "read", sources.get("read") or ""
    method = doc.get("method") or {}
    for text in method.get("limits") or []:
        yield "method limit", "limit", text
    for text in method.get("ask") or []:
        yield "method question", "ask", text


def _competitor_sites(doc, study):
    """A competitor's own site is no place to act on: the reader can ask third parties, not rivals."""
    domains = [d for f in study.get("foils") or [] for d in f.get("domains") or []]
    return [f"action {n} sends the reader to {d}, a competitor's site: name the third parties' pages the answers cite"
            for n, a in enumerate(doc.get("actions") or [], 1) for d in domains
            if re.search(r"(?<![\w-])" + re.escape(d) + r"(?![\w-])", a.get("what") or "")]


def _opening(doc, m):
    """What the first slides need: who asks, the question each block answers, a real question for each, the answer."""
    problems = []
    opening, found = doc.get("opening") or {}, doc.get("found") or {}
    questions, answers, examples = (opening.get("questions") or {}), (found.get("answers") or {}), (opening.get("examples") or {})
    for key in present(m):
        if not (questions.get(key) or "").strip().endswith("?"):
            problems.append(f"opening question {key} is the question this block answers, in the reader's words: end it with ?")
        if re.search(r"\d", questions.get(key) or ""):
            problems.append(f"opening question {key} holds a count: the card draws it")
        if not (answers.get(key) or "").strip():
            problems.append(f"found answer {key} is missing: answer the opening's question in one sentence")
        chosen = examples.get(key) or []
        if not 1 <= len(chosen) <= MAX_EXAMPLES:
            problems.append(f"opening example of {key}: give one question key, {len(chosen)} given")
        known = {r.get("key") for r in m["blocks"][key]["questions"]}
        problems += [f"opening example {k} is not a question of block {key}" for k in chosen if k not in known]
    problems += [f"{key} has no question in this period: remove it from opening and found"
                 for key in set(questions) | set(answers) if key not in present(m)]
    return problems


def _comparison(doc, m):
    """The slides of what changed and of the earlier actions: a title and an observed for each project the deck draws a
    slide of what changed for, a figure for each action of the deck before, and no cause."""
    problems = []
    changed = doc.get("changed") or {}
    keys = [c["key"] for c in drawn_changes(m)]
    unshared = {c["key"] for c in m.get("changed") or []} - set(keys)
    for key in keys:
        texts = changed.get(key) if isinstance(changed.get(key), dict) else {}
        if not ((texts.get("title") or "").strip() and _finding(texts)["observed"].strip()):
            problems.append(f"changed {key} title and observed are missing: they say what the chart and the table of {key} "
                            "show")
    problems += [f"changed {key} is filled and the two periods of {key} share no answer asked and rated the same way: the "
                 "deck draws no slide of what changed for it, and the opening says so; remove it"
                 for key in changed if key in unshared]
    problems += [f"changed {key} is filled and the period compares no bucket before for it: remove it"
                 for key in changed if key not in keys and key not in unshared]
    earlier, before = doc.get("earlier"), m.get("earlier")
    if earlier and ("title" in earlier or "read" in earlier):
        problems.append("earlier title and read are now `changed.<project key>`, one per project: run deck again, which "
                        "moves them")
    if not before:
        if earlier:
            problems.append("`earlier` is filled and no deck with actions comes before this one: remove it")
    elif not earlier:
        problems.append(f"the deck of {before['date']} comes before this one: run deck again and fill `earlier`")
    else:
        if earlier.get("date") != before["date"]:
            problems.append(f"earlier date is {earlier.get('date')} and the deck before this one is of {before['date']}")
        now = earlier.get("now") or []
        if len(now) != len(before["actions"]):
            problems.append(f"{len(before['actions'])} earlier action(s) and {len(now)} figures in earlier now: give one for each")
        problems += [f"earlier action {n} now carries no figure" for n, text in enumerate(now, 1) if not re.search(r"\d", text)]
    told = [(f"changed {k} {f}", text) for k, v in changed.items() if isinstance(v, dict)
            for f, text in (("title", v.get("title") or ""), ("read", _finding(v)["observed"]))]
    told += [("earlier actions_title", (earlier or {}).get("actions_title") or "")]
    told += [("earlier now", t) for t in (earlier or {}).get("now") or []]
    return problems + [f"{field} gives a cause ({found.group(0)}): the deck shows the figures of two periods, and does not "
                       "know why they moved" for field, text in told for found in CAUSED.finditer(text)]


def _label_of(h):
    """The label a headline of `record` carries, as a finding's trend copies it."""
    return "provisional" if h.get("provisional") else h.get("label")


NUMBER = re.compile(r"\d+(?:[.,]\d+)?\s?%?")


def _number(text):
    return text.replace(",", ".").replace(" ", "")


def _given_labels(text, c):
    """The labels of the figures of comparison `c` that `text` gives, found by the values its table shows."""
    given = {_number(n) for n in NUMBER.findall(text or "")}
    held = {metric: h for metric, h in (c.get("headlines") or {}).items() if h}
    return {_label_of(h) for metric, h in held.items() if {_number(v) for v in _shown_pair(metric, h, "en")[:2]} & given}


def _named_labels(text, c):
    """The labels of the figures of comparison `c` that `text` gives; the labels of all its figures when the text gives
    none of them."""
    return _given_labels(text, c) or {_label_of(h) for h in (c.get("headlines") or {}).values() if h}


def _unsure_cut(text):
    """`text` without its clauses of cannot tell, whose words of another state say nothing of their own."""
    return STATE_WORD[labels.CANNOT_TELL].sub(" ", text)


def _said_states(text):
    """[(state, word)] of each word of `STATES` that `text` holds outside a quotation. A clause of cannot tell is read as
    that alone, and a stable phrase ("has not changed") is read before the words of a change."""
    text, said = QUOTES.sub(" ", text or ""), []
    for state in (labels.CANNOT_TELL, labels.STABLE, PROVISIONAL, labels.CHANGED):
        said += [(state, w.group(1)) for w in STATE_WORD[state].finditer(text)]
        text = STATE_WORD[state].sub(" ", text)
    return said


def _gives_figures(text):
    """Whether `text` gives a figure check reads: a percentage, a decimal or a count of x of y."""
    text = QUOTES.sub(" ", text or "")
    return bool(PERCENT.search(text) or DECIMAL.search(text) or COUNT.search(text))


def _state_problems(doc, m, lang):
    """The slides of what changed say what each comparison shows. A title that gives figures holds a word of the label of
    each figure it names (`STATES`), or, when it names none of the table's, of a label of the project's figures; the title
    and observed hold no word of a state the label of the figures they name is not; a count of runs is one of the two
    buckets'. A word saying a figure moved is `_finding_problems`'s."""
    problems, changed, say = [], doc.get("changed") or {}, SAY_STATE.get(lang) or SAY_STATE["en"]
    for c in drawn_changes(m):
        texts = changed.get(c["key"])
        if not isinstance(texts, dict):
            continue
        found, where = _finding(texts), f"changed {c['key']}"
        runs = f"the runs compared are {_runs_compared(c)}" if c.get("runs") else ""
        fields = (("title", texts.get("title") or ""), ("observed" if found["trend"] is not None else "read", found["observed"]))
        for field, text in fields:
            named = sorted(x for x in _named_labels(text, c) if x)
            fits, shown = {s for x in named for s in FITS[x]}, " or ".join(f'"{x}"' for x in named)
            for state, word in _said_states(text):
                if named and state not in fits and not TREND_WORD.fullmatch(word):
                    problems.append(f"{where} {field} says {word!r}, a word for {state}, and the figures file labels the "
                                    f"figure it names {shown}: write " + " or ".join(say[x] for x in named))
            for count in RUN_COUNT.finditer(text):
                n = int(count.group(1)) if count.group(1).isdigit() else 1
                if c.get("runs") and n not in c["runs"].values():
                    problems.append(f"{where} {field} gives {n} run{'s' * (n != 1)}, and {runs}: give one of those")
        title = texts.get("title") or ""
        if not _gives_figures(title):
            continue
        said = {state for state, _ in _said_states(title)}
        given = sorted(x for x in _given_labels(title, c) if x)
        every = sorted(x for x in _named_labels(title, c) if x)
        missing = ([x for x in given if not FITS[x] & said] if given
                   else every if every and not any(FITS[x] & said for x in every) else [])
        problems += [f"{where} title gives figures and does not say what the comparison shows: the figures file labels "
                     f"{'them' if given else 'its figures'} \"{x}\", so write {say[x]}" + (f"; {runs}" if x == PROVISIONAL and runs else "")
                     for x in missing]
    return problems


def _findings_of(doc, m):
    """(where, texts, the labels its trend may copy, the keys of its projects) of each finding of the deck: the slide of
    what changed of each project the deck draws one for, and each slide of each block, whose trend copies a label of the
    topics it draws. A finding written before M52 (`read`, no trend) may say a figure moved where any figure it may name
    is labelled changed, as M49 allowed."""
    out, changed = [], doc.get("changed") or {}
    for c in drawn_changes(m):
        texts = changed.get(c["key"])
        if isinstance(texts, dict):
            found = _finding(texts)
            allowed = (_named_labels(found["observed"], c) if found["trend"] is not None
                       else {_label_of(h) for h in (c.get("headlines") or {}).values() if h})
            out.append((f"changed {c['key']}", texts, allowed, [c["key"]]))
    by_name = {c["name"]: c for c in m.get("changed") or []}
    for key, slides in (doc.get("blocks") or {}).items():
        if key not in (m.get("blocks") or {}) or not isinstance(slides, list):
            continue
        for n, slide in enumerate(s for s in slides if isinstance(s, dict)):
            rows = rows_of(key, m["blocks"][key], slide)
            allowed = {_label_of(h) for r in rows for d in _dimensions(r)
                       for h in ((by_name.get(r["project"]) or {}).get("dimensions") or {}).get(d, {}).values() if h}
            out.append((f"{key} slide {n + 1}", slide, allowed, [(m.get("keys") or {}).get(r["project"]) for r in rows]))
    return out


def _same_site(a, b):
    return a == b or a.endswith("." + b) or b.endswith("." + a)


def _finding_problems(doc, m):
    """Each finding's three fields: a trend that is the record's label of the figure the finding names, or none; a word
    saying a figure moved only where that label is changed; an explanation naming only cited sources that entered or
    left between the two periods, and no cause."""
    problems, cited = [], m.get("cited") or {}
    for where, texts, allowed, keys in _findings_of(doc, m):
        found = _finding(texts)
        trend, part = found["trend"], "observed" if found["trend"] is not None else "read"
        if trend not in (None, "", *TRENDS):
            problems.append(f"{where} trend is {trend!r}: copy the label the figures file gives the figure it names "
                            f"({', '.join(TRENDS)}), or leave it empty")
        elif trend and trend not in allowed:
            problems.append(f"{where} trend is {trend!r} and the record labels the figure it names "
                            f"{' or '.join(sorted(x for x in allowed if x)) or 'nothing'}: copy that label, or leave it empty")
        if not (trend == labels.CHANGED if trend is not None else labels.CHANGED in allowed):
            for field, text in (("title", texts.get("title") or ""), (part, found["observed"]),
                                ("explanation", found["explanation"])):
                problems += [f"{where} {field} says a figure moved ({w.group(0)}) and its trend is not changed: give both "
                             "figures with no direction" for w in TREND_WORD.finditer(_unsure_cut(text))]
        explanation = found["explanation"].strip()
        if not explanation:
            continue
        problems += [f"{where} explanation gives a cause ({w.group(0)}): it says only which cited sources entered or left "
                     "between the two periods" for w in CAUSAL_WORD.finditer(explanation)]
        sites = sorted({d["domain"] for kind in ("new", "lost") for d in cited.get(kind) or [] if d.get("project") in keys})
        named = [d.group(1).lower() for d in DOMAIN.finditer(explanation)]
        if not named:
            problems.append(f"{where} explanation names no site: it says which cited sources entered or left, or stays empty")
        problems += [f"{where} explanation names {d}, which no answer cites in one period and two or more cite in the other "
                     f"({', '.join(sites) or 'none'}): name only the sites that entered or left"
                     for d in named if not any(_same_site(d, x) for x in sites)]
    return problems


def _ranked(doc, m):
    """On a bucket of PROVISIONAL_RUNS runs or fewer, the words that order its project's questions, assistants and
    competitors, outside a quotation: one answer more or less reorders them."""
    provisional, blocks = set(m.get("provisional") or []), m.get("blocks") or {}
    if not provisional:
        return []

    def touches(rows):
        return any(r["project"] in provisional for r in rows)
    found, texts = doc.get("found") or {}, []
    if any(touches(blocks[k]["rows"]) for k in present(m)):
        texts.append(("found title", found.get("title") or ""))
    texts += [(f"found answer {k}", a or "") for k, a in (found.get("answers") or {}).items()
              if k in blocks and touches(blocks[k]["rows"])]
    names = {c["key"]: c["name"] for c in m.get("changed") or []}
    texts += [(f"changed {k} {f}", text) for k, v in (doc.get("changed") or {}).items()
              if isinstance(v, dict) and names.get(k) in provisional
              for f, text in (("title", v.get("title") or ""), ("read", _read(v)))]
    for key, slides in (doc.get("blocks") or {}).items():
        for slide in (slides if key in blocks and isinstance(slides, list) else []):
            if isinstance(slide, dict) and touches(rows_of(key, blocks[key], slide)):
                texts += [(f"{key} title", slide.get("title") or ""), (f"{key} read", _read(slide))]
    return rank_words(texts)


def rank_words(texts):
    """What check says of each word of (field, text) that ranks, outside a quotation, on a provisional bucket."""
    return [f"{field} ranks ({w.group(0)}) from a bucket of {labels.PROVISIONAL_RUNS} runs or fewer, where one answer more "
            "or less reorders the questions, assistants and competitors: give their figures in the order of the questions"
            for field, text in texts for found_in in (RANKING, RANKED) for w in found_in.finditer(QUOTES.sub(" ", text))]


def _structure(doc, m):
    """The actions and what supports them, the slides of each block, and the deck's length."""
    problems = _opening(doc, m)
    blocks, actions = doc.get("blocks") or {}, doc.get("actions") or []
    if not actions:
        problems.append("the deck has no action")
    if len(actions) > MAX_ACTIONS:
        problems.append(f"{len(actions)} actions: a deck holds at most {MAX_ACTIONS}")
    for key, value in (doc.get("moved") or {}).items():
        if value != "description":
            problems.append(f"question {key} moved to {value}: a question can move only to description")
        if not any(q["key"] == key and not q["names_subject"] for q in m["blocks"]["description"]["placed"]):
            problems.append(f"question {key} is moved, and only a question naming no subject can be")
    for key in present(m):
        block = m["blocks"][key]
        slides = blocks.get(key) or []
        if not slides:
            problems.append(f"block {key} has no slide")
        known = {d for r in block["rows"] for d in _dimensions(r)}
        room = _block_room(block)
        if len(slides) > room:
            problems.append(f"block {key} has {len(slides)} slides: a block holds at most {room}"
                            + (f", {MAX_BLOCK_SLIDES + 1} above {MANY_TOPICS} topics" if room == MAX_BLOCK_SLIDES else ""))
        shown = set()
        keys = {r.get("key") for r in block["questions"]}
        for slide in slides:
            for name in slide.get("dimensions") or []:
                if name not in known:
                    problems.append(f"block {key}: {name} is not one of its dimensions ({', '.join(sorted(known))})")
            problems += [f"block {key}: question {k} is not one of its questions" for k in slide.get("questions") or []
                         if k not in keys]
            rows = rows_of(key, block, slide)
            shown |= {d for r in rows for d in _dimensions(r)}
            if len(rows) > MAX_ROWS:
                problems.append(f"a slide of block {key} draws {len(rows)} rows, at most {MAX_ROWS}: "
                                "split them over its slides with `dimensions`")
            excerpts = slide.get("excerpts") or []
            room = MAX_ONE_ROW_EXCERPTS if len(rows) == 1 else MAX_EXCERPTS
            if len(excerpts) > room:
                problems.append(f"a slide of block {key} holds more than {room} excerpts")
            elif len(excerpts) > MAX_EXCERPTS and len({e.get("assistant") for e in excerpts}) < len(excerpts):
                problems.append(f"a slide of block {key} draws one row and holds {len(excerpts)} excerpts: give them "
                                "each from a different assistant, or keep two")
            if slide.get("action") is not None and not slide.get("excerpts"):
                problems.append(f"the slide of block {key} supporting action {slide['action']} shows no answer: "
                                "give an excerpt of what the action rests on")
            if key == "description" and not slide.get("excerpts"):
                problems.append("a slide of block description shows no answer: a reader asks what a favourable answer says, "
                                "so give an excerpt of the kind its title speaks of")
            if slide.get("action") is not None and not 1 <= slide["action"] <= len(actions):
                problems.append(f"a slide of block {key} supports action {slide['action']}, which the deck does not have")
        missing = known - shown
        if slides and missing:
            problems.append(f"block {key}: no slide draws {', '.join(sorted(missing))}")
    problems += [f"block {key} has no question in this period: remove it" for key in blocks if key not in present(m)]
    for n, a in enumerate(actions, 1):
        if a.get("class") not in CLASSES:
            problems.append(f"action {n}: class {a.get('class')!r} is not one of {', '.join(CLASSES)}")
        if a.get("block") not in present(m):
            problems.append(f"action {n}: block {a.get('block')!r} is not one of {', '.join(present(m))}")
        elif not any(s.get("action") == n for s in blocks.get(a["block"]) or []):
            problems.append(f"action {n} has no evidence slide: set `action` on a slide of block {a['block']}")
        for field in ("why", "read_next"):
            if not re.search(r"\d", a.get(field) or ""):
                problems.append(f"action {n}: {field} carries no figure")
    about = (doc.get("found") or {}).get("block")
    if about not in present(m):
        problems.append(f"found.block {about!r} is not one of {', '.join(present(m))}: name the block the found title is about")
    elif actions and actions[0].get("block") != about:
        problems.append(f"the first action is of block {actions[0].get('block')} and the found title is about {about}: "
                        "the reader of the title looks for its action first, so put first an action of that block")
    count = 4 + sum(len(s) for s in blocks.values()) + bool(_any_sources(m)) + 1
    ceiling = MAX_SLIDES + sum(len(blocks.get(k) or []) > MAX_BLOCK_SLIDES for k in present(m)
                               if _block_room(m["blocks"][k]) > MAX_BLOCK_SLIDES)
    if count > ceiling:
        problems.append(f"the deck has {count} slides before the list of questions, at most {ceiling}")
    return problems


def _block_room(block):
    """The slides a block may hold: one more above MANY_TOPICS topics, so no title lists most of them."""
    return MAX_BLOCK_SLIDES + (len({d for r in block["rows"] for d in _dimensions(r)}) > MANY_TOPICS)


def _ranks(doc, key, slide):
    """Whether a slide draws the presence ranking: the first slide of presence does."""
    return key == "reach" and slide is next(iter((doc.get("blocks") or {}).get("reach") or []), None)


def _drawn(key, block, slide, ranking=False):
    """The x of y a slide shows: its chart and the dimensions of the questions it draws. The block's figure counts only
    on a slide drawing the whole block, or the `ranking` of presence: over part of it, the reader looks for that figure
    and cannot find it."""
    rows = rows_of(key, block, slide)
    dimensions = set() if slide.get("questions") else {d for r in rows for d in _dimensions(r)}
    seen = set()
    if dimensions >= {d for r in block["rows"] for d in _dimensions(r)}:
        seen = {(f["a"], f["b"]) for f in block["figures"]}
        seen.add(tuple(sum(f[k] for f in block["figures"]) for k in ("a", "b")))
        seen |= {(n, f["b"]) for f in block["figures"] for _, n in f.get("rivals") or []}
    if ranking:
        # The ranking draws the subject's count and the names' beside it, for a figure that is not one market's.
        for f in block["figures"]:
            if f.get("rivals") and not f.get("market"):
                seen |= {(f["a"], f["b"])} | {(n, f["b"]) for _, n in f["rivals"]}
    for row in rows + [r for r in block["rows"] if set(_dimensions(r)) & dimensions]:
        seen.add(_measure(key, row))
        seen |= {(n, row["judged"]) for n in [*row["bands"].values(), row.get("namesake") or 0]} if key != "facts" else set()
        seen |= {(n, row["given"]) for _, n in row.get("foils") or []}
        seen |= {(row.get(part), row["given"]) for part in ("outdated", "silent", "former")}
        seen |= {(n, row.get("outdated")) for _, n in _pages_shown(row)}
    return seen


def _undrawn(doc, m):
    """A figure over a chart is what the reader looks for in that chart."""
    problems = []
    for key, slides in (doc.get("blocks") or {}).items():
        if key not in m["blocks"]:
            continue
        for slide in slides:
            seen = _drawn(key, m["blocks"][key], slide, _ranks(doc, key, slide))
            problems += [f"{key} {field} cites {c.group(0)}, which its chart does not draw: draw the question with "
                         "`questions`, draw fewer dimensions, or leave the figure out"
                         for field, text in (("title", slide.get("title") or ""), ("read", _read(slide)))
                         for c in COUNT.finditer(text)
                         if (pair := (int(c.group(1)), int(c.group(4)))) not in seen
                         and pair not in _tied_to_sites(text, m)]
    return problems


def _why_drawn(doc, m):
    """An action's reason is what the reader goes to its slide to see."""
    problems = []
    for n, action in enumerate(doc.get("actions") or [], 1):
        key = action.get("block")
        slide = next((s for s in (doc.get("blocks") or {}).get(key) or [] if s.get("action") == n), None)
        if slide is None or key not in m["blocks"]:
            continue
        why = action.get("why") or ""
        seen = _drawn(key, m["blocks"][key], slide, _ranks(doc, key, slide)) | _tied_to_sites(why, m)
        cited = [(int(c.group(1)), int(c.group(4))) for c in COUNT.finditer(why)] + [(0, int(c.group(1))) for c in NONE_OF.finditer(why)]
        problems += [f"action {n} gives {a} of {b} as its reason, and its slide does not draw it: draw that question, "
                     "or give the reason its slide shows" for a, b in cited if (a, b) not in seen]
    return problems


def _any_sources(m):
    return any(m["blocks"][b]["sources"]["with_sources"] for b in present(m))


def _thin(key, row):
    """A question with too few answers for a finding of its own."""
    return bool(row.get("key")) and (_measure(key, row)[1] or 0) < MIN_ANSWERS


def rows_of(key, block, slide):
    """The rows a slide draws: the questions it names; else its dimensions, one row each or, with `rows: questions`, one
    per question. A slide on one or two dimensions draws their questions: it is about them. A fact has one row however
    many questions bring it out."""
    keys = slide.get("questions") or []
    if keys:
        return [r for r in block["questions"] if r.get("key") in keys]
    chosen = set(slide.get("dimensions") or [])

    def picked(pool):
        return [r for r in pool if not chosen or set(_dimensions(r)) & chosen]
    if key == "facts":
        return picked(block["questions"]) if slide.get("rows") == "questions" else picked(block["rows"])
    questions = picked(block["questions"])
    few = any(_thin(key, q) for q in questions)
    if slide.get("rows") == "questions" or (len(picked(block["rows"])) <= 2 and len(questions) <= 6 and not few):
        return questions
    return picked(block["rows"])


def _answered(folder, period):
    """(question text as `check` compares it, response) of every answer of the period."""
    for key, asked in period["asked"].items():
        keys = {q["key"]: match_key(q["text"]) for d in asked for q in d["questions"]}
        for run, _ in _runs_of(period, key, folder.run):
            for r in run["responses"]:
                if r["match"] != "unmatched" and r["answer"] and r["question"] in keys:
                    yield keys[r["question"]], r


def _responses(folder, period):
    """{(question text, model): the answers given}, compared in `check`'s plain form."""
    out = {}
    for text, r in _answered(folder, period):
        out.setdefault((text, r["model"]), []).append(_plain(r["answer"]))
    return out


def _address(page):
    return re.sub(r"^(?:https?://)?(?:www\.)?", "", page.lower()).rstrip("/.")


def _unseen_pages(doc, study, folder, period, texts=None):
    """An address the writer composed reads as a page that exists: only those the answers cite, or the study
    records as the source of a fact, may be named."""
    answered = [r for _, r in _answered(folder, period)]
    known = [_address(s["url"]) for r in answered for s in r["sources"] if s.get("url")]
    known += [_address(f.get("source") or "") for p in study["projects"] for d in p["dimensions"] for q in d["questions"]
              for f in q.get("facts") or []]
    cited = "\n".join(known + [r["answer"].lower() for r in answered])
    return [f"{field} names {page}, an address no answer cites: give the domain, or an address the answers cite"
            for field, _, text in (texts if texts is not None else _texts(doc)) for page in PAGE.findall(text)
            if _address(page) not in cited]


def _named_sites(doc, study, folder, period):
    """An action says where to act, on a site the answers cite: the reader's first question is why that one."""
    reader = Reader(study)
    cited = {s["domain"] for _, r in _answered(folder, period) for s in r["sources"] if s.get("domain")}
    cited |= {_address(f.get("source") or "").split("/")[0] for p in study["projects"] for d in p["dimensions"]
              for q in d["questions"] for f in q.get("facts") or []}
    problems = []
    for n, action in enumerate(doc.get("actions") or [], 1):
        sites = [d.lower() for d in DOMAIN.findall(action.get("what") or "")]
        if not sites:
            problems.append(f"action {n} names no site: give the domain it acts on")
        problems += [f"action {n} names {d}, which no answer cites: choose a site the answers read" for d in sites
                     if reader.author(d) != "owned" and not any(c == d or c.endswith("." + d) for c in cited)]
        if ASK_TO_CHECK.search(action.get("what") or ""):
            problems.append(f"action {n} asks a third party to check: the reader does the checking, and asks it to add or "
                            "correct what is missing")
        if action.get("class") not in ("confused", "wrong_fact") and ASSERTED.search(action.get("what") or ""):
            problems.append(f"action {n} dictates a fact the study does not record: say what the page must answer, "
                            "and leave the content to the subject")
        if sites and EDITED.match(action.get("what") or "") and reader.author(sites[0]) != "owned":
            problems.append(f"action {n} tells the reader to edit {sites[0]}, a page the reader does not own: "
                            "write that they ask its owners")
    return problems


def _own_action(doc, study, folder, period):
    """The reader controls the subject's pages and can only ask everywhere else."""
    reader = Reader(study)
    if not any(reader.author(s["domain"]) == "owned" for _, r in _answered(folder, period) for s in r["sources"] if s.get("domain")):
        return []
    named = [d.lower() for a in doc.get("actions") or [] for d in DOMAIN.findall(a.get("what") or "")]
    if named and not any(reader.author(d) == "owned" for d in named):
        return ["every action asks a third party: give at least one on the subject's own pages, from what the answers "
                "about the subject lack"]
    return []


def _same_rows(doc, m):
    """A slide of rows another slide of the block already draws tells the reader nothing new."""
    problems = []
    for key, slides in (doc.get("blocks") or {}).items():
        if key not in m["blocks"]:
            continue
        drawn = [{r["label"] for r in rows_of(key, m["blocks"][key], s)} for s in slides]
        problems += [f"two slides of block {key} draw the same rows: give each its own, or draw the questions of one"
                     for i, a in enumerate(drawn) for b in drawn[i + 1:] if a and b and (a <= b or b <= a)]
    return problems


def _same_examples(doc, m):
    """Two cards showing the same questions read as one card: a block with others to show shows those."""
    examples, problems = (doc.get("opening") or {}).get("examples") or {}, []
    for key in present(m):
        chosen = examples.get(key) or []
        others = {k for other, keys in examples.items() if other != key for k in keys}
        spare = [q for q in m["blocks"][key]["questions"] if q.get("key") not in others | set(chosen) and not _thin(key, q)]
        problems += [f"opening example {k} stands on two cards: block {key} has other questions to show"
                     for k in chosen if k in others and spare]
    return problems


def _doubts(doc, m):
    """A doubt printed beside "favourable answer" reads as a contradiction."""
    return [f"an excerpt of block {key} quotes a doubt from a favourable answer: quote it from a neutral or unfavourable one: "
            f"{e.get('text')[:60]!r}" for key, slides in (doc.get("blocks") or {}).items() for slide in slides
            for e in slide.get("excerpts") or [] if DOUBT.search(e.get("text") or "") and _rating(e, m, key) == "4-5"]


def _amounts(doc, study):
    """An amount no slide shows has no proof: a sentence states a recorded fact or what an excerpt beside it quotes."""
    def digits(text):
        return {re.sub(r"\D", "", a) for a in AMOUNT.findall(text)}

    recorded = {re.sub(r"\D", "", n) for term in _quotable(study) for n in re.findall(r"\d[\d.,]*", term)}
    problems, slides = [], [s for block in (doc.get("blocks") or {}).values() for s in block]

    def judge(field, text, excerpts):
        shown = recorded | digits(" ".join(e.get("text") or "" for e in excerpts))
        problems.extend(f"{field} states an amount no excerpt of its slide shows and no fact records: {a}"
                        for a in sorted(digits(text) - shown))

    for slide in slides:
        judge("a slide's title or read", f'{slide.get("title") or ""} {_read(slide)}', slide.get("excerpts") or [])
    for n, a in enumerate(doc.get("actions") or [], 1):
        judge(f"action {n}", a.get("why") or "", [e for s in slides if s.get("action") == n for e in s.get("excerpts") or []])
    return problems


def _one_answer(doc):
    """One answer is what an assistant happened to say: it can stand in a read, not carry work for the reader."""
    return [f"action {n} rests on one answer: an action needs at least three, so count them or take another"
            for n, a in enumerate(doc.get("actions") or [], 1) if ONE_ANSWER.search(a.get("why") or "")]


def _sites_compared(doc):
    """Two sites level at 44 were written as one overtaking the other, and the subject's own site is usually cited most."""
    sources, problems = doc.get("sources") or {}, []
    for field in ("title", "read"):
        text = sources.get(field) or ""
        if SITE_RANK.search(text):
            problems.append(f"sources {field} compares sites in words: state each site's answers, which the table draws")
        if MOST_CITED.search(text):
            problems.append(f"sources {field} says the site cited most: say among which sites, the subject's own is on the table too")
    return problems


def _is_third(action, author):
    sites = [d.lower() for d in DOMAIN.findall(action.get("what") or "")]
    return bool(sites) and not any(author(d) == "owned" for d in sites)


def _names_subject(text, m):
    """Whether `text` names the subject, by its label or one of its aliases, case and accents folded."""
    return first_mention(fold(text), [m["subject"], *m.get("aliases", [])]) is not None


def _names_list(shows):
    """Whether `shows` is a list of non-empty strings; an empty list is a page that would not open."""
    return isinstance(shows, list) and all(isinstance(x, str) and x.strip() for x in shows)


def _third_pages(doc, study, folder, period, m):
    """A writer reading only the answers asks a shop to list a rival, or to correct a figure its page does not hold: a site an
    action asks has been opened, and so has any page it corrects, and what the page shows is on the record for the reader."""
    reader = Reader(study)
    known = {_address(s["url"]) for _, r in _answered(folder, period) for s in r["sources"] if s.get("url")}
    problems = []
    for n, action in enumerate(doc.get("actions") or [], 1):
        what, corrects = action.get("what") or "", action.get("class") == "wrong_fact"
        sites = list(dict.fromkeys(map(str.lower, DOMAIN.findall(what))))
        if corrects and sites and not any(p.get("shows") for p in action.get("pages") or []):
            problems.append(f"action {n} corrects a figure no page was read to show: open the pages the answers with the old "
                            "figure cite, and rest it on one that shows it, or leave the action out")
        bad = [p for p in action.get("pages") or [] if p.get("shows") is not None and not _names_list(p["shows"])]
        problems += [f"action {n}: the page {p.get('url')} gives `shows` as {json.dumps(p['shows'], ensure_ascii=False)[:60]}, "
                     'and it must be a list of the names the page lists, such as "shows": ["Oatfield", "Campo Avena"]'
                     for p in bad]
        if bad:
            continue
        for site in sites:
            if reader.author(site) == "owned" and not corrects:
                continue
            page = next((p for p in action.get("pages") or [] if site in _address(p.get("url") or "")), None)
            if page is None:
                problems.append(f"action {n} names {site} and says nothing of its page: open the page the answers cite and "
                                "record it in `pages`, with what it shows")
                continue
            if _address(page.get("url") or "") not in known:
                problems.append(f"action {n}: {page.get('url')} is not a page the answers cite")
            shows = page.get("shows") or []
            label = max(site.split(".")[:-1], key=len)
            others = [s for s in shows if label not in s.lower() and not _names_subject(s, m)]
            if not shows:
                if not CHECK_FIRST.search(what):
                    problems.append(f"action {n} asks {site} for something and its page was not read: open it, or start the "
                                    "action with what the reader checks there")
            elif not corrects and len(others) < 2:
                problems.append(f"action {n}: the page of {site} lists fewer than two others, so nobody gets listed there: "
                                "choose a page that compares providers, or an action on the subject's own pages")
            elif not corrects and ADDS.search(what) and any(_names_subject(s, m) for s in shows):
                problems.append(f"action {n} asks {site} to add the subject, and its page lists it: say what is missing there")
    return problems


def _weak_sites(doc, m):
    """A site few answers read earns "why that one?", and the slide prints how few."""
    return [f"action {n} names {site}, cited by {citing} of the {total} answers on its slide: choose a site the assistants "
            "read more" for n, action in enumerate(doc.get("actions") or [], 1)
            for site, citing, total, *_ in _site_counts(action, n, doc, m, by_row=False)
            if citing and citing < max(MIN_SITE_ANSWERS, MIN_SITE_SHARE * total)]


def _worst_shown(doc, m):
    """A reader told of unfavourable answers looks for the question that has the most: its own row, and on that slide
    one of its unfavourable answers. Left inside its topic, it reads as a topic with nothing to say. From a provisional
    bucket no question is the worst: one answer more or less makes another one."""
    if "description" not in m["blocks"] or m.get("fidelity"):
        return []
    block = m["blocks"]["description"]
    if m.get("provisional") and any(r.get("project") in m["provisional"] for r in block.get("rows") or []):
        return []
    low = [q for q in block["questions"] if q["bands"]["1-2"] and not _thin("description", q)]
    if not low:
        return []
    most = max(q["bands"]["1-2"] for q in low)
    worst = {match_key(q["label"]) for q in low if q["bands"]["1-2"] == most}
    for slide in (doc.get("blocks") or {}).get("description") or []:
        drawn = worst & {match_key(r["label"]) for r in rows_of("description", block, slide) if r.get("key")}
        if any(match_key(e.get("question") or "") in drawn and _rating(e, m, "description") == "1-2"
               for e in slide.get("excerpts") or []):
            return []
    q = next(q for q in low if q["bands"]["1-2"] == most)
    return [f"{most} of the {q['judged']} answers to «{q['label']}» are unfavourable, more than on any other question: "
            f"draw {q['key']} as a row of its own (slide.questions) and quote one of those answers on that slide"]


def _too_few(doc, m):
    """One answer of two is no finding: such a question counts in its topic and in the list of questions, nowhere else."""
    problems = []
    for key, chosen in ((doc.get("opening") or {}).get("examples") or {}).items():
        problems += [f"opening example {q['key']} has too few answers for a finding: pick a question the deck can show"
                     for q in (m["blocks"].get(key) or {}).get("questions") or [] if q.get("key") in chosen and _thin(key, q)]
    for key, slides in (doc.get("blocks") or {}).items():
        if key not in m["blocks"]:
            continue
        block = m["blocks"][key]
        thin = {match_key(q["label"]) for q in block["questions"] if _thin(key, q)}
        for slide in slides:
            problems += [f"{key} draws question {r['key']}, with too few answers for a row of its own: draw its topic"
                         for r in rows_of(key, block, slide) if _thin(key, r)]
            problems += [f"an excerpt comes from a question with too few answers for a finding: {e.get('question')!r}"
                         for e in slide.get("excerpts") or [] if match_key(e.get("question") or "") in thin]
    return problems


def _read_on_its_slide(doc, study, folder, period, m):
    """The reader goes to an action's slide to see why that site: it is read on the questions there."""
    reader, cited, problems = Reader(study), {}, []
    for text, r in _answered(folder, period):
        cited.setdefault(text, set()).update(s["domain"] for s in r["sources"] if s.get("domain"))
    for n, action in enumerate(doc.get("actions") or [], 1):
        key = action.get("block")
        slide = next((s for s in (doc.get("blocks") or {}).get(key) or [] if s.get("action") == n), None)
        if slide is None or key not in m["blocks"]:
            continue
        block = m["blocks"][key]
        rows = rows_of(key, block, slide)
        keys = {r.get("key") for r in rows} - {None}
        topics = {d for r in rows if not r.get("key") for d in _dimensions(r)}
        domains = set().union(*[cited.get(match_key(q["label"]), set()) for q in block["questions"]
                                if q.get("key") in keys or set(_dimensions(q)) & topics] or [set()])
        problems += [f"action {n} names {d}, which no answer cites on the questions of its slide: "
                     "choose a site read on those questions" for d in map(str.lower, DOMAIN.findall(action.get("what") or ""))
                     if reader.author(d) != "owned" and not any(c == d or c.endswith("." + d) for c in domains)]
    return problems


def _voices(doc, m):
    """Excerpts all from one assistant read as a study of that assistant, on questions several answer."""
    voices = [e.get("assistant") for key, slides in (doc.get("blocks") or {}).items()
              if key in m["blocks"] and len(_block_assistants(key, m)) > 1
              for slide in slides for e in slide.get("excerpts") or []]
    if len(voices) > 1 and len(set(voices)) == 1:
        return [f"all {len(voices)} excerpts of the questions several assistants answer come from {voices[0]}: "
                "show at least one answer of another assistant"]
    return []


def _cut(text, pieces, answers):
    """Whether an excerpt starts or ends inside a sentence with no mark of the cut: read without the words
    around it, a part of a sentence can say what the sentence does not."""
    bare = text.strip().strip("«»“”\"'").strip()
    opened = bool(re.match(r"(?:\[…\]|\[\.\.\.\]|\(…\)|\(\.\.\.\)|…|\.\.\.)", bare))
    closed = bool(re.search(r"(?:\[…\]|\[\.\.\.\]|\(…\)|\(\.\.\.\)|…|\.\.\.)$", bare))
    found = []
    for answer in answers:
        if not _quoted_in(pieces, [answer]):
            continue
        at = answer.find(pieces[0])
        end = answer.rfind(pieces[-1]) + len(pieces[-1])
        if not opened and not SENTENCE_START.search(answer[:at].rstrip() if answer[:at].strip() else ""):
            found.append("starts inside a sentence")
        if not closed and end < len(answer) and not SENTENCE_END.search(pieces[-1]):
            found.append("ends inside a sentence")
        return found
    return found


def _excerpts(doc, study, period, by_answer, names):
    problems = []
    questions = {match_key(q["text"]) for d in (d for ds in period["asked"].values() for d in ds) for q in d["questions"]}
    models = {}
    for model, name in names.items():
        models[match_key(name)] = model
        models[match_key(name.split(": ", 1)[-1])] = model
    for key, slides in (doc.get("blocks") or {}).items():
        for slide in slides:
            for e in slide.get("excerpts") or []:
                text, question, assistant = e.get("text") or "", e.get("question") or "", e.get("assistant") or ""
                pieces = _pieces(text)
                if len(ELLIPSIS.sub(" ", text).split()) > MAX_WORDS:
                    problems.append(f"an excerpt holds over {MAX_WORDS} words: {text[:60]!r}")
                if match_key(question) not in questions:
                    problems.append(f"{question!r} is not a question of the period: copy it as `figures` gives it")
                    continue
                if match_key(assistant) not in models:
                    problems.append(f"{assistant!r} is not an assistant of the period ({', '.join(names.values())})")
                    continue
                pool = by_answer.get((match_key(question), models[match_key(assistant)]), [])
                if not _quoted_in(pieces, pool):
                    problems.append(f"excerpt not found verbatim in the answers of {assistant} to this question: {text[:80]!r}; "
                                    + _stops_matching(pieces[0] if pieces else "", pool))
                    continue
                problems += [f"an excerpt {why}: mark the cut with […], and keep whole any condition or comparison its "
                             f"meaning rests on: {text[:80]!r}" for why in _cut(text, pieces, pool)]
    return problems


def _quotable(study):
    """The texts a «» may hold without being read as figures: questions and fact terms."""
    found = {tight(match_key(q["text"])) for p in study["projects"] for d in p["dimensions"] for q in d["questions"]}
    terms = (fact_terms(q) or {} for p in study["projects"] for d in p["dimensions"] for q in d["questions"])
    return found | {tight(match_key(t)) for term in terms for kind in ("current", "outdated") for t in term.get(kind, ())}


def _allowed_figures(m, period):
    """What the text may cite: the figures of the period, and those the deck draws from it."""
    scopes = [s for b in period["projects"].values() for s in [b, *b["dimensions"].values()]]
    scopes += [q for b in period["projects"].values() for d in b["dimensions"].values() for q in d["questions"].values()]
    decimals, percents, pairs = _allowed(scopes)
    for c in m.get("changed") or []:
        _record_allowed(period["record"][c["key"]], (period.get("asked") or {}).get(c["key"]) or [], decimals, percents,
                        pairs)
    for key in present(m):
        block = m["blocks"][key]
        for f in block["figures"]:
            _ratio(f["a"], f["b"], percents, pairs)
            for _, n in f["rivals"]:
                _ratio(n, f["b"], percents, pairs)
            if f["rivals"]:
                pairs.add((f["rank"], f["names"]))
        pooled = [sum(f[k] for f in block["figures"]) for k in ("a", "b")]
        _ratio(*pooled, percents, pairs)
        for row in block["rows"] + block["questions"]:
            _ratio(*_measure(key, row), percents, pairs)
            for n in [*row["bands"].values(), *([row["namesake"]] if row.get("namesake") else [])]:
                _ratio(n, row["judged"], percents, pairs)
            if key == "facts":
                _ratio(row["outdated"], row["given"], percents, pairs)
                _ratio(row["both"], row["current"], percents, pairs)
                _ratio(row["silent"], row["given"], percents, pairs)
                for _, n in _pages_shown(row):
                    _ratio(n, row["outdated"], percents, pairs)
            else:
                for _, n in row["foils"]:
                    _ratio(n, row["given"], percents, pairs)
            if row.get("former"):
                _ratio(row["former"], row["given"], percents, pairs)
                _ratio(row["former"], row["named"], percents, pairs)
                for _, n in row["former_pages"]:
                    _ratio(n, row["former"], percents, pairs)
        if key == "facts":
            # The slide's total over its facts. `questions` holds the rows' answers again, so only the rows are added up.
            total = {k: sum(r[k] for r in block["rows"]) for k in ("given", "current", "both", "outdated", "silent")}
            _ratio(total["both"], total["current"], percents, pairs)
            _ratio(total["outdated"], total["given"], percents, pairs)
            _ratio(total["silent"], total["given"], percents, pairs)
        s = block["sources"]
        for n in (s["owned"], s["foil"], s["third"], s.get("third_only", 0),
                  *(d["answers"] for ds in (s["domains"], s["third_domains"], s["foil_domains"]) for d in ds),
                  *(s.get("third_all") or {}).values(),
                  *(n for _, n in [*(s.get("owned_pages") or []), *(s.get("third_pages") or [])])):
            _ratio(n, s["answers"], percents, pairs)
        for d in s["third_domains"] if key == "reach" else []:
            _ratio(d["naming"], d["answers"], percents, pairs)
        reviews = s.get("reviews") or {}
        if reviews.get("answers"):
            _ratio(reviews["answers"], s["answers"], percents, pairs)
            _ratio(reviews["naming"], reviews["answers"], percents, pairs)
    return decimals, percents, pairs


def _record_allowed(rec, asked, decimals, percents, pairs):
    """What a project's record lets the text cite: the counts of both buckets (`_record_counts`), the figures on the cells
    both hold and the size of their difference, as the slide of what changed rounds them, and the chart's points."""
    for n in _record_counts(rec, asked).values():
        _ratio(n["present"], n["answers"], percents, pairs)
        _ratio(n["favourable"], n["judged"], percents, pairs)
        if n["stating"]:
            _ratio(n["current"], n["stating"], percents, pairs)
    figures = rec.get("figures") or {}
    # The table shows each headline's own figures and effect, and the pooled figures stay citable.
    for metric, h in ((rec.get("headlines") or {}).get("project") or {}).items():
        a, b = _rounded(metric, h["before"]), _rounded(metric, h["now"])
        if metric == "mean":
            decimals.update({a, b, round_half_up(abs(b - a), 1)})
        else:
            percents.update({a, b, abs(b - a)})
    levels = [figures.get("project") or {}, *(figures.get("dimensions") or {}).values(), *(figures.get("questions") or {}).values()]
    for level in levels:
        for metric, f in level.items():
            a, b = _rounded(metric, f["before"]), _rounded(metric, f["now"])
            if metric == "mean":
                decimals.update({a, b, round_half_up(abs(b - a), 1)})
            else:
                percents.update({a, b, abs(b - a)})
    decimals.update(round_half_up(p["mean"], 1) for e in rec.get("series") or () for p in e["vendors"].values())


def _earned(word, sentence, pairs):
    """Whether a word saying all or nothing is what the figures say: "none" beside 0 of 18, "all 9 answers" of 9."""
    none = word.lower().startswith(("nessun", "none", "no ", "mai", "never", "assent", "absent", "rest", "fuori", "left", "missing"))
    for c in COUNT.finditer(sentence):
        a, b = int(c.group(1)), int(c.group(4))
        if (a == 0 if none else a == b) and (a, b) in pairs:
            return True
    for found in (NONE_OF if none else ALL_OF).finditer(sentence):
        total = int(found.group(1))
        if (0 if none else total, total) in pairs:
            return True
    return False


def _sweeping(doc, pairs, texts=None):
    problems = []
    for field, limit, claim in texts if texts is not None else _texts(doc):
        if limit not in ("title", "answer", "read", "why"):
            continue
        for sentence in SENTENCE.split(claim):
            problems += [f"{field} says all or nothing with {w.group(0)!r}: keep it only beside the count that says so, "
                         "\"none of the 18 answers\" or \"0 of 18\", or write the count" for w in SWEEPING.finditer(sentence)
                         if not _earned(w.group(0), sentence, pairs)]
    return problems


def _crowded(doc):
    """A sentence that strings figures together is read as a table: the chart holds them."""
    most = {"title": MAX_TITLE_FIGURES, "read": MAX_READ_FIGURES, "answer": MAX_READ_FIGURES}
    return [f"{field} holds {len(COUNT.findall(text))} figures, at most {most[limit]}: keep the one that makes the point"
            for field, limit, text in _texts(doc) if limit in most and len(COUNT.findall(text)) > most[limit]]


def _repeated(doc):
    """The same figure, again and again, on the slide that decides whether the reader goes on: the summary."""
    found = doc.get("found") or {}
    first = [found.get("title") or "", *(found.get("answers") or {}).values()]
    first += [a.get("what") or "" for a in (doc.get("actions") or [])[:1]]
    seen = Counter((c.group(1), c.group(4)) for text in first for c in COUNT.finditer(text))
    return [f"{a} of {b} appears {n} times on the summary, at most {MAX_REPEATS}: say it once and say something else"
            for (a, b), n in seen.items() if n > MAX_REPEATS]


def _reader_words(doc, m, study, texts=None):
    """Words the reader does not have: the study's, its project names, and a topic standing as the subject of a sentence."""
    found = []
    for field, limit, text in texts if texts is not None else _texts(doc):
        found += [f"{field} says {w.group(0)!r}, a word of the study: write what the reader would say (DECK.md, Words)"
                  for w in JARGON.finditer(text)]
        found += [f"{field} says {w.group(0)!r}: the chart says neutre" for w in BAND_WORD.finditer(text)]
        if limit != "ask":
            found += [f"{field} says {w.group(0)!r}: name the subject, the deck is written about it"
                      for w in FIRST_PERSON.finditer(QUOTED.sub("", text))]
        if limit == "what":
            found += [f"{field} says {w.group(0)!r}: say what to write and on which page" for w in VAGUE.finditer(text)]
        if limit in ("title", "answer", "read"):
            found += [f"{field} says {w.group(0)!r}: the answers show what assistants reply, not what people think"
                      for w in REACTION.finditer(text)]
        found += [f"{field} says {w.group(0)!r}: write \"35 of the 75 answers on the app are favourable\""
                  for w in FAVOURABLE_IN.finditer(text)]
        if limit in ("title", "answer", "read", "why"):
            for proj in study["projects"]:
                name = _short(proj["name"], m["subject"])
                if name != m["subject"] and re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text):
                    found.append(f"{field} names the project {name}: say which questions, in the reader's words")
            themes = {d for b in present(m) for r in m["blocks"][b]["rows"] for d in _dimensions(r)}
            found += [f"{field} makes the topic {name} the subject of a sentence: say who asks and what they find"
                      for name in themes if re.search(re.escape(name) + THEME_VERB, text, re.I)]
    return found


def _listed_already(doc, m):
    """Asking for a listing where the answers on the subject already read that site earns "we are there already". A page
    opened and recorded says better than a count whether the subject is there."""
    cited = m["blocks"].get("description", {}).get("sources", {}).get("third_all") or {}
    return [f"action {n} asks for a listing on {domain}, which the answers about the subject already cite: "
            "say what is missing there, or choose another site"
            for n, action in enumerate(doc.get("actions") or [], 1) for domain in cited
            if domain in (action.get("what") or "") and LISTING.search(action.get("what") or "")
            and not CHECK_FIRST.search(action.get("what") or "") and not ASK_TO_CHECK.search(action.get("what") or "")
            and not any(domain in (p.get("url") or "") and p.get("shows") for p in action.get("pages") or [])]


def _compared(doc, m):
    """Presence read alone misleads: 72 of 120 reads as weak, and may be second of ten."""
    block = m["blocks"]["reach"]
    found = doc.get("found") or {}
    title, answer = found.get("title") or "", (found.get("answers") or {}).get("reach") or ""
    problems = []
    for f in block["figures"]:
        rivals = [name for name, _ in f["rivals"]]
        if not rivals:
            continue
        if answer and not any(name in answer for name in rivals):
            problems.append("found answer reach gives no comparison: name the competitors the same answers name")
        cited = [c for c in COUNT.finditer(title) if (int(c.group(1)), int(c.group(4))) == (f["a"], f["b"])]
        if cited and not any(name in title for name in rivals):
            problems.append("found title cites presence with no comparison: name a competitor, or leave the figure out")
        if f["rank"] <= 2:
            problems += [f"found answer reach says {w.group(0)!r} of a subject at position {f['rank']} of {f['names']}: "
                         "say where it stands" for w in PLAYED_DOWN.finditer(answer)]
            problems += ["found title sets presence against what holds with a 'but': at position "
                         f"{f['rank']} of {f['names']} it is no weakness" for c in cited
                         if re.search(r"\b(?:ma|però|but|yet)\b", title[:c.start()], re.I)]
    return problems


def _said(part, spellings):
    """The count a part of a sentence gives a name: "Avoria in 6 su 15", "Avoria (6)"; None when it gives none."""
    for spelling in spellings:
        for said in re.finditer(rf"(?<![\w.]){re.escape(spelling)}(?!\w|\.\w)\s*(?:\(|,?\s*{RIVAL_VERB}(?:in|at)\s+)(?=\d)", part):
            pair = COUNT.match(part, said.end())
            if pair and not OTHER_UNIT.search(pair.group(2)):
                return int(pair.group(1))
            bare = BARE_RIVAL.match(part, said.end())
            if bare and AFTER_BARE.match(part, bare.end()):
                return int(bare.group(0))
    return None


def _named_in(part, spellings):
    return any(re.search(rf"(?<![\w.]){re.escape(s)}(?!\w|\.\w)", part) for s in spellings)


def _counts_of(field, slide, m):
    """The answers naming each name that a found text or a slide speaks of: the block's figure, or the rows the slide
    draws. {label or None: (subject's count, {competitor: count})}."""
    block = m["blocks"]["reach"]
    if slide is not None:
        rows = rows_of("reach", block, slide)
        rivals = Counter()
        for r in rows:
            rivals.update(r.get("rivals") or {})
        return {None: (sum(r["named"] for r in rows), dict(rivals))}
    if field in ("found title", "found answer reach"):
        return {_figure_label(f) or None: (f["a"], dict(f["rivals"])) for f in block["figures"]}
    return {}


def _one_answer_apart(doc, m):
    """An order of names, or a position among them, that one answer more or less reverses: 7 of 15 against 6 of 15 says
    nothing of who is named more."""
    if not (m["blocks"].get("reach") or {}).get("rows"):
        return []
    subject = m["subject"]
    names = {subject: [subject, *(m.get("aliases") or [])], **{n: [n] for n in m.get("monitored") or [] if n != subject}}
    texts = [(field, None, text) for field, limit, text in _texts(doc) if limit not in ("who", "question", "ask")
             and not field.startswith("reach ")]
    texts += [(f"reach {part}", slide, text) for slide in (doc.get("blocks") or {}).get("reach") or []
              for part, text in (("title", slide.get("title") or ""), ("read", _read(slide)))]
    problems = []
    for field, slide, text in texts:
        for part in re.split(r"(?<=[.!?;])\s+|;\s*", text):
            compared, ranked = COMPARING.search(part), RANKED.search(part)
            if not (compared or ranked):
                continue
            figures = _counts_of(field, slide, m)
            labelled = [k for k in figures if k and k in part]
            held = figures[labelled[0]] if labelled else figures.get(None) if len(figures) == 1 else None
            counts = {}
            for name, spellings in names.items():
                if _named_in(part, spellings):
                    said = _said(part, spellings)
                    if said is None and held:
                        said = held[0] if name == subject else held[1].get(name, 0)
                    if said is not None:
                        counts[name] = said
            if compared:
                others = [n for n in counts if n != subject]
                pairs = [(subject, n) for n in others] if subject in counts else list(zip(others, others[1:]))
                problems += [f"{field} orders {x} and {y} on {counts[x]} and {counts[y]} answers: one answer more or less "
                             "reverses that, so say they are level" for x, y in pairs if abs(counts[x] - counts[y]) <= 1]
            if ranked and held and any(abs(n - held[0]) <= 1 for n in held[1].values()):
                near = ", ".join(f"{n} {c}" for n, c in held[1].items() if abs(c - held[0]) <= 1)
                problems.append(f"{field} gives {subject} a position resting on one answer ({subject} {held[0]}, {near}): "
                                "say which names are level instead")
    return problems


def _site_name(domain):
    """The name a sentence gives a site: Trustpilot for it.trustpilot.com, Money for money.co.uk."""
    parts = domain.split(".")[:-1]
    if len(parts) > 1 and parts[-1] in SITE_SUFFIX:
        parts.pop()
    return parts[-1].capitalize() if parts else domain


def _cited_domains(m):
    return {s["domain"] for answers in m["answers_of"].values() for r in answers for s in r["sources"] if s.get("domain")}


def _site_labels(m):
    """{a third party's name as a sentence writes it: its domains}. A competitor counts by its name, and a word of three
    letters reads as a word."""
    taken = {m["subject"].lower(), *(n.lower() for n in m.get("monitored") or [])}
    labels = {}
    for domain in _cited_domains(m):
        name = _site_name(domain)
        if m["author"](domain) == "third" and len(name) > 3 and name.lower() not in taken:
            labels.setdefault(name, []).append(domain)
    return labels


def _names_in(part, labels):
    """(start, end, shown, domains, page, by its bare name) of every site and page a part of a sentence names."""
    found = [(p.start(), p.end(), p.group(1), [_address(p.group(1)).split("/")[0]], _address(p.group(1)), False)
             for p in PAGE.finditer(part)]
    taken = [(a, b) for a, b, *_ in found]
    found += [(d.start(), d.end(), d.group(1).lower(), [d.group(1).lower()], None, False) for d in DOMAIN.finditer(part)
              if not any(a <= d.start() < b for a, b in taken)]
    if labels:
        words = "|".join(re.escape(name) for name in sorted(labels, key=len, reverse=True))
        found += [(w.start(), w.end(), w.group(0), labels[w.group(0)], None, True)
                  for w in re.finditer(rf"(?<![\w.-])(?:{words})(?![\w-]|\.[a-z])", part)]
    return sorted(found)


def _spans(part):
    """(start, end, count, base) of every count in a part of a sentence; a count with no base has None."""
    found = [(c.start(), c.end(), int(c.group(1)), int(c.group(4))) for c in COUNT.finditer(part)
             if not OTHER_UNIT.search(f"{c.group(2)} {' '.join(part[c.end():].split()[:1])}")]
    found += [(c.start(), c.end(), 0, int(c.group(1))) for c in NONE_OF.finditer(part)]
    found += [(c.start(), c.end(), int(c.group(1)), int(c.group(1))) for c in ALL_OF.finditer(part)]
    for bare in BARE_COUNT.finditer(part):
        group = next(g for g in (1, 2, 3) if bare.group(g))
        if not any(a <= bare.start(group) < b for a, b, *_ in found):
            found.append((bare.start(group), bare.end(group), int(bare.group(group)), None))
    return sorted(found)


def _beside(part, start, end, names):
    """The site a count stands beside, and whether it speaks of one of its pages: the name before its brackets, or the address
    the verb of citing joins it to. "Citare" also means naming in the text, so "9 citano Swan" is no count of a site's: a bare
    name ties only through brackets or a page. None when the count is of something else."""
    opened = part[:start].rstrip()
    if opened.endswith("("):
        before = opened[:-1].rstrip()
        name = next((n for n in names if n[1] == len(before)), None)
        return (name, False) if name else None
    addresses = [n for n in names if not n[5]]
    cue = next((c for c in reversed(list(CITING.finditer(part, 0, start))) if start - c.end() <= CUE_REACH), None)
    if cue:
        name = next((n for n in reversed(addresses) if n[1] <= cue.start()), None)
        if name:
            return name, bool(PAGE_WORD.search(part[max(0, name[0] - 25):name[0]] + " " + part[name[1]:start]))
    cue = CITING.search(part, end, end + 40)
    if not cue:
        return None
    name = next((n for n in addresses if n[0] >= cue.end()), None)
    if name:
        return name, False
    name = next((n for n in reversed(names) if n[1] <= start), None)
    return (name, True) if name and PAGE_WORD.search(part, cue.end(), cue.end() + 15) else None


def _one_fact(m):
    """A facts row counts the answers stating any fact its question holds: with two, a row drawn as carried can rest on a
    claim no answer states."""
    return [f"the question «{q['label']}» holds {q['claims']} facts in study.json on the same days, and its facts row counts "
            "the answers stating any of them: keep one fact on the question, or give each a valid_from and a valid_to "
            "that do not overlap" for q in m["blocks"]["facts"]["questions"] if q.get("claims", 1) > 1]


def _drawn_pairs(key, rows):
    """The x of y a chart of rows draws: each row's measure and what it leaves, its bands and, for a fact, the answers with
    the old term and those stating neither."""
    pairs = set()
    for r in rows:
        a, b = _measure(key, r)
        if a is not None and b:
            pairs |= {(a, b), (b - a, b)}
        if key != "facts":
            pairs |= {(n, r["judged"]) for n in [*(r.get("bands") or {}).values(), *([r["namesake"]] if r.get("namesake") else [])]
                      if r.get("judged")}
        if key == "facts":
            pairs |= {(r["outdated"], r["given"]), (r["silent"], r["given"])}
        elif key == "reach":
            pairs |= {(n, r["given"]) for _, n in r.get("foils") or []}
            if r.get("former"):
                pairs.add((r["former"], r["given"]))
    return pairs


def _beside_figure(doc, m):
    """A count in a slide's text on as many answers as its chart counts must be one the chart draws: "tutte le 14" beside a
    row drawn at 8 of 14 tells the reader two things. A count beside a competitor or a site has rules of its own."""
    labels, rivals = _site_labels(m), m.get("monitored") or []

    def named(part, start):
        before = part[:start]
        return (any(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", before) for n in rivals) or bool(DOMAIN.search(before))
                or any(n[0] < start for n in _names_in(part, labels)))

    def held(field, text, drawn, where="the chart beside it draws"):
        out, bases = [], {b for _, b in drawn}
        for part in SENTENCE.split(text):
            for start, _, a, b in _spans(part):
                if b in bases and (a, b) not in drawn and not named(part, start):
                    shown = ", ".join(f"{x} of {y}" for x, y in sorted(drawn) if y == b)
                    out.append(f"{field} says {a} of {b}, and {where} {shown}: write one of those counts")
        return out

    problems = []
    for key in present(m):
        block = m["blocks"][key]
        for slide in (doc.get("blocks") or {}).get(key) or []:
            drawn = _drawn_pairs(key, rows_of(key, block, slide))
            for field, text in (("title", slide.get("title") or ""), ("read", _read(slide))):
                problems += held(f"{key} {field}", text, drawn)
        drawn = set()
        for f in block.get("figures") or []:
            if f["b"]:
                drawn |= {(f["a"], f["b"]), (f["b"] - f["a"], f["b"])} | {(n, f["b"]) for n, _ in f.get("parts") or []}
                drawn |= {(n, f["b"]) for _, n in f.get("rivals") or []}
        answer = ((doc.get("found") or {}).get("answers") or {}).get(key) or ""
        problems += held(f"found answer {key}", answer, drawn, "the slides of its group draw")
        # The summary draws the block's figure: the sentence beside it says what lies behind it, a part of it included.
        shown = {(a, b) for _, a, b in _headlines(block.get("figures") or []) if b}
        shown |= {(b - a, b) for a, b in shown}
        problems += [f"found answer {key} says {a} of {b}, which the summary draws beside it: say what lies behind it"
                     for part in SENTENCE.split(answer) for _, _, a, b in _spans(part) if (a, b) in shown]
    return problems


def _tied_to_sites(text, m):
    """The x of y of a text that stand beside a site: no chart draws those."""
    labels = _site_labels(m)
    return {(a, b) for part in SENTENCE.split(text) for start, end, a, b in _spans(part)
            if b is not None and _beside(part, start, end, _names_in(part, labels))}


def _scopes(doc, m):
    """(block or part of one, name, answers) of the sets of answers a sentence may count, the widest first. Past the questions without the
    name a block counts the answers it scored, and a sentence may count those or all it was given."""
    everyone = {id(r): r for answers in m["answers_of"].values() for r in answers}
    yield "block", "the period", [r for r in everyone.values() if r["answer"] is not None]
    for key, block in m["blocks"].items():
        yield "block", f"block {key}", block["responses"]
        for slide in (doc.get("blocks") or {}).get(key) or []:
            yield "part", "its slide", _slide_answers(key, slide, m)
        for project in {r.get("project") for r in block["rows"]}:
            keys = [q.get("key") for q in block["questions"] if q.get("project") == project]
            yield "part", f"block {key} of {project}", [r for k in keys for r in m["answers_of"].get(k, []) if r["answer"] is not None]
    for key, block in m["blocks"].items():
        narrow = [(q["label"][:50], [q.get("key")]) for q in block["questions"]]
        narrow += [(row["label"], [q.get("key") for q in block["questions"] if q.get("project") == row.get("project")
                                   and set(_dimensions(q)) & set(_dimensions(row))]) for row in block["rows"]]
        for label, keys in narrow:
            given = [r for k in keys for r in m["answers_of"].get(k, []) if r["answer"] is not None]
            scored = [r for r in given if r["score"] is not None]
            yield "part", label, given
            if len(scored) != len(given):
                yield "part", label, scored


def _pages_cited(r, domains):
    """The pages of a site an answer cites by address, and whether it cites the site with its page hidden: a grounding redirect
    gives the site alone."""
    sources = [s for s in r["sources"] if s.get("domain") and is_owned(s["domain"], domains)]
    hidden = [urlparse(s.get("url") or "").hostname in REDIRECT_HOSTS for s in sources]
    return {cited_page(s) for s, away in zip(sources, hidden) if not away}, any(hidden)


def _tally(answers, domains, page, in_words):
    """(lowest, highest) answers that may count for a site or a page among `answers`: an answer hiding the page may have read it."""
    cited = [_pages_cited(r, domains) for r in answers]
    if page or in_words:
        pages = {page} if page else {p for shown, _ in cited for p in shown if "/" in p}
        hidden = sum(hides and not shown & pages for shown, hides in cited)
        known = [sum(p in shown for shown, _ in cited) for p in pages]
        return [(n, n + hidden) for n in known] or [(1, hidden)]
    alone = [sum(any(s.get("domain") == d for s in r["sources"]) for r in answers) for d in domains]
    together = sum(bool(shown) or hides for shown, hides in cited)
    return [(n, n) for n in {*alone, together}]


def _held(rows):
    """The counts of a name for the writer, those on the base it cited first."""
    shown = [(f"{lo} to {hi}" if lo != hi else str(lo), base, where) for lo, hi, base, where in rows if hi]
    seen, out = set(), []
    for count, base, where in shown:
        if (count, base) not in seen:
            seen.add((count, base))
            out.append(f"{count} of {base} on {where}")
    return "; ".join(out[:3]) or "no answer cites it"


def _tied_sites(field, part, labels, assistants, scopes):
    """The counts of a part of a sentence that stand beside a site: what is wrong with them, and those it judged."""
    names, problems, read = _names_in(part, labels), [], set()
    for start, end, a, b in _spans(part):
        most = MOST_BY.search(part, 0, start)
        leader = [n for n in names if not n[5] and n[1] <= start] if most else []
        tied = (min(leader, key=lambda n: abs(n[0] - most.start())), False) if leader else _beside(part, start, end, names)
        if not tied:
            continue
        (first, last, shown, domains, page, _), in_words = tied
        said = part[max(0, min(start, first) - 20):max(end, last)]
        models = [model for model, names_of in assistants.items() if any(n in said for n in names_of)]
        rows = []
        only = f", answers of {', '.join(sorted(assistants[model][-1] for model in models))} only" if models else ""
        for _, where, answers in scopes:
            pool = [r for r in answers if r["model"] in models] if models else answers
            rows += [(lo, hi, len(pool), where + only) for lo, hi in _tally(pool, domains, page, in_words)]
        what = f"a page of {shown}" if in_words else shown
        if b is None and leader:
            if not any(lo <= a <= hi for lo, hi, _, _ in rows):
                problems.append(f"{field} says {a} beside {what}, said to be cited most: it has "
                                + _held(sorted(rows, key=lambda r: min(abs(a - r[0]), abs(a - r[1])))))
            continue
        if b is None:
            problems.append(f"{field} says {a} beside {what} with no base: write it as a count of the answers it comes from: "
                            + _held(sorted(rows, key=lambda r: (r[0] != a, not r[0] <= a <= r[1], r[1] - r[0]))))
            continue
        read.add((a, b))
        if not any(lo <= a <= hi and base == b for lo, hi, base, _ in rows):
            problems.append(f"{field} says {a} of {b} beside {what}: it has " + _held(sorted(rows, key=lambda r: r[2] != b)))
    return problems, read


def _rival_counts(m):
    """{competitor: {(answers naming it, answers)}} on every figure, row and question."""
    held = {name: [] for name in m.get("monitored") or []}
    for key, block in m["blocks"].items():
        for f in block["figures"]:
            for name in held:
                held[name].append((dict(f.get("rivals") or []).get(name, 0), f["b"], f"block {key}"))
        for row in block["rows"] + block["questions"]:
            if "rivals" in row:
                for name in held:
                    held[name].append((row["rivals"].get(name, 0), row["given"], row["label"][:50]))
    return held


def _tied_rivals(field, part, held):
    """The counts of a part of a sentence said of a competitor: "X è nominata in 48 su 90", "X in 12", "X (37)"."""
    problems, read = [], set()
    for name, rows in held.items():
        for said in re.finditer(rf"(?<!\w){re.escape(name)}(?!\w)\s*(?:\(|{RIVAL_VERB}(?:in|at)\s+)(?=\d)", part):
            pair = COUNT.match(part, said.end())
            bare = BARE_RIVAL.match(part, said.end())
            if pair and not OTHER_UNIT.search(pair.group(2)):
                a, b = int(pair.group(1)), int(pair.group(4))
                read.add((a, b))
                if not any((a, b) == (n, base) for n, base, _ in rows):
                    problems.append(f"{field} says {a} of {b} beside {name}: it has "
                                    + _held([(n, n, base, where) for n, base, where in sorted(rows, key=lambda r: r[1] != b)]))
            elif not pair and bare and AFTER_BARE.match(part, bare.end()):
                a = int(bare.group(0))
                if not any(a == n for n, _, _ in rows):
                    problems.append(f"{field} says {a} beside {name}: it has " + _held([(n, n, base, where) for n, base, where in rows]))
    return problems, read


def _tied_counts(doc, m, clean=str, texts=None):
    """A count must be the count of the name beside it, not merely some count of the period: what is wrong, and the counts
    judged here, which the period's figures need not hold."""
    labels, held = _site_labels(m), _rival_counts(m)
    assistants = {model: name.split(": ") for model, name in m["names"].items()}
    scopes = [s for s in _scopes(doc, m) if s[2]]
    problems, read = [], set()
    for field, limit, text in texts if texts is not None else _texts(doc):
        if limit in ("who", "question", "ask"):
            continue
        for part in SENTENCE.split(clean(text)):
            for found, judged in (_tied_sites(field, part, labels, assistants, scopes), _tied_rivals(field, part, held)):
                problems += found
                read |= judged
    return problems, read


def _most_cited(doc, m):
    """A site said to be cited most comes first, alone, among the sites the sentence speaks of, on some set of answers: a whole
    block on the sources slide, whose title says so of whatever site it says the answers cite."""
    labels, problems = _site_labels(m), []
    scopes = [s for s in _scopes(doc, m) if s[2]]
    for field, _, text in _texts(doc):
        for part in SENTENCE.split(text):
            cited = CITING.search(part)
            word = MOST.search(part) or (cited if field == "sources title" else None)
            names = _names_in(part, labels) if word and cited else []
            if not names:
                continue
            claimed = min(names, key=lambda n: abs(n[0] - word.start()))
            site = _site_name(claimed[3][0])
            third = bool(THIRD_WORD.search(part))
            level, first = None, None
            for kind, where, answers in scopes:
                if kind != "block" and field.startswith("sources"):
                    continue
                counts = Counter(k for r in answers for k in {_site_name(s["domain"]) for s in r["sources"] if s.get("domain")
                                                              and (not third or m["author"](s["domain"]) == "third")})
                if not counts:
                    continue
                top = max(counts.values())
                leaders = sorted(k for k, n in counts.items() if n == top)
                first = first or (where, leaders[0], top)
                if leaders == [site]:
                    break
                if site in leaders:
                    level = level or (where, next(k for k in leaders if k != site), top)
            else:
                if level:
                    problems.append(f"{field} says {claimed[2]} is cited most, and it is level with {level[1]} on {level[0]}, "
                                    f"at {level[2]} answers: a tie is no most")
                elif first:
                    leader = min((d for d in _cited_domains(m) if _site_name(d) == first[1]), key=len, default=first[1])
                    problems.append(f"{field} says {claimed[2]} is cited most, and it comes first nowhere: on {first[0]} "
                                    f"{leader} has {first[2]} answers")
    return problems


def _left(value, path=""):
    """The fields of the deck's text that still hold the marker."""
    if isinstance(value, dict):
        return [f for k, v in value.items() for f in _left(v, f"{path}.{k}" if path else k)]
    if isinstance(value, list):
        return [f for n, v in enumerate(value, 1) for f in _left(v, f"{path}[{n}]")]
    return [path] if isinstance(value, str) and "[[" in value else []


def problems_of(folder, study, period, doc, layout=True):
    """What check refuses; `layout` adds the slides the estimate finds taller than their page."""
    if doc.get("schema") != SCHEMA:
        return [f"schema is not {SCHEMA}"]
    if "[[" in json.dumps(doc, ensure_ascii=False):
        left = _left(doc)
        return [f"a text is left to write: replace every [[...]] marker, {len(left)} left: {', '.join(left[:12])}"]
    lang = study["report_language"]
    m = build_model(folder, study, period, doc)
    allowed = _allowed_figures(m, period)
    structure = _structure(doc, m)
    problems = structure + _comparison(doc, m) + _finding_problems(doc, m) + _state_problems(doc, m, lang) + _ranked(doc, m)
    problems += _competitor_sites(doc, study) + _undrawn(doc, m) + _compared(doc, m) + _listed_already(doc, m)
    problems += _why_drawn(doc, m) + _named_sites(doc, study, folder, period) + _voices(doc, m) + _too_few(doc, m)
    problems += _read_on_its_slide(doc, study, folder, period, m) + _own_action(doc, study, folder, period) + _same_rows(doc, m)
    problems += _weak_sites(doc, m) + _worst_shown(doc, m) + _same_examples(doc, m) + _doubts(doc, m) + _amounts(doc, study)
    problems += _sites_compared(doc) + _third_pages(doc, study, folder, period, m) + _one_answer(doc)
    problems += _one_fact(m) + _beside_figure(doc, m) + _one_answer_apart(doc, m)
    problems += [f"{field} gives the judgement to who asks: people ask and the answers judge"
                 for field, _, claim in _texts(doc) if ASKER_JUDGES.search(claim)]
    names = period.get("names") or {}
    by_answer = _responses(folder, period)
    problems += _excerpts(doc, study, period, by_answer, names)
    for field, limit, text in _texts(doc):
        if len(text) > LIMITS[limit]:
            problems.append(f"{field} holds {len(text)} characters, at most {LIMITS[limit]}: {text[:60]!r}")
        if words(text) > WORD_LIMITS.get(limit, words(text)):
            problems.append(f"{field} holds {words(text)} words, at most {WORD_LIMITS[limit]}: {text[:60]!r}")
        if not text.strip():
            problems.append(f"{field} is empty")
    text = "\n".join(t for _, _, t in _texts(doc))
    problems += [f"a word about how the deck was built appears: {w.group(0)}" for w in UNSAID.finditer(text)]
    problems += _reader_words(doc, m, study) + _crowded(doc) + _repeated(doc) + _sweeping(doc, allowed[2])
    problems += [f"{field} names an action by its number, and the deck sets the numbers: say what it does"
                 for field, _, claim in _texts(doc) if ACTION_NUMBER.search(claim)]
    problems += [f"{field} says favourable answers name the subject: the figure counts answers to the questions on it, and "
                 "others name it too" for field, _, claim in _texts(doc) if NAMING_FAVOURABLE.search(claim)]
    problems += [f"{field} says {w.group(0)!r}: a figure counts the answers carrying today's term, and those can be wrong "
                 "elsewhere; write that they state it, as the chart does"
                 for field, limit, claim in _texts(doc) if limit in ("title", "answer", "read") for w in OVERSTATED.finditer(claim)]
    problems += _unseen_pages(doc, study, folder, period)
    problems += [f"{field} names {term}, the current term of a fact a later record replaces: {r['later']}"
                 for r in m["replaced"] for term in r["terms"] for field, _, claim in _texts(doc)
                 if re.search(rf"(?<!\w){re.escape(term)}(?!\w)", claim)]
    problems += leaks(folder, study, period, text, folder.binding)
    shown = [*names.values(), *(n.split(": ", 1)[-1] for n in names.values())]
    answers = [a for pool in by_answer.values() for a in pool]
    quotable = _quotable(study)
    tied, read = _tied_counts(doc, m, lambda t: _unquote(t, quotable, answers))
    problems += tied + _most_cited(doc, m)
    problems += _figures(_unquote(text, quotable, answers, shown), lang, (*allowed[:2], allowed[2] | read))
    # A deck missing a part of its structure is not laid out: its slides would be drawn from what is missing.
    if structure:
        return problems
    return problems + _wordy(folder, study, period, doc, m) + (_overflowing(folder, study, period, doc, m) if layout else [])


def check(root, path, date=None, unattended=False):
    """The deck's problems. A deck that passes is the record of its period in history/reports.json, so the next period
    starts after its runs; `unattended`, a deck that fails is recorded as a draft of its period, which the next
    invocation does not write again. Either way the entry of its date is written again from the period the deck read,
    so a redo, or an entry an earlier version wrote, lists the runs this period read."""
    path = Path(path)
    day = date or path.name.split(".")[0]
    folder, day, study, period, _ = load(root, day)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Refused(f"{path} cannot be read ({exc})") from None
    problems = problems_of(folder, study, period, doc)
    _record(folder, day, period, path, problems, unattended)
    return problems


def _record(folder, day, period, path, problems, unattended, what="deck"):
    """The entry of the period a checked deck, full or quick, makes: final with the deck that passed, a draft when an
    unattended check failed, nothing when the operator is there to fix the deck."""
    entry = next((e for e in folder.reports() if e["date"] == day), None)
    # A long report an earlier version wrote stays named in the entry while its file is there.
    report = (entry or {}).get("file", "")
    kept = {"file": report} if report.endswith(".md") and folder.path(report).is_file() else {}
    # A quick deck has no actions: a full deck of the same date that passed stays the record the next deck reads.
    shown = entry["deck"] if what != "deck" and entry and _full_deck(entry) and entry.get("deck") else _shown(folder, Path(path))
    if not problems:
        folder.record_period(day, period, deck=shown, **kept)
        if folder.study.get("kind") == "snapshot":
            # A snapshot has one deck: the one that passed last replaces the entries of its earlier decks.
            write_json(folder.path("history", "reports.json"), [e for e in folder.reports() if e["date"] == day])
        folder.record_outcome("written", f"{what} of {day} passed check")
    elif unattended:
        if entry is None:
            folder.record_period(day, period, status="draft")
        else:
            folder.record_period(day, period, **{k: entry[k] for k in ("status", "deck") if k in entry}, **kept)
        shown = "; ".join(problems[:3]) + (f"; and {len(problems) - 3} more" if len(problems) > 3 else "")
        folder.record_outcome("draft", f"the {what} of {day} failed check on {len(problems)} problem(s): {shown}")


def draft_note(root, path, date=None):
    """What an unattended `check` that failed recorded, for the message after it."""
    day = date or Path(path).name.split(".")[0]
    entry = next(e for e in Study(root).reports() if e["date"] == day)
    if entry["status"] == "draft":
        said = (f"The entry of {day} in history/reports.json holds the period as a draft, with the runs it read, so the "
                "next invocation does not write it again. Fix the deck and run check again to make it final.")
    else:
        said = (f"The entry of {day} in history/reports.json keeps its status, {entry['status']}, and lists the runs "
                "this period read, so the next invocation does not read them again. Fix the deck and run check again.")
    return f"The deck is recorded as a draft in history/last-report.json. {said}"


# --- the page ---------------------------------------------------------------

def _of(a, b, t):
    return f"{a} {t['of']} {b}"


def _head(cells, subject):
    return "".join(f'<div class="head">{esc(c.format(subject=subject))}</div>' for c in cells)


def _swatch_heads(entries):
    return "".join(f'<div class="head">{f"""<i class="{kind}"></i>""" if kind else ""}{esc(label)}</div>' for kind, label in entries)


def _bar(parts):
    """A stacked bar. Its counts stand beside it, where a thin part cannot lose them."""
    segments = "".join(f'<span class="seg {kind}" style="flex: {n} 0 0"></span>' for n, kind in parts if n)
    return f'<div class="bar">{segments}</div>'


def _meter(a, b, small=False):
    width = 100 * a / b if b else 0
    return f'<div class="meter{" small-meter" if small else ""}"><span style="width: {width:.1f}%"></span></div>'


def _bands(m, t):
    return t["bands_fidelity" if m["fidelity"] else "bands"]


def _old_figures(m):
    """Whether a fact of the period holds an outdated term, which an answer can state instead of today's."""
    return m.get("old_figures", True)


def _chart_legend(key, m, t, namesake=False):
    if key == "facts":
        if not _old_figures(m):
            return [("good", t["fact_parts_plain"]["current"]), ("mid", t["fact_parts_plain"]["silent"])]
        parts = t["fact_parts"]
        return [("good", parts["current"]), ("low", parts["outdated"]), ("mid", parts["silent"])]
    bands = _bands(m, t)
    return [("good", bands["4-5"]), ("mid", bands["3"]), ("low", bands["1-2"])] + ([("namesake", t["namesake_part"])]
                                                                                   if namesake else [])


def _fact_source(row):
    """The source a fact row prints under its label, with its date, on a second line; a row of questions prints none."""
    source = (row.get("source") or "").replace("https://", "").replace("www.", "").rstrip("/")
    return source if source and row.get("date") and row.get("key") is None else ""


def _fact_label(row, t, lang, number=""):
    source, small = _fact_source(row), ""
    if source:
        where = t["fact_source"].format(source=source, date=fmt_date(row["date"], lang))
        asked = f' · {t["fact_from"].format(n=row["asked"])}' if row.get("asked", 0) > 1 else ""
        small = f'<small>{esc(where + asked)}</small>'
    return f'<div>{number}{esc(row["label"])}{small}</div>'


def _rows(key, rows, t, lang, m, grouped, excerpts):
    subject = m["subject"]
    long = " long" if any(len(r["label"]) > 60 for r in rows) else ""
    # A fact row's source line makes it two lines tall.
    lines = sum(1 + bool(key == "facts" and _fact_source(r)) + bool(r.get("tag") and not grouped) for r in rows)
    height = lines + 2 * excerpts + (len({r["project"] for r in rows}) if grouped else 0)
    few = " few" if len(rows) <= 3 else " dense" if height > 8 else ""
    plain = key == "facts" and not _old_figures(m)
    head = list(t["description_head_fidelity" if key == "description" and m["fidelity"]
                  else "facts_head_plain" if plain else f"{key}_head"])
    if rows and rows[0].get("key"):
        head[0] = t["question_head"]
    bands = _bands(m, t)
    apart = key == "description" and any(r.get("namesake") for r in rows)
    former = key == "reach" and any(r.get("former") for r in rows)
    if former:
        head.insert(3, t["former_head"])
    if key == "description":
        head_html = _head(head, subject) + _swatch_heads(_chart_legend(key, m, t, apart))
    elif key == "facts":
        parts = t["facts_heads"]
        swatches = [("good", parts["current"]), ("low", parts["outdated"]), ("mid", parts["silent"])]
        head_html = _head(head, subject) + _swatch_heads([w for w in swatches if not (plain and w[0] == "low")])
    else:
        head_html = _head(head, subject)
    out, group = [head_html], None
    # Rows of questions are numbered: an excerpt of one points to its number instead of printing it again.
    numbered = _numbered(rows)
    for i, row in enumerate(rows, 1):
        if grouped and row["project"] != group:
            group = row["project"]
            out.append(f'<div class="group">{esc(group)}</div>')
        number = f'<span class="row-n">{i}</span> ' if numbered else ""
        tag = f'<small>{esc(row["tag"])}</small>' if row.get("tag") and not grouped else ""
        label = f'<div>{number}{esc(row["label"])}{tag}</div>'
        if key == "reach":
            foils = ", ".join(f"{name} {n}" for name, n in row["foils"]) or t["no_foils"]
            out.append(f'{label}{_meter(row["named"], row["given"])}'
                       f'<div class="fig">{_of(row["named"], row["given"], t)}</div>'
                       + (f'<div class="fig">{row.get("former") or 0}</div>' if former else "")
                       + f'<div class="foils">{esc(foils)}</div>')
        elif key == "description":
            b, other = row["bands"], row.get("namesake") or 0
            out.append(f'{label}{_bar([(b["4-5"], "good"), (b["3"], "mid"), (b["1-2"], "low"), (other, "namesake")])}'
                       f'<div class="fig">{_of(b["4-5"], row["judged"], t)}</div>'
                       f'<div class="fig">{b["3"]}</div><div class="fig">{b["1-2"]}</div>'
                       + (f'<div class="fig">{other}</div>' if apart else ""))
        else:
            out.append(f'{_fact_label(row, t, lang, number)}{_bar([(row["current"], "good"), (row["outdated"], "low"), (row["silent"], "mid")])}'
                       f'<div class="fig">{_of(row["current"], row["given"], t)}</div>'
                       + (f'<div class="fig">{row["outdated"]}</div>' if not plain else "")
                       + f'<div class="fig">{row["silent"]}</div>')
    classes = "".join(f" {c}" for c, on in (("plain", plain), ("namesakes", apart), ("former", former)) if on)
    grid = (f'<div class="rows {key}-rows{classes}{long}{few}">'
            + "".join(out) + "</div>")
    behind = "".join(_old_pages(r, subject, t) for r in rows if key == "facts")
    if apart:
        labels = list(dict.fromkeys(label for r in rows for label in r.get("namesakes") or {}))
        listed = ", ".join(labels[:-1]) + f" {t['or']} " + labels[-1] if len(labels) > 1 else labels[0]
        behind += f'<p class="note">{esc(t["namesake_note"].format(labels=listed, subject=subject))}</p>'
    return f'<div class="chart">{grid}{behind}</div>'


def _numbered(rows):
    """Whether a slide's rows are its questions, which the table numbers."""
    return bool(rows) and all(r.get("key") for r in rows)


def _old_pages(row, subject, t):
    """Where the old term comes from, by who wrote the page: the reader can act on some of them and not on others."""
    found = [(kind, pages) for kind, pages in (row.get("telling") or {}).items() if pages]
    if not found:
        return ""
    lists = " ".join(f'{t["fact_authors"][kind].format(subject=subject)}: {_listed_pages(pages)}.' for kind, pages in found)
    return f'<p class="note">{esc(t["fact_sites"].format(n=row["outdated"]))} {esc(lists)}</p>'


def _public(name, names):
    """An assistant as the reader knows it: its maker, then its name."""
    for full in names.values():
        if name in (full, full.split(": ", 1)[-1]):
            return full.replace(": ", " ", 1)
    return name


def _rating(excerpt, m, key):
    """How the answer an excerpt comes from was rated: a reader of a favourable figure asks what such an answer says."""
    if key == "reach" or m.get("fidelity"):
        return None
    pieces = _pieces(excerpt.get("text") or "")
    scores = Counter("namesake" if r.get("namesake") else r["score"] for r in m["blocks"]["description"]["responses"]
                     if _quoted_in(pieces, [_plain(r["answer"])]))
    if not scores:
        return None
    score = scores.most_common(1)[0][0]
    return "namesake" if score == "namesake" else "4-5" if score >= 4 else "3" if score >= 3 else "1-2"


def _stated(excerpt, m):
    """Which figure the answer an excerpt comes from states: "current", "both", "outdated" or "silent", as the facts
    chart counts it; None for an answer to no facts question. The reader of a facts slide asks that, not how it was rated."""
    pieces, asked = _pieces(excerpt.get("text") or ""), match_key(excerpt.get("question") or "")
    kinds = Counter(classify(r["answer"], terms) for q in m["blocks"]["facts"]["questions"] if match_key(q["label"]) == asked
                    for r in m["answers_of"].get(q["key"]) or [] if r["answer"] and _quoted_in(pieces, [_plain(r["answer"])])
                    for terms in [fact_terms(q["question"], r.get("day"), q.get("lang"))] if terms)
    if not kinds:
        return None
    return {"current_only": "current", "both": "both", "outdated_only": "outdated", None: "silent"}[kinds.most_common(1)[0][0]]


def _quotes(excerpts, t, names, ratings=(), labels=None, rows=()):
    """The excerpts, each captioned with its assistant, its question and, from `ratings`, what `labels` (by default how
    the answer was rated) says of it. A question among the slide's numbered `rows` is given by its number; one question
    shared by every other excerpt is printed once, above them."""
    if not excerpts:
        return ""
    labels = labels or t["rated"]
    rated = [f' · {esc(labels[r])}' if r else "" for r in ratings] or [""] * len(excerpts)
    at = {match_key(q): i for i, q in enumerate(rows, 1)}
    numbers = [at.get(match_key(e.get("question") or "")) for e in excerpts]
    apart = {match_key(e.get("question") or "") for e, i in zip(excerpts, numbers) if i is None}
    shared = len(apart) == 1 and numbers.count(None) > 1

    def caption(e, i, mark):
        who = esc(_public(e["assistant"], names)) + mark
        if i is not None:
            return f'<b>{esc(t["question"])} {i}</b> · {who}'
        if shared:
            return who
        return f'<b>{esc(t["question"])}:</b> {esc(e["question"])}<br><b>{esc(t["assistant"])}:</b> {who}'
    cards = "".join(f'<figure class="quote"><blockquote>«{esc(e["text"])}»</blockquote><figcaption>{caption(e, i, mark)}'
                    "</figcaption></figure>" for e, i, mark in zip(excerpts, numbers, rated))
    above = next((f'<p class="note"><b>{esc(t["question"])}:</b> {esc(e["question"])}</p>' for e, i in zip(excerpts, numbers)
                  if i is None), "") if shared else ""
    return f'{above}<div class="quotes">{cards}</div>'


def _kicker(text):
    return f'<div class="kicker">{esc(text)}</div>' if text else ""


def _asked(doc, key):
    return ((doc.get("opening") or {}).get("questions") or {}).get(key) or ""


def _group(key, m, t):
    """A group of questions in a few words: slide 2 asks its question, the slides after it name it."""
    return t["groups"][key].format(subject=m["subject"])


def _block_assistants(key, m):
    projects = {r["project"] for r in m["blocks"][key]["questions"]}
    return sorted({a for r in m["method"] if r["name"] in projects for a in r["assistants"]})


def _count_line(key, block, t):
    n = len(block["questions"])
    answers = sum(_measure(key, r)[1] for r in block["rows"])
    count = f'{n} {t["question_one" if n == 1 else "question_many"]}, {answers} {t["answer_many"]}'
    # The facts card reads the answers of questions the other cards count: added up, they would count twice.
    return t["overlap"].format(count=count) if key == "facts" else count


def _origins_line(m, t, lang):
    """Where the questions come from, in the order of the study's origin kinds."""
    known = t["origins"]
    found = [known[k].format(subject=m["subject"]) for k in known if k in m["origins"]]
    return t["origins_line"].format(origins=join(found, lang)) if found else ""


def _reading_key(m):
    """"Some several times" is false of questions that all have more answers than assistants, and "repeated" of a period
    whose projects each ran once, one round."""
    if all(r.get("runs") == 1 and (r.get("rounds") or [1, 1])[1] == 1 for r in m["method"]):
        return "reading_answers_once"
    if m["totals"]["assistants"] == 1:
        return "reading_answers_one"
    always = min(n for n, _ in m["spread"]) > max(len(r["assistants"]) for r in m["method"])
    return "reading_answers_always" if always else "reading_answers"


def _reading_line(m, t, lang):
    """How the figures count: the assistants each question goes to. Projects asking different numbers of assistants get no
    count, which the list of all of them beside it would contradict: the appendix's table names each project's."""
    each = sorted({len(r["assistants"]) for r in m["method"]})
    key = _reading_key(m)
    if len(each) > 1:
        key = "reading_projects_once" if key == "reading_answers_once" else "reading_projects"
    makers = m.get("maker_list") or [m["makers"]]
    return t[key].format(few=each[0], assistants=join(makers, lang))


def _rated(m):
    """Whether a slide draws the rating of the answers: the description and facts blocks do, reach does not."""
    return any(key in present(m) for key in ("description", "facts"))


def _opening_slide(doc, m, t, lang, list_slides):
    """What the report shows, before any finding: why it exists, what it answers, what was asked, how to read a figure.
    Each column gives its question, its count and one question asked; the assistants are named once, below."""
    subject, examples = m["subject"], (doc.get("opening") or {}).get("examples") or {}
    cards = ""
    for key in present(m):
        block = m["blocks"][key]
        texts = {r.get("key"): r["label"] for r in block["questions"]}
        shown = "".join(f"<li>«{esc(texts[k])}»</li>" for k in examples.get(key) or [] if k in texts)
        cards += (f'<div class="card"><div class="card-q">{esc(_asked(doc, key))}</div>'
                  f'<div class="card-count">{esc(_count_line(key, block, t))}</div><ul class="card-ex">{shown}</ul></div>')
    lines = [_reading_line(m, t, lang)]
    if m.get("few") and "reach" in present(m):
        lines.append(t["reading_few"].format(n=max(n for n, _ in m["spread"]), subject=subject))
    if _rated(m):
        lines.append(t["reading_scores"].format(bands=t["bands_line_fidelity" if m["fidelity"] else "bands_line"].format(subject=subject)))
    first, last = list_slides
    lines.append(t["reading_list"].format(n=first) if first == last else t["reading_list_many"].format(n=first, last=last))
    lines += _uncompared(m, t, lang)
    origins = _origins_line(m, t, lang)
    lines = ([origins] if origins else []) + lines
    purpose = f'<p class="read"><b>{esc(t["purpose"])}:</b> {esc(m["purpose"])}</p>' if m["purpose"] else ""
    size = " three" if len(present(m)) > 2 else ""
    return (f'<h1>{esc(t["opening_title"])}</h1>{purpose}<div class="cards{size}">{cards}</div><div class="reading">'
            f'<h2>{esc(t["reading_title"])}</h2><ul>' + "".join(f"<li>{esc(x)}</li>" for x in lines) + "</ul></div>")


def _uncompared(m, t, lang):
    """The sentence of each project whose two buckets share no answer asked and rated the same way: the deck draws no slide
    of what changed for it."""
    several = len(m.get("method") or []) > 1
    out = []
    for c in m.get("changed") or []:
        if c.get("none"):
            said = fill(t["trend_none"][c["none"]], lang, then=_bucket_words(c["before"], lang),
                        now=_bucket_words(c["bucket"], lang))
            out.append(f"{c['name']}: {said}" if several else said)
    return out


def _only_assistant(key, m):
    """The assistant of a block whose answers all come from one, as the reader knows it."""
    asked = _block_assistants(key, m)
    return _public(asked[0], m["names"]) if len(asked) == 1 else None


def _close(f, subject, t):
    """Names a few answers from the subject, each with how many it has more or fewer: a position they could swap with it
    says less than its number."""
    margin = max(2, round(f["b"] * CLOSE_SHARE))
    near = [(n, c) for n, c in f["rivals"] if abs(c - f["a"]) <= margin]
    if not near or not f["a"]:
        return ""
    gaps = [t["close_gap"]["more" if c > f["a"] else "fewer" if c < f["a"] else "same"].format(name=name, n=abs(c - f["a"]))
            for name, c in near]
    names = f' {t["and"]} '.join(filter(None, [", ".join(gaps[:-1]), gaps[-1]]))
    return t["close"].format(names=names, subject=subject)


def _versus(f, subject, t):
    """The subject beside the names the same answers carry: the five named most, the subject among them, its position and
    the names it could swap with."""
    names = sorted([(subject, f["a"], True)] + [(n, c, False) for n, c in f["rivals"]], key=lambda x: (-x[1], not x[2]))
    top = names[:5]
    if not any(me for _, _, me in top):
        top = names[:4] + [next(x for x in names if x[2])]
    listed = " · ".join(f'<b class="me">{esc(name)} {n}</b>' if me else f"{esc(name)} {n}" for name, n, me in top)
    label = f'<b>{esc(f["project"])}.</b> ' if f["project"] else ""
    rank = t["rank"].format(subject=subject, rank=f["rank"], field=f["names"])
    note = _close(f, subject, t)
    return f'{label}<b>{esc(rank)}</b> {esc(t["versus"].format(b=f["b"]))} {listed}.' + (f" {esc(note)}" if note else "")


def _markets(figures, subject, t):
    """The subject's position market by market among the names monitored: the rows count its answers there."""
    listed = " · ".join(f"{esc(_figure_label(f))} <b>{f['rank']}</b>" for f in figures)
    return f'{esc(t["markets_rank"].format(subject=subject, field=figures[0]["names"]))} {listed}.'


def _named_by(f, m, t):
    """On few answers a question, which assistants name the subject: one answer more or less reverses any count."""
    named = sorted(_assistant(model, m["names"]) for model, (n, _) in f["by_model"].items() if n)
    never = sorted(_assistant(model, m["names"]) for model, (n, given) in f["by_model"].items() if given and not n)
    label = f'<b>{esc(_figure_label(f))}.</b> ' if _figure_label(f) else ""
    shown = f'{esc(t["named_by"].format(subject=m["subject"]))} <b>{esc(", ".join(named))}</b>' if named else ""
    if never:
        shown += ("; " if named else "") + f'{esc(t["named_by_none"])} {esc(", ".join(never))}'
    return label + shown + "." if shown else ""


def _counted(f, m, t):
    """The subject and the names monitored with the answers naming each, in the study's order: from a provisional bucket
    an order by answers reads as a ranking that one answer reverses."""
    rivals = dict(f["rivals"])
    listed = " · ".join([f'<b class="me">{esc(m["subject"])} {f["a"]}</b>']
                        + [f"{esc(name)} {rivals.get(name, 0)}" for name in m.get("monitored") or []])
    label = f'<b>{esc(_figure_label(f))}.</b> ' if _figure_label(f) else ""
    return f'{label}{esc(t["versus"].format(b=f["b"]))} {listed}.'


def _provisional_figure(f, m):
    """Whether a figure of the block of presence counts a project whose bucket is provisional."""
    provisional = m.get("provisional") or ()
    if not provisional or f.get("project"):
        return f.get("project") in provisional
    return any(r.get("project") in provisional for r in m["blocks"]["reach"].get("rows") or [])


def _ranking(m, t):
    """The subject among the names monitored, on the first slide of presence: its rows count each topic, this strip the
    whole block. On few answers a question it names the assistants that name the subject instead; from a provisional
    bucket it gives each name's answers in the study's order, with no position."""
    figures, subject = m["blocks"]["reach"]["figures"], m["subject"]
    if m.get("few"):
        lines = [_named_by(f, m, t) for f in figures]
    elif any(_provisional_figure(f, m) for f in figures):
        lines = [_counted(f, m, t) if _provisional_figure(f, m) else _versus(f, subject, t) for f in figures if f["rivals"]]
    elif any(f.get("market") for f in figures) and figures[0]["names"] > 1:
        lines = [_markets(figures, subject, t)]
    else:
        lines = [_versus(f, subject, t) for f in figures if f["rivals"]]
    lines = [x for x in lines if x]
    only = _only_assistant("reach", m)
    if lines and only:
        lines.append(esc(t["one_assistant"].format(assistant=only)))
    return '<div class="ranking">' + "".join(f"<p>{x}</p>" for x in lines) + "</div>" if lines else ""


def _headlines(figures):
    """The figure of a block on the summary, one per project: the markets of a project add up, the projects of different
    audiences do not. [(project or None, a, b)]."""
    out = {}
    for f in figures:
        a, b = out.get(f["project"], (0, 0))
        out[f["project"]] = (a + f["a"], b + f["b"])
    return [(project, a, b) for project, (a, b) in out.items()]


def _several(m):
    """Whether a block of the summary draws a figure per project."""
    return any(len(_headlines(m["blocks"][key]["figures"])) > 1 for key in present(m))


def _caption_kind(key, m):
    """The summary caption of a block's figure."""
    if key == "description" and m["fidelity"]:
        return "description_fidelity"
    return "facts_plain" if key == "facts" and not _old_figures(m) else key


def _headline_html(key, m, t):
    """A block's figure on the summary, over its caption. Several figures stand each under its project's name, on a
    line of its own, and their caption leaves out the subject where it would read as the project's (under a project
    named after a part of the subject, "favourable to <subject>" read as the whole subject's figure); presence still
    counts the answers naming the subject (M39 T16)."""
    shown = _headlines(m["blocks"][key]["figures"])
    kind = _caption_kind(key, m)
    if len(shown) > 1:
        figures = "".join(f'<div class="sum-name">{esc(project)}</div><div class="sum-fig">{a} <small>{t["of"]} {b}</small></div>'
                          for project, a, b in shown)
        return f'<div class="sum-figs many">{figures}<div class="sum-cap">{esc(t["summary_caption_several"][kind].format(subject=m["subject"]))}</div></div>'
    figures = "".join(f'<div class="sum-fig">{a} <small>{t["of"]} {b}</small></div>' for _, a, b in shown)
    caption = t["summary_caption"][kind].format(subject=m["subject"])
    return f'<div class="sum-figs">{figures}<div class="sum-cap">{esc(caption)}</div></div>'


def _summary_slide(doc, m, t, order):
    """Slide 3: per group of questions its figure and what lies behind it, then the first action and where the others
    are. The charts stand on the slides of each group."""
    found = doc.get("found") or {}
    answers = found.get("answers") or {}
    rows = "".join(f'<div class="sum-row"><div class="sum-group">{esc(_group(key, m, t))}</div>{_headline_html(key, m, t)}'
                   f'<p class="sum-a">{esc(answers.get(key) or "")}</p></div>' for key in present(m))
    actions = doc.get("actions") or []
    first = ""
    if actions:
        n = next((i for i, (kind, _, _) in enumerate(order, 1) if kind == "actions"), "")
        first = (f'<p class="sum-action"><b>{esc(t["first_action"])}:</b> {esc(actions[0].get("what") or "")} '
                 f'<span>{esc(t["all_actions"].format(n=n))}</span></p>')
    size = " one" if len(present(m)) == 1 else " several" if _several(m) else ""
    return f'{_kicker(t["found_kicker"])}<h1>{esc(found.get("title"))}</h1><div class="summary{size}">{rows}</div>{first}'


def _question_pages(m, t):
    """The questions, two columns a slide. A last page holding a few stray lines is drawn tighter, so it goes."""
    pages = _flow_questions(m, t, COLUMN_LINES)
    if len(pages) > 1 and len(pages[-1]) == 1 and len(pages[-1][0]) <= 6:
        tight = _flow_questions(m, t, TIGHT_LINES)
        if len(tight) < len(pages):
            return [[["tight"] + column for column in page] for page in tight]
    return pages


def _flow_questions(m, t, capacity):
    """Columns of at most `capacity` lines; a heading stays with what follows it."""
    items = []
    for key in present(m):
        placed = m["blocks"][key]["placed"]
        if placed:
            items.append(("q-group", t["groups"][key].format(subject=m["subject"]), 1.6))
        theme = None
        for q in placed:
            if q["dimension"] != theme:
                theme = q["dimension"]
                items.append(("q-theme", theme, 1.3))
            items.append(("q-line", q["text"], 1 + len(q["text"]) // LINE_CHARS))
    columns, column, used = [], [], 0
    for n, (kind, text, lines) in enumerate(items):
        need, ahead = lines, n
        while items[ahead][0] != "q-line" and ahead + 1 < len(items):
            ahead += 1
            need += items[ahead][2]
        if column and used + need > capacity:
            columns.append(column)
            column, used = [], 0
        column.append((kind, text))
        used += lines
    if column:
        columns.append(column)
    return [columns[i:i + 2] for i in range(0, len(columns), 2)]


def _questions_slide(page, n, pages, m, t):
    total = sum(len(m["blocks"][b]["placed"]) for b in present(m))
    title = t["questions_title"].format(n=total) if pages == 1 else t["questions_more"].format(n=total, page=n, pages=pages)
    tight = any(column[0] == "tight" for column in page)
    cols = "".join("<div>" + "".join(f'<div class="{entry[0]}">{esc(entry[1])}</div>' for entry in column if entry != "tight") + "</div>"
                   for column in page)
    return f'{_kicker(t["appendix"])}<h1>{esc(title)}</h1><div class="question-cols{" tight" if tight else ""}">{cols}</div>'


def _order(doc, m, t):
    """The slides in reading order: (kind, block, slide); a slide of what changed is (changed, project key, comparison).
    The summary opens, what changed since the bucket before follows it, the suggested actions close what the reader reads
    through, the method and the questions follow as an appendix."""
    order = [("cover", None, None), ("opening", None, None), ("found", None, None)]
    order += [("changed", c["key"], c) for c in drawn_changes(m)]
    for key in present(m):
        order += [(key, key, s) for s in (doc.get("blocks") or {}).get(key) or []]
    if _any_sources(m):
        order.append(("sources", None, None))
    order += [("earlier", None, None)] * bool(m.get("earlier")) + [("actions", None, None), ("method", None, None)]
    return order + [("questions", None, page) for page in _question_pages(m, t)]


def _evidence(order, action, n):
    return next((i for i, (_, key, s) in enumerate(order, 1) if key == action.get("block") and s.get("action") == n),
                next((i for i, (_, key, _s) in enumerate(order, 1) if key == action.get("block")), ""))


def _slide_answers(key, slide, m):
    """The answers to the questions a slide draws."""
    block = m["blocks"][key]
    rows = rows_of(key, block, slide)
    keys = {r.get("key") for r in rows} - {None}
    topics = {d for r in rows if not r.get("key") for d in _dimensions(r)}
    return [r for q in block["questions"] if q.get("key") in keys or set(_dimensions(q)) & topics
            for r in m["answers_of"].get(q.get("key"), []) if r["answer"] is not None]


def _row_answers(key, row, m):
    """The answers a row of a slide counts."""
    keys = [row["key"]] if row.get("key") else [q.get("key") for q in m["blocks"][key]["questions"]
                                                 if q.get("project") == row.get("project") and set(_dimensions(q)) & set(_dimensions(row))]
    return [r for k in keys for r in m["answers_of"].get(k, []) if r["answer"] is not None]


def _on_site(source, site):
    return bool(source.get("domain")) and is_owned(source["domain"], [site])


def _citing(answers, site):
    return sum(any(_on_site(s, site) for s in r["sources"]) for r in answers)


def _row_base(action, key, slide, site, m):
    """The row of the slide whose answers the action's reason counts for the site, so that the site's count stands on the
    same base: a count in a sentence of the reason that names the site, on as many answers as a row holds, the row
    where the site has that count first. None when the reason gives the site no count on a row."""
    rows = [(r, _row_answers(key, r, m)) for r in rows_of(key, m["blocks"][key], slide)]
    name = re.compile(rf"(?<![\w.-])(?:{re.escape(site)}|{re.escape(_site_name(site))})(?![\w-])", re.I)
    said = [(int(c.group(1)), int(c.group(4))) for part in SENTENCE.split(action.get("why") or "") if name.search(part)
            for c in COUNT.finditer(part)]
    fits = [(a, r, answers) for a, b in said for r, answers in rows if len(answers) == b]
    best = next(((r, answers) for a, r, answers in fits if _citing(answers, site) == a), None)
    return best or next(((r, answers) for _, r, answers in fits), None)


def _site_counts(action, n, doc, m, by_row=True):
    """Each third party an action names, with the answers that cite it, those answers' total and the row they belong to:
    with `by_row`, the row whose answers the action's reason counts; else, or when the reason counts none, the questions
    of its slide (row None). On the facts slide the pages say it."""
    key = action.get("block")
    slide = next((s for s in (doc.get("blocks") or {}).get(key) or [] if s.get("action") == n), None)
    if slide is None or key not in m["blocks"] or key == "facts":
        return []
    found = []
    for site in dict.fromkeys(map(str.lower, DOMAIN.findall(action.get("what") or ""))):
        if m["author"](site) != "owned":
            row, answers = (by_row and _row_base(action, key, slide, site, m)) or (None, _slide_answers(key, slide, m))
            pages = Counter(p for r in answers for p in {cited_page(s) for s in r["sources"] if _on_site(s, site)} if "/" in p)
            found.append((site, _citing(answers, site), len(answers),
                          min(pages.items(), key=lambda kv: (-kv[1], kv[0])) if pages else None, row and row["label"]))
    return found


def _page_seen(record, action, m, t):
    """What the page an action asks shows, so that the reader needs not open it to know why."""
    url, shows = _address(record["url"]), record["shows"]
    if action.get("class") == "wrong_fact":
        return t["action_shows"].format(url=url, term="», «".join(shows))
    # The names cut after PAGE_NAMES never take the subject's own entry with them: it takes the last place shown.
    named = [s for s in shows if _names_subject(s, m)]
    shown = shows[:PAGE_NAMES]
    if named and not any(s in named for s in shown):
        shown = shows[:PAGE_NAMES - 1] + named[:1]
    return t["action_lists_with" if named else "action_lists"].format(url=url, names=", ".join(shown), subject=m["subject"])


def _says_count(text, site, n, total):
    """Whether a sentence of `text` naming `site` gives it n of total."""
    name = re.compile(rf"(?<![\w.-])(?:{re.escape(site)}|{re.escape(_site_name(site))})(?![\w-])", re.I)
    return any((a, b) == (n, total) for part in SENTENCE.split(text) if name.search(part) for _, _, a, b in _spans(part))


def _counts_page(text, site):
    """Whether a sentence of `text` gives a count beside one of the site's pages: the site's own count drawn under it would
    read as a second figure for the same page."""
    page = re.compile(rf"(?<![\w.-]){re.escape(site)}/\S", re.I)
    return any(_spans(part) for part in SENTENCE.split(text) if page.search(part))


def _why_site(action, n, doc, m, t, slide=None, page=False, counts=True):
    """Why that site: with `counts`, how many answers on the action's slide cite it, unless the action's reason says so;
    with `page`, what its page shows or, for a page the reader checks, the page they cite most."""
    where = t["action_there"].format(slide=slide) if slide else t["action_here"]
    seen = [p for p in action.get("pages") or [] if p.get("shows") and _names_list(p["shows"])]
    lines = []
    for site, citing, total, top, label in _site_counts(action, n, doc, m):
        why = action.get("why") or ""
        if counts and not _says_count(why, site, citing, total) and not _counts_page(why, site):
            lines.append(t["action_site_row"].format(site=site, n=citing, y=total, label=label) if label else
                         t["action_site"].format(site=site, n=citing, y=total, where=where))
        if page and top and not any(site in _address(p.get("url") or "") for p in seen):
            lines.append(t["action_page"].format(page=top[0], n=top[1]))
    if page:
        lines += [_page_seen(p, action, m, t) for p in seen]
    return " ".join(lines)


def _actions_table(doc, order, m, t):
    """The actions in the writer's order, which ranks them by the answers and the part of the reader's purpose each moves,
    each marked as work on the subject's own pages or a request to a third party: the reader controls only the first."""
    head = "".join(f"<th>{esc(c)}</th>" for c in t["actions_head"])
    rows = ""
    for n, a in enumerate(doc.get("actions") or [], 1):
        slide = _evidence(order, a, n)
        site = _why_site(a, n, doc, m, t, slide=slide)
        site = f'<br><span class="site-why">{esc(site)}</span>' if site else ""
        who = t["action_who"]["third" if _is_third(a, m["author"]) else "owned"].format(subject=m["subject"])
        rows += (f'<tr><td class="num">{n}</td><td><span class="who">{esc(who)}</span><br>{esc(a.get("what"))}</td>'
                 f'<td>{esc(a.get("why"))}{site}</td><td class="num">{slide}</td></tr>')
    return f"<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>"


def _namesake(domain, m, subject=None):
    """The name a third party's site shares with the subject, or None: avenello.it beside a subject called Avenello that does
    not own it is another organisation, which a reader takes for the subject's own site. A site of a namesake the period
    recorded is named by that namesake's label."""
    recorded = next((n["label"] for n in m.get("namesakes") or [] if is_owned(domain, n.get("domains") or [])), None)
    if recorded:
        return recorded
    name = _site_name(domain)
    names = {re.sub(r"[\s-]", "", n).casefold() for n in [subject or m.get("subject"), *(m.get("aliases") or [])] if n}
    return name if re.sub(r"[\s-]", "", name).casefold() in names else None


def _site_cell(domain, n, naming, m, t, subject):
    """A third party's site in the sources table: its answers and, on the questions without the name, those naming the
    subject; a site named like the subject says it is another organisation."""
    name = _namesake(domain, m, subject)
    other = f", {t['namesake'].format(name=name)}" if name else ""
    if domain in naming:
        return t["site_naming"].format(domain=domain, n=n, k=naming[domain], subject=subject)[:-1] + other + ")"
    return f"{domain} ({n}{other})"


def _reviews_cell(reviews, t):
    """The review sites a group's answers cite, on one line with the answers citing any of them: each site once, by its
    domain cited most."""
    first = {}
    for d in reviews["domains"]:
        first.setdefault(_site_name(d).casefold(), d)
    sites = t["reviews"].format(sites=", ".join(list(first.values())[:SITES_SHOWN]))
    return f"{sites} ({reviews['answers']})"


def _action_sites(doc, t):
    """The sites the actions are about, each with the numbers of every action naming it: the reader sees why these and
    no others. A site keeping its first action's number alone read as concerning that action only (M39 T17)."""
    sites = {}
    for n, a in enumerate(doc.get("actions") or [], 1):
        for d in map(str.lower, DOMAIN.findall(a.get("what") or "")):
            if n not in sites.setdefault(d, []):
                sites[d].append(n)

    def listed(items):
        return ", ".join(items[:-1]) + f' {t["and"]} ' + items[-1] if len(items) > 1 else "".join(items)
    found = [t["action_ref" if len(ns) == 1 else "action_refs"].format(site=d, n=listed([str(n) for n in ns]))
             for d, ns in sites.items()]
    return t["sources_actions"].format(sites=listed(found)) if found else ""


def _sources_table(doc, m, t, subject):
    """The answers citing each kind of source, block by block. The competitors' pages are a column only when a foil
    carries its domains: without them the column printed 0 beside a competitor's site listed among the others (M39 T17)."""
    kinds = ("owned", "foil", "third_only") if m.get("foil_sites") else ("owned", "third_only")
    group, owned, foil, third, sites = t["sources_head"]
    heads = [group, owned, *([foil] if m.get("foil_sites") else []), third, sites]
    head = "".join(f"<th>{esc(c.format(subject=subject))}</th>" for c in heads)
    named = " ".join(a.get("what") or "" for a in doc.get("actions") or [])
    rows = []
    for key in present(m):
        s = m["blocks"][key]["sources"]
        if not s["with_sources"]:
            continue
        n = s["answers"]
        cells = "".join(f'<td><span class="fig">{_of(s[k], n, t)}</span>{_meter(s[k], n, True)}</td>' for k in kinds)
        # A site an action names is on the slide, whatever its rank: the reader asks why that one. Review sites stand
        # together, on one line.
        shown = {d["domain"]: d["answers"] for d in s["third_domains"] if not _review(d["domain"])}
        shown.update({d: n for d, n in s["third_all"].items() if d in named and not _review(d)})
        # Beside a site an action names, how many of its answers name the subject: the reader asks it for a place there.
        naming = {d: k for d, k in (s.get("third_naming") or {}).items() if d in named} if key == "reach" else {}
        cells_of = [(c, _site_cell(d, c, naming, m, t, subject)) for d, c in shown.items()]
        reviews = s.get("reviews") or {}
        if reviews.get("answers") and (len(shown) < 5 or reviews["answers"] >= min(shown.values())):
            cells_of.append((reviews["answers"], _reviews_cell(reviews, t)))
        domains = ", ".join(cell for _, cell in sorted(cells_of, key=lambda x: -x[0])) or t["no_sites"]
        rows.append(f'<tr><td class="class">{esc(t["groups"][key].format(subject=subject))}</td>{cells}<td>{esc(domains)}</td></tr>')
    table = f'<table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table>'
    pages = Counter()
    for key in present(m):
        pages.update(dict(m["blocks"][key]["sources"]["owned_pages"]))
    cited = ", ".join(f"{p} ({n})" for p, n in sorted(pages.items(), key=lambda kv: (-kv[1], kv[0]))[:4])
    note = _action_sites(doc, t)
    note += " " + t["owned_pages"].format(subject=subject, pages=cited) if cited else ""
    return table + (f'<p class="note">{esc(note.strip())}</p>' if note.strip() else "")


def _ran(row, t):
    """How many times each question was put to each assistant in the period, over how many runs when there are several
    and their count differs, and how often the project is scheduled. A snapshot has no schedule to print, and its single
    run is on the cover (M53)."""
    runs = row.get("runs") or 1
    asked = row.get("asked") or runs * (row.get("rounds") or (1, 1))[1]
    parts = [t["times_asked"]["one" if asked == 1 else "many"].format(n=asked)]
    if 1 < runs != asked:
        parts.append(t["readings"]["one" if runs == 1 else "many"].format(n=runs))
    planned = t["frequency"].get(row.get("schedule"))
    return ", ".join(parts + [planned] * bool(planned))


def _changed_assistants(m, t, lang):
    """The sentences saying which assistants the questions are put to before and after a change of project."""
    return [fill(t["assistants_changed" if c["pooled"] else "assistants_changed_then"], lang,
                 date=fmt_date(c["date"], lang), before=", ".join(c["before"]), after=", ".join(c["after"]))
            for c in m.get("changes") or ()]


def _method(doc, m, t, lang="en"):
    head = "".join(f"<th>{esc(c)}</th>" for c in t["method_head"])
    rows = "".join(f'<tr><td class="class">{esc(r["name"])}</td><td class="num">{r["questions"]}</td>'
                   f'<td>{esc(", ".join(r["assistants"]))}</td><td class="num">{r["answers"]}</td>'
                   f'<td>{esc(_ran(r, t))}</td></tr>' for r in m["method"])
    method = doc.get("method") or {}
    # How an answer is rated is said on slide 2; a competitor's count leaving out the questions naming it, here.
    left_out = any(f.get("left_out") for f in (m["blocks"].get("reach") or {}).get("figures") or [])
    # The share of favourable answers has no competitor's beside it: the summary draws it alone.
    unasked = "description" in present(m) and not m["fidelity"]
    limits = ([t["limit_versions"]] + [t["left_out"]] * left_out + [t["limit_unasked"].format(subject=m["subject"])] * unasked
              + (method.get("limits") or []))
    scope = t["scope_note"] if len({tuple(r["assistants"]) for r in m["method"]}) > 1 else ""
    left = f'<p>{esc(scope)}</p>' if scope else ""
    left += "".join(f"<p>{esc(x)}</p>" for x in _changed_assistants(m, t, lang))
    left += f'<h2>{esc(t["limits_title"])}</h2><ul>' + "".join(f"<li>{esc(x)}</li>" for x in limits) + "</ul>"
    monitored = f'<h2>{esc(t["monitored_title"])}</h2><p>{esc(", ".join(m["monitored"]))}</p>' if m["monitored"] else ""
    right = (f'{monitored}<h2>{esc(t["where_title"])}</h2><p>{esc(t["where"])}</p><h2>{esc(t["ask_title"])}</h2><ul>'
             + "".join(f"<li>{esc(x)}</li>" for x in method.get("ask") or []) + "</ul>")
    return (f'{_kicker(t["appendix"])}<h1>{esc(t["method_title"])}</h1><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>'
            f'<div class="method-cols"><div>{left}</div><div>{right}</div></div>')


def _rounded(metric, value):
    """A figure of `record` as the table shows it: a mean to one decimal, a share as a whole percentage."""
    return round_half_up(value, 1) if metric == "mean" else int(fmt_percent(value)[:-1])


def _shown_pair(metric, f, lang, t=None):
    """(before, now, difference) of a figure as the slide writes them: the difference is that of the two values shown, so
    the row adds up as the reader reads it."""
    a, b = _rounded(metric, f["before"]), _rounded(metric, f["now"])
    if metric == "mean":
        diff = round_half_up(b - a, 1)
        sign = "+" if diff > 0 else "\u2212" if diff < 0 else ""
        return fmt_decimal(a, lang), fmt_decimal(b, lang), sign + fmt_decimal(abs(diff), lang)
    diff = b - a
    sign = "+" if diff > 0 else "\u2212" if diff < 0 else ""
    points = (t or DECK[lang])["points"][abs(diff) != 1].format(n=abs(diff))
    return f"{a}%", f"{b}%", sign + points


def _bucket_words(entry, lang, short=False):
    """A bucket as the reader reads it: "October 2026", "week of 5 October 2026", "Q4 2026"; `short`, as an axis or a
    column heads it: "Oct 2026", "5 Oct", "Q4 2026"."""
    t = DECK[lang]
    start = parse_time(entry["start"]).date()
    month = MONTHS[lang][start.month - 1]
    if entry["size"] == "quarter":
        return t["quarter_short" if short else "quarter"].format(n=(start.month - 1) // 3 + 1, year=start.year)
    if entry["size"] == "week":
        return f"{start.day} {month[:3]}" if short else fill(t["week_of"], lang, date=fmt_date(start, lang))
    return f"{month[:3]} {start.year}" if short else f"{month} {start.year}"


def _period_words(period, lang):
    """What the footer and the cover name as the period: its bucket ("dicembre 2026", "settimana 2026-W49", "Q4 2026"), or
    for a period file with none (a snapshot, an old file) the days from its first run to its last."""
    bucket = period.get("bucket")
    if not bucket:
        return span(period["from"], period["to"], lang)
    t, start = DECK[lang], parse_time(bucket["start"]).date()
    if bucket["size"] == "week":
        year, week = start.isocalendar()[:2]
        return t["week_named"].format(week=f"{year}-W{week:02d}")
    return _bucket_words(bucket, lang)


def _model_name(model, names):
    """A model as the reader knows it: its public name without the maker, or its id without the vendor when no name is
    known; never the id."""
    return names[model].split(": ", 1)[-1] if names.get(model) else model.split("/", 1)[-1]


def _vendor_names(series, names):
    """{vendor: the name the legend gives it}: the maker its models' public names give ("OpenAI: GPT-5"), else its one
    model's name, else the vendor of the id."""
    models = {}
    for e in series:
        for v, p in e["vendors"].items():
            models.setdefault(v, set()).update(p["models"])
    out = {}
    for v, ms in models.items():
        makers = {names[x].rpartition(": ")[0] for x in ms if names.get(x)} - {""}
        out[v] = sorted(makers)[0] if makers else _model_name(next(iter(ms)), names) if len(ms) == 1 else v
    return out


# The chart of the slide of what changed, in the units of its viewBox, which the page draws at that size.
TREND_W, TREND_H = 640, 236
TREND_LEFT, TREND_RIGHT, TREND_TOP, TREND_BOTTOM = 26, 124, 14, 26
TREND_LABELS = 8
TREND_DOTS = 26
SERIES_COLOURS = 8


def _spread(ys, gap, low, high):
    """`ys` moved apart to at least `gap` each, in order, kept within [low, high]."""
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    placed = [ys[i] for i in order]
    for i in range(1, len(placed)):
        placed[i] = max(placed[i], placed[i - 1] + gap)
    if placed and placed[-1] > high:
        placed[-1] = high
        for i in range(len(placed) - 2, -1, -1):
            placed[i] = min(placed[i], placed[i + 1] - gap)
    out = list(ys)
    for i, y in zip(order, placed):
        out[i] = max(low, y)
    return out


def _trend(c, names, t, lang):
    """The chart of a comparison (`c`, or a project's record): over the buckets of its `series`, one line per vendor of the
    mean rating of its answers, broken where a bucket has none; a ring and the model's name where a vendor answers with a
    model it did not answer with before; the two buckets compared shaded. The line is descriptive and carries no label
    of change. Empty when the record holds no series."""
    series = c.get("series") or []
    if not series:
        return ""
    vendors = sorted({v for e in series for v in e["vendors"]})
    shown = _vendor_names(series, names)
    n, width, height = len(series), TREND_W - TREND_LEFT - TREND_RIGHT, TREND_H - TREND_TOP - TREND_BOTTOM
    step = width / (n - 1) if n > 1 else width

    def x(i):
        return TREND_LEFT + (step * i if n > 1 else width / 2)

    def y(value):
        return TREND_TOP + height * (5 - value) / 4

    compared = [i for i, e in enumerate(series) if e["start"] in (c["before"]["start"], c["bucket"]["start"])]
    parts = []
    if compared:
        left = max(TREND_LEFT, x(min(compared)) - step / 2)
        right = min(TREND_LEFT + width, x(max(compared)) + step / 2)
        parts.append(f'<rect class="trend-band" x="{left:.1f}" y="{TREND_TOP}" width="{right - left:.1f}" height="{height}"/>')
    for value in range(1, 6):
        parts.append(f'<line class="trend-grid" x1="{TREND_LEFT}" x2="{TREND_LEFT + width}" y1="{y(value):.1f}" y2="{y(value):.1f}"/>'
                     f'<text class="trend-y" x="{TREND_LEFT - 8}" y="{y(value) + 4:.1f}" text-anchor="end">{value}</text>')
    every = math.ceil(n / TREND_LABELS)
    for i, e in enumerate(series):
        if (n - 1 - i) % every == 0 or i in compared:
            bold = " trend-now" if i in compared else ""
            parts.append(f'<text class="trend-x{bold}" x="{x(i):.1f}" y="{TREND_H - 6}" text-anchor="middle">'
                         f'{esc(_bucket_words({**c["bucket"], "start": e["start"]}, lang, short=True))}</text>')
    ends, marks, gaps = [], [], False
    for j, v in enumerate(vendors):
        colour = f"var(--sl-series-{j + 1})" if j < SERIES_COLOURS else "var(--sl-rival)"
        d, dots, before, previous = [], [], None, None
        for i, e in enumerate(series):
            p = e["vendors"].get(v)
            if p is None:
                continue
            joined = previous == i - 1
            gaps = gaps or (previous is not None and not joined)
            d.append(f'{"L" if joined else "M"}{x(i):.1f} {y(p["mean"]):.1f}')
            isolated = all(series[k]["vendors"].get(v) is None for k in (i - 1, i + 1) if 0 <= k < n)
            if n <= TREND_DOTS or isolated:
                dots.append(f'<circle class="trend-dot" cx="{x(i):.1f}" cy="{y(p["mean"]):.1f}" r="4" fill="{colour}"/>')
            new = [m for m in p["models"] if before is not None and m not in before]
            if new:
                label = ", ".join(_model_name(m, names) for m in new)
                marks.append(f'<g class="trend-change"><circle cx="{x(i):.1f}" cy="{y(p["mean"]):.1f}" r="8" stroke="{colour}"/>'
                             f'<text x="{x(i):.1f}" y="{y(p["mean"]) - 13:.1f}" text-anchor="middle">{esc(label)}</text></g>')
            before, previous, end = set(p["models"]), i, p
        parts.append(f'<path class="trend-line" data-vendor="{esc(v)}" stroke="{colour}" d="{" ".join(d)}"/>')
        parts += dots
        if previous == n - 1:
            ends.append((y(end["mean"]), f'{shown[v]} {fmt_decimal(end["mean"], lang)}'))
    parts += marks
    placed = _spread([e[0] for e in ends], 15, TREND_TOP + 4, TREND_TOP + height + 4)
    parts += [f'<text class="trend-end" x="{x(n - 1) + 14:.1f}" y="{yy + 4:.1f}">{esc(text)}</text>'
              for yy, (_, text) in zip(placed, ends)]
    legend = "".join(f'<span><i style="background: var(--sl-series-{j + 1})"></i>{esc(shown[v])}</span>' if j < SERIES_COLOURS
                     else f'<span><i style="background: var(--sl-rival)"></i>{esc(shown[v])}</span>' for j, v in enumerate(vendors))
    caption = fill(t["trend_caption"], lang, by=t["by_bucket"][c["bucket"]["size"]])
    caption += (" " + t["trend_new"]) * bool(marks) + (" " + t["trend_gap"]) * gaps
    svg = (f'<svg viewBox="0 0 {TREND_W} {TREND_H}" xmlns="http://www.w3.org/2000/svg" role="img" '
           f'aria-label="{html.escape(caption, quote=True)}">{"".join(parts)}</svg>')
    return (f'<div class="trend-chart"><div class="trend-legend">{legend}</div><div class="trend-plot">{svg}</div>'
            f'<p class="trend-cap">{esc(caption)}</p></div>')


def _row_figure(c, metric):
    """The figure of a row of the slide of what changed: the headline's before, now and effect, which its label is
    computed from, else the record's pooled figure of the project. None when the record has neither."""
    return (c.get("headlines") or {}).get(metric) or c["figures"].get(metric)


def _trend_table(c, m, t, lang):
    """Both buckets' figures on the cells they share, the difference of each and its label."""
    then, now = _bucket_words(c["before"], lang, short=True), _bucket_words(c["bucket"], lang, short=True)
    head = "".join(f"<th>{esc(h)}</th>" for h in ("", then, now, t["trend_difference"], t["trend_label"]))
    rows = []
    for metric in METRICS:
        f = _row_figure(c, metric)
        if not f:
            continue
        label = t["trend_rows"]["favourable_fidelity" if metric == "favourable" and m["fidelity"] else metric]
        cells = "".join(f'<td class="num">{esc(v)}</td>' for v in _shown_pair(metric, f, lang, t))
        cells += f'<td class="label">{esc(_label_words((c.get("headlines") or {}).get(metric), t))}</td>'
        rows.append(f'<tr><td>{esc(label.format(subject=m["subject"]))}</td>{cells}</tr>')
    return f'<table class="trend-table"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table>'


def _changed_slide(doc, c, m, t, lang):
    """What changed in one project since the bucket before: the writer's title and read, the chart over the buckets in
    history, both buckets' figures on the answers they share, and what those answers are."""
    texts = (doc.get("changed") or {}).get(c["key"]) or {}
    then, now = _bucket_words(c["before"], lang), _bucket_words(c["bucket"], lang)
    kicker = fill(t["trend_kicker"], lang, now=now, then=then)
    kicker = kicker[:1].upper() + kicker[1:]
    if len(m.get("changed") or []) > 1:
        kicker = f"{c['name']} · {kicker}"
    if c["none"]:
        note = fill(t["trend_none"][c["none"]], lang, then=then, now=now)
        side = ""
    else:
        # Italian puts the noun after the first count ("1 assistente su 3"), English after the second ("1 of 3 assistants").
        counted = 0 if lang == "it" else 1
        note = t["trend_basis"].format(models=c["models"][0], all_models=c["models"][1], questions=c["questions"][0],
                                       all_questions=c["questions"][1], both=t["in_both"][c["bucket"]["size"]],
                                       assistants=t["trend_assistants"][c["models"][counted] != 1],
                                       asked=t["trend_questions"][c["questions"][counted] != 1])
        side = _trend_table(c, m, t, lang)
    return (f'{_kicker(kicker)}<h1>{esc(texts.get("title"))}</h1><p class="read">{esc(_read(texts))}</p>'
            f'<div class="trend">{_trend(c, m["names"], t, lang)}<div class="trend-side">{side}'
            f'<p class="note">{esc(note)}</p></div></div>')


def _table(heads, rows, dates, lang):
    head = "".join(f"<th>{esc(fill(c, lang, **dates))}</th>" for c in heads)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def _earlier_slide(doc, m, t, lang):
    earlier = doc.get("earlier") or {}
    dates = {"then": fmt_date(m["earlier"]["date"], lang), "now": fmt_date(doc["date"], lang)}
    rows = [(esc(a["what"]), esc(a["then"]), esc(now)) for a, now in zip(m["earlier"]["actions"], earlier.get("now") or [])]
    return (f'{_kicker(fill(t["earlier_kicker"], lang, **dates))}<h1>{esc(earlier.get("actions_title"))}</h1>'
            f'{_table(t["earlier_head"], rows, dates, lang)}<p class="note">{esc(t["earlier_note"])}</p>')


def _actions_note(m, t):
    """A snapshot has no next report to promise: it says what asking again would show."""
    return t["actions_note_once" if m.get("snapshot") else "actions_note"]


def _slide_html(kind, key, slide, doc, m, order, t, lang):
    subject = m["subject"]
    if kind == "opening":
        lists = [i for i, entry in enumerate(order, 1) if entry[0] == "questions"]
        return _opening_slide(doc, m, t, lang, (lists[0], lists[-1]))
    if kind == "found":
        return _summary_slide(doc, m, t, order)
    if kind == "changed":
        return _changed_slide(doc, slide, m, t, lang)
    if kind == "earlier":
        return _earlier_slide(doc, m, t, lang)
    if kind == "actions":
        return (f'{_kicker(t["actions_kicker"])}<h1>{esc(doc.get("actions_title") or "")}</h1>{_actions_table(doc, order, m, t)}'
                f'<p class="note">{esc(_actions_note(m, t))}</p>')
    if kind == "sources":
        sources = doc.get("sources") or {}
        return (f'{_kicker(t["sources_kicker"])}<h1>{esc(sources.get("title"))}</h1><p class="read">{esc(sources.get("read"))}</p>'
                + _sources_table(doc, m, t, subject))
    if kind == "method":
        return _method(doc, m, t, lang)
    if kind == "questions":
        pages = [entry[2] for entry in order if entry[0] == "questions"]
        return _questions_slide(slide, pages.index(slide) + 1, len(pages), m, t)
    block = m["blocks"][key]
    rows = rows_of(key, block, slide)
    grouped = len({r["project"] for r in rows}) > 1 and not doc.get("same_audience")
    excerpts = slide.get("excerpts") or []
    marks = (([_stated(e, m) for e in excerpts], {**t["stated"], **({} if _old_figures(m) else t["stated_plain"])})
             if key == "facts"
             else ([_rating(e, m, key) for e in excerpts], t["rated"]))
    out = (f'{_kicker(_group(key, m, t))}<h1>{esc(slide.get("title"))}</h1><p class="read">{esc(_read(slide))}</p>'
           + _rows(key, rows, t, lang, m, grouped, len(excerpts)) + (_ranking(m, t) if _ranks(doc, key, slide) else "")
           + _quotes(excerpts, t, m["names"], *marks, rows=[r["label"] for r in rows] if _numbered(rows) else ()))
    n = slide.get("action")
    if n is not None and 1 <= n <= len(doc.get("actions") or []):
        label = t["action"].format(n=n)
        site = _why_site(doc["actions"][n - 1], n, doc, m, t, page=True, counts=False)
        out += f'<div class="strip"><b>{esc(label)}:</b> {esc(doc["actions"][n - 1].get("what"))}{" " + esc(site) if site else ""}</div>'
    return out


def _cover_kind(m, t):
    """Which report this is: a snapshot promises no next one."""
    return t["cover_once" if m.get("snapshot") else "cover_first" if m["first"] else "cover_next"]


def _cover_line(m, who, t):
    """What was asked and the answers collected; with questions of both kinds, the answers to each, which the next slide
    shows apart."""
    totals = m["totals"]
    assistants = t["assistant_one"] if totals["assistants"] == 1 else t["assistant_many"]
    by_block = totals.get("by_block") or {}
    parts = (t["cover_parts"].format(reach=by_block["reach"], description=by_block["description"], subject=m["subject"])
             if by_block.get("reach") and by_block.get("description") else "")
    return t["cover_what_repeated" if m["repeated"] else "cover_what"].format(questions=totals["questions"], assistants=assistants,
                                                                              who=who, answers=totals["answers"], parts=parts)


def _tight_units(text):
    """A figure and its unit stay on one line."""
    return re.sub(r"(?<=\d) (?=[€£$%])", "\u00a0", text)


def _slides(study, period, doc, m, chosen):
    """(the slides in reading order, each slide's <section>)."""
    lang = study["report_language"]
    t = DECK[lang]
    order = _order(doc, m, t)
    subject = m["subject"]
    days = _period_words(period, lang)
    logo = f'<img src="{html.escape(chosen["logo"], quote=True)}" alt="">' if chosen.get("logo") else ""
    who = (doc.get("opening") or {}).get("who") or ""
    by = f'<div class="cover-line">{esc(t["cover_by"].format(by=m["by"]))}</div>' if m["by"] else ""
    cover = (f'<section class="slide cover"><div class="band"></div><div class="cover-body">{logo}'
             f'<h1>{esc(t["cover_title"].format(subject=subject))}</h1>'
             f'<div class="cover-what">{esc(_cover_line(m, who, t))}</div>'
             f'<div class="cover-kind">{esc(_cover_kind(m, t))} · {esc(days)}</div>{by}</div></section>')
    slides = [cover]
    for n, (kind, key, slide) in enumerate(order[1:], 2):
        foot = (f'<footer class="foot"><span>{logo}{esc(subject)} · {esc(days)}</span><span>{n} / {len(order)}</span></footer>')
        actions = len(doc.get("actions") or [])
        extra = (" few-actions" if actions <= 3 else " many-actions" if actions == MAX_ACTIONS else "") if kind == "actions" else ""
        slides.append(f'<section class="slide {kind}{extra}">{_slide_html(kind, key, slide, doc, m, order, t, lang)}{foot}</section>')
    return order, [_tight_units(s) for s in slides]


def page_of(root, date=None, option=None):
    """(the deck as one HTML page, its slides)."""
    folder, date, study, period, doc = load(root, date)
    if doc is None:
        raise Refused(f"no deck for {date}: run deck --date {date} and write its text first")
    chosen, _ = sentl_theme.resolve(folder, option)
    lang = study["report_language"]
    m = build_model(folder, study, period, doc)
    _, slides = _slides(study, period, doc, m, chosen)
    days = _period_words(period, lang)
    font = f'<link rel="stylesheet" href="{html.escape(chosen["font_url"], quote=True)}">' if chosen.get("font_url") else ""
    style = sentl_theme.variables(chosen) + STYLE + (chosen.get("css") or "")
    text = (f'<!doctype html>\n<html lang="{html.escape(lang)}"><head><meta charset="utf-8"><title>{esc(m["subject"])} · {esc(days)}</title>'
            f"{font}<style>{style}</style></head><body>\n" + "\n".join(slides) + "\n</body></html>\n")
    return _tight_units(text), len(slides)


def _on_slide(kind, key, n, slide, doc):
    """The writer's texts a slide prints, as `check` names them."""
    if kind in BLOCKS:
        action = slide.get("action")
        strip = f", or the what of action {action}" if isinstance(action, int) and 1 <= action <= len(doc.get("actions") or []) else ""
        return f"the title, observed, explanation or excerpts of {key} slide {n}{strip}"
    return {"cover": "the opening's who", "opening": "the opening's questions or examples, or the purpose in study.json",
            "found": "the found title or answers, or the what of action 1", "changed": f"the changed title, observed or explanation of {key}",
            "earlier": "the earlier actions_title or now", "actions": "the actions title, or the what and why of the actions",
            "sources": "the sources title or read", "method": "the method limits or ask"}.get(kind, "its texts")


def _overflowing(folder, study, period, doc, m):
    """The slides the estimate finds taller than their page, which the print would carry onto one more. A deck that
    passes here still prints with `pdf`, whose page count is the final word. The lists of questions are flowed
    by the code, never by the writer, and a summary still over its page with each of the writer's texts cut to one
    word is the code's to fix: no text the writer shortens makes it fit."""
    chosen = sentl_theme.resolve(folder)[0]
    css = STYLE + (chosen.get("css") or "")
    order, slides = _slides(study, period, doc, m, chosen)
    seen, out = Counter(), []
    for n, ((kind, key, slide), height) in enumerate(zip(order, fit.heights("".join(slides), css)), 1):
        seen[key] += 1
        if kind == "questions" or height <= fit.PAGE_HEIGHT:
            continue
        if kind == "found" and fit.heights(_slides(study, period, _least(doc), m, chosen)[1][n - 1], css)[0] > fit.PAGE_HEIGHT:
            out.append(f"the figures the code draws on slide {n} run over the page by themselves: report it")
            continue
        lines = math.ceil((height - fit.PAGE_HEIGHT) / READ_LINE)
        out.append(f"slide {n} runs over its page by about {lines} line{'s' * (lines > 1)} of text: shorten "
                   f"{_on_slide(kind, key, seen[key], slide, doc)}")
    return out


def _least(doc):
    """`doc` with the writer's texts on the summary cut to their first word: the least room they can take."""
    first = lambda text: (str(text or "").split() or [""])[0]
    found = doc.get("found") or {}
    actions = [dict(a) for a in doc.get("actions") or []]
    if actions:
        actions[0]["what"] = first(actions[0].get("what"))
    return {**doc, "actions": actions, "found": {**found, "title": first(found.get("title")),
                                                 "answers": {k: first(a) for k, a in (found.get("answers") or {}).items()}}}


def _slide_texts(kind, key, n, slide, doc):
    """(field, text) of the writer's texts a slide prints, as `check` names them."""
    if kind in BLOCKS:
        out = [(f"{key} title", slide.get("title") or ""), (f"{key} read", _read(slide))]
        out += [(f"excerpt {i} of {key} slide {n}", e.get("text") or "") for i, e in enumerate(slide.get("excerpts") or [], 1)]
        action = slide.get("action")
        if isinstance(action, int) and 1 <= action <= len(doc.get("actions") or []):
            out.append((f"action {action} what", doc["actions"][action - 1].get("what") or ""))
        return out
    if kind == "opening":
        return [(f"opening question {k}", q) for k, q in ((doc.get("opening") or {}).get("questions") or {}).items()]
    if kind == "found":
        found, actions = doc.get("found") or {}, doc.get("actions") or []
        return ([("found title", found.get("title") or "")] + [(f"found answer {k}", a) for k, a in (found.get("answers") or {}).items()]
                + [("action 1 what", actions[0].get("what") or "")] * bool(actions))
    if kind == "actions":
        return [("actions title", doc.get("actions_title") or "")] + [
            (f"action {i} {f}", a.get(f) or "") for i, a in enumerate(doc.get("actions") or [], 1) for f in ("what", "why")]
    if kind == "changed":
        texts = (doc.get("changed") or {}).get(key) or {}
        return [(f"changed {key} title", texts.get("title") or ""), (f"changed {key} read", _read(texts))]
    if kind == "earlier":
        earlier = doc.get("earlier") or {}
        return [("earlier actions_title", earlier.get("actions_title") or "")] + [
            (f"earlier action {i} now", x) for i, x in enumerate(earlier.get("now") or [], 1)]
    if kind == "sources":
        return [(f"sources {f}", (doc.get("sources") or {}).get(f) or "") for f in ("title", "read")]
    if kind == "method":
        method = doc.get("method") or {}
        return [("method limit", x) for x in method.get("limits") or []] + [("method question", x) for x in method.get("ask") or []]
    return []


def _wordy(folder, study, period, doc, m):
    """The content slides holding more words than SLIDE_WORDS, and the summary whose writer's texts hold more than
    SUMMARY_WORDS, each with the writer's longest texts on it; the cover and the list of questions are not read as a
    slide is. The labels and figures the code draws on the summary are not counted: the page-fit check guards them."""
    chosen = sentl_theme.resolve(folder)[0]
    order, slides = _slides(study, period, doc, m, chosen)
    seen, out = Counter(), []
    for n, ((kind, key, slide), section) in enumerate(zip(order, slides), 1):
        seen[key] += 1
        if kind in ("cover", "questions"):
            continue
        texts = sorted(((f, words(x)) for f, x in _slide_texts(kind, key, seen[key], slide, doc) if words(x)), key=lambda fx: -fx[1])
        if kind == "found":
            count, ceiling, held = sum(w for _, w in texts), SUMMARY_WORDS, "words of the writer's texts"
        else:
            shown = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<footer.*?</footer>", "", section)))
            count, ceiling, held = words(shown), SLIDE_WORDS, "words"
        if count <= ceiling:
            continue
        longest = ", ".join(f"{f} ({w} words)" for f, w in texts[:3])
        out.append(f"slide {n} holds {count} {held}, at most {ceiling}{' on the summary' * (kind == 'found')}: "
                   + (f"shorten {longest}" if longest else "it holds no text of the writer's: report it"))
    return out


def pages(path):
    """The pages of a PDF: from pdfinfo where installed, otherwise from its page objects."""
    exe = shutil.which("pdfinfo")
    if exe:
        done = subprocess.run([exe, str(path)], capture_output=True, text=True)
        found = re.search(r"^Pages:\s+(\d+)", done.stdout, re.M)
        if found:
            return int(found.group(1))
    return len(re.findall(rb"/Type\s*/Page\b", Path(path).read_bytes()))


def _spilling(path, count, total):
    """The slides that run over their page, read from the numbers in the pages' feet, where pdftotext is installed."""
    exe = shutil.which("pdftotext")
    if not exe:
        return []
    out, last = [], 1
    for page in range(1, count + 1):
        text = subprocess.run([exe, "-f", str(page), "-l", str(page), str(path), "-"], capture_output=True, text=True).stdout
        found = re.search(rf"(\d+)\s*/\s*{total}\s*$", text.replace("\f", "").strip())
        if found:
            last = int(found.group(1))
        elif page > 1:
            out.append(last + 1)
    return sorted(set(out))


def render(root, date=None, option=None, printer=None, skip_check=False):
    """reports/<date>.deck.html and .pdf; the copy to send goes to reports/share/. The message opens with what of the
    theme fell back, such as a logo that cannot be read."""
    folder, date, study, period, doc = load(root, date)
    if doc is None:
        raise Refused(f"no deck for {date}: run deck --date {date} and write its text first")
    if not skip_check:
        # The estimate of each slide's height is left to the print, whose page count is the final word.
        found = problems_of(folder, study, period, doc, layout=False)
        if found:
            raise Refused(f"the deck fails check on {len(found)} point(s): run check on it, then pdf again")
    text, slides = page_of(root, date, option)
    notes = "".join(f"{note}. " for note in sentl_theme.resolve(folder, option)[1])
    target = folder.path("reports", f"{date}.deck.html")
    pdf = folder.path("reports", f"{date}.deck.pdf")
    write_text(target, text)
    engine, failures = (printer or report_pdf.print_pdf)(target, pdf, ENGINES)
    if not engine:
        why = "; ".join(failures) or "no PDF engine (chromium, google-chrome, weasyprint) is on this machine"
        return f"{notes}Wrote {target}. The PDF was not written ({why}): open the page in a browser and print it to PDF."
    count = pages(pdf)
    if count != slides:
        over = _spilling(pdf, count, slides)
        where = f" (slide {', '.join(map(str, over))} runs over)" if over else ""
        raise Refused(f"{count} pages for {slides} slides{where}: shorten the text of that slide, then pdf again")
    name = report_pdf.share_name(folder, study, date)
    shared = folder.path("reports", "share")
    shared.mkdir(exist_ok=True)
    copy = shared / f"{name}.pdf"
    shutil.copyfile(pdf, copy)
    return f"{notes}Wrote {target} and {pdf} ({slides} slides, engine: {engine}). To send: {copy}"
