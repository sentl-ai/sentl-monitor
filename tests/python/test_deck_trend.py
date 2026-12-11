"""M48: the deck draws each comparison from the period's `record`: a chart over the buckets in history per project, one
line per vendor, and the slide of what changed, drawn whether or not the bucket before has a deck."""

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

import goldens
from fixtures import GEM, GPT, results
from sentlmon import deck, labels, period
from sentlmon import pdf as report_pdf
from sentlmon.check import _figures
from test_deck import DATE, DeckCase
from test_insights_period import CURRENT, OCT, InsightCase, rows

SEPTEMBER_RUN = "2026-09-07T06:00:00Z"
# In September the first assistant names the subject in none of its three answers; in October, in two of three. The
# October period alone holds no count of 0 of 3.
SEPTEMBER = rows(price=(("Un litro costa poco.", 3, []), CURRENT),
                 work=(("Si lavora bene.", 4, []), ("Si lavora bene da Avenello.", 4, [])))
READ = "Acme Chat nomina Avenello in 2 risposte su 3, contro 0 su 3 a settembre."


def entry(start, end, vendors):
    return {"start": start, "end": end, "vendors": vendors}


def point(mean, *models):
    return {"mean": mean, "answers": 6, "models": list(models)}


# Four months: acme answers with chat-large, then nothing in December, then with chat-xl; orbit answers in every month
# with a run, and no run completed in December.
SERIES = [entry("2026-09-01T00:00:00Z", "2026-10-01T00:00:00Z", {"acme": point(3.0, GPT), "orbit": point(4.0, GEM)}),
          entry("2026-10-01T00:00:00Z", "2026-11-01T00:00:00Z", {"acme": point(3.2, GPT), "orbit": point(4.1, GEM)}),
          entry("2026-11-01T00:00:00Z", "2026-12-01T00:00:00Z", {}),
          entry("2026-12-01T00:00:00Z", "2027-01-01T00:00:00Z", {"acme": point(4.6, goldens.GPT_NEXT),
                                                                 "orbit": point(3.9, GEM)})]
COMPARED = {"bucket": {"size": "month", "start": "2026-12-01T00:00:00Z", "end": "2027-01-01T00:00:00Z"},
            "before": {"size": "month", "start": "2026-11-01T00:00:00Z", "end": "2026-12-01T00:00:00Z"}}
NAMES = {GPT: "Acme Chat", GEM: "Orbit Reason", goldens.GPT_NEXT: "Acme Chat XL"}


def lines(chart):
    """{vendor: the path's d} of each line the chart draws."""
    return dict(re.findall(r'<path class="trend-line" data-vendor="([\w-]+)"[^>]* d="([^"]+)"', chart))


class ChartTest(unittest.TestCase):

    def chart(self, series=SERIES):
        return deck._trend({**COMPARED, "series": series}, NAMES, deck.DECK["en"], "en")

    def test_one_line_per_vendor(self):
        self.assertEqual(sorted(lines(self.chart())), ["acme", "orbit"])

    def test_a_bucket_with_no_completed_run_is_a_gap_in_every_line(self):
        for vendor, d in lines(self.chart()).items():
            with self.subTest(vendor):
                self.assertEqual(d.count("M"), 2, d)

    def test_a_new_model_of_a_vendor_is_marked_where_it_first_answers(self):
        chart = self.chart()
        marks = re.findall(r'<g class="trend-change"[^>]*>.*?</g>', chart, re.S)
        self.assertEqual(len(marks), 1)
        self.assertIn("Acme Chat XL", marks[0])

    def test_the_two_buckets_compared_are_shaded(self):
        self.assertEqual(self.chart().count('class="trend-band"'), 1)

    def test_the_line_carries_no_label_of_change(self):
        chart = self.chart()
        for word in ("rose", "fell", "changed", "+", "−"):
            self.assertNotIn(word, re.sub(r"<[^>]+>", " ", chart))

    def test_the_series_of_the_golden_model_replaced_marks_the_new_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            december = goldens.build("model-replaced", tmp)[goldens.DATES[1]]
        series = december["record"]["brand"]["series"]
        self.assertEqual([e["start"][:7] for e in series], ["2026-10", "2026-11", "2026-12"])
        self.assertEqual([e["vendors"]["acme"]["models"] for e in series], [[GPT], [GPT], [goldens.GPT_NEXT]])
        self.assertEqual({tuple(e["vendors"]) for e in series}, {("acme", "orbit")})
        rec = december["record"]["brand"]
        chart = deck._trend(rec, december["names"], deck.DECK["en"], "en")
        self.assertEqual(len(re.findall(r'<g class="trend-change"', chart)), 1)
        self.assertNotIn(goldens.GPT_NEXT, chart)


class NoEarlierDeckCase(DeckCase):
    """A first report of October whose September is rebuilt from the project's runs: September has no deck."""

    def setUp(self):
        InsightCase.setUp(self)
        patcher = mock.patch.object(deck, "MIN_ANSWERS", 1)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.ingest_market(9100, SEPTEMBER_RUN, SEPTEMBER)
        self.ingest_market(9101, OCT[0], rows())
        self.build(DATE)
        self.made = self.cli("deck", "--study", self.study, "--date", DATE, check=0)
        self.path = self.study / "reports" / f"{DATE}.deck.json"

    def model(self, doc=None, drop_record=False):
        folder, study, period, _ = self.model_args(doc or {})
        if drop_record:
            period = {k: v for k, v in period.items() if k != "record"}
        return deck.build_model(folder, study, period, doc or {}), period

    def complete(self, read=READ):
        doc = self.filled()
        doc["changed"] = {"market": {"title": "Avenello è nominato più spesso che a settembre", "read": read}}
        return doc


class NoEarlierDeckTest(NoEarlierDeckCase, unittest.TestCase):

    def test_the_slide_of_what_changed_is_drawn_with_its_chart(self):
        self.save_doc(self.complete())
        page = deck.page_of(self.study, DATE)[0]
        kinds = re.findall(r'<section class="slide (\w+)', page)
        self.assertEqual(kinds[:4], ["cover", "opening", "found", "changed"])
        slide = re.search(r'<section class="slide changed.*?</section>', page, re.S).group(0)
        self.assertIn("<svg", slide)
        self.assertIn("settembre 2026", slide)
        self.assertIn("ottobre 2026", slide)

    def test_the_text_to_fill_asks_for_the_slide_of_what_changed(self):
        written = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(written["changed"], {"market": {"title": deck.TODO, "observed": deck.TODO, "trend": deck.TODO,
                                                         "explanation": ""}})
        self.assertNotIn("earlier", written)

    def test_a_complete_deck_passes_check(self):
        self.assertEqual(self.problems(self.complete()), "")

    def test_the_slide_needs_its_texts(self):
        doc = self.complete()
        del doc["changed"]
        self.assertIn("changed market", self.problems(doc))


class EarlierCountTest(NoEarlierDeckCase, unittest.TestCase):
    """M44 tasks 2 and 4: one assistant's count in each bucket, when the record holds both."""

    def test_an_assistant_s_count_in_the_bucket_before_is_accepted_when_the_record_holds_it(self):
        m, period = self.model()
        self.assertEqual(_figures(READ, "it", deck._allowed_figures(m, period)), [])

    def test_a_count_the_record_does_not_hold_is_refused(self):
        m, period = self.model()
        found = _figures("Acme Chat: 2 su 3, contro 3 su 5 a settembre.", "it", deck._allowed_figures(m, period))
        self.assertEqual(len(found), 1)
        self.assertIn("3 su 5", found[0])

    def test_a_count_of_the_bucket_before_is_refused_without_the_record(self):
        m, period = self.model(drop_record=True)
        found = _figures(READ, "it", deck._allowed_figures(m, period))
        self.assertTrue(any("0 su 3" in f for f in found), found)

    def test_check_accepts_it_in_the_slide_of_what_changed(self):
        self.assertNotIn("su 3", self.problems(self.complete()))


class ObservedTest(InsightCase, unittest.TestCase):
    """The method slide says what the bucket's runs answered with: the version's plan here asks both assistants once,
    and the run was answered by one assistant, three rounds."""

    def setUp(self):
        super().setUp()
        data = results(9101, OCT[0], [r for r in rows() if r[1] == GPT])
        responses = data["run"]["responses"]
        data["run"]["responses"] = [{**r, "id": r["id"] * 10 + n, "round": n} for n in (1, 2, 3) for r in responses]
        self.cli("ingest", "--study", self.study, "--project", "market",
                 "--results", self.save("m-9101.json", data), check=0)
        self.build(DATE)

    def model(self):
        folder, _, study, period, _ = deck.load(self.study, DATE)
        return deck.build_model(folder, study, period, {})

    def test_the_assistants_are_those_that_answered(self):
        self.assertEqual(self.model()["method"][0]["assistants"], ["Acme Chat"])

    def test_the_rounds_are_those_the_runs_answered_with(self):
        m = self.model()
        self.assertEqual(m["method"][0]["rounds"], [3, 3])
        self.assertIn("3 rounds each", deck._method({}, m, deck.DECK["en"], "en"))

    def test_runs_of_different_rounds_give_the_range(self):
        m = self.model()
        m["method"][0]["rounds"] = [1, 3]
        self.assertIn("1 to 3 rounds each", deck._method({}, m, deck.DECK["en"], "en"))


class BasisTest(unittest.TestCase):
    """The sentence under the table counts the assistants and questions it compares."""

    def slide(self, lang, models, questions, bucket=None):
        c = {**COMPARED, "key": "market", "name": "Mercato", "none": None, "models": models, "questions": questions,
             "figures": {}, "series": SERIES}
        c.update(bucket or {})
        m = {"names": NAMES, "subject": "Avenello", "fidelity": False, "changed": [c]}
        return deck._changed_slide({}, c, m, deck.DECK[lang], lang)

    def test_the_sentence_in_italian(self):
        self.assertIn("La tabella confronta solo le risposte poste e valutate allo stesso modo nei due mesi: 3 domande su 3, "
                      "da 2 assistenti su 2. Ogni domanda e ogni assistente pesano uguale.", self.slide("it", (2, 2), (3, 3)))

    def test_the_sentence_in_english(self):
        self.assertIn("The table compares only the answers asked and judged the same way in both months: 3 of 3 questions, "
                      "from 2 of 2 assistants. Each question and each assistant weighs the same.",
                      self.slide("en", (2, 2), (3, 3)))

    def test_a_count_of_one_takes_the_singular(self):
        self.assertIn(": 1 domanda su 3, da 1 assistente su 2.", self.slide("it", (1, 2), (1, 3)))
        self.assertIn(": 1 of 3 questions, from 1 of 2 assistants.", self.slide("en", (1, 2), (1, 3)))
        self.assertIn(": 1 of 1 question, from 1 of 1 assistant.", self.slide("en", (1, 1), (1, 1)))

    def test_the_period_word_is_the_one_of_the_bucket(self):
        weeks = {"bucket": {**COMPARED["bucket"], "size": "week"}}
        self.assertIn("nelle due settimane:", self.slide("it", (1, 1), (1, 1), weeks))
        self.assertIn("in both weeks:", self.slide("en", (1, 1), (1, 1), weeks))
        quarters = {"bucket": {**COMPARED["bucket"], "size": "quarter"}}
        self.assertIn("nei due trimestri:", self.slide("it", (1, 1), (1, 1), quarters))
        self.assertIn("in both quarters:", self.slide("en", (1, 1), (1, 1), quarters))


def headline(label, provisional=False):
    return {"before": 0.5, "now": 0.9, "effect": 0.4, "low": None if provisional else 0.35, "high": None if provisional else 0.45,
            "label": None if provisional else label, "provisional": provisional, "q": None if provisional else 0.01}


FIGURES = {"mean": {"before": 3.0, "now": 3.4}, "presence": {"before": 0.5, "now": 0.5},
           "favourable": {"before": 0.4, "now": 0.5}}


class LabelColumnTest(unittest.TestCase):
    """M49: each row of the slide of what changed carries its label, or says it is provisional."""

    def table(self, lang, headlines):
        c = {**COMPARED, "figures": FIGURES, "headlines": headlines}
        return deck._trend_table(c, {"subject": "Avenello", "fidelity": False}, deck.DECK[lang], lang)

    def labels(self, lang, headlines):
        """The last cell of each row of the table."""
        return [re.findall(r"<td[^>]*>(.*?)</td>", r)[-1] for r in re.findall(r"<tr>(.*?)</tr>", self.table(lang, headlines))[1:]]

    def test_each_row_ends_with_its_label(self):
        found = self.labels("en", {"mean": headline("changed"), "presence": headline("stable"),
                                   "favourable": headline("cannot tell")})
        self.assertEqual(found, ["changed", "stable", "cannot tell"])
        self.assertIn("<th>Change</th>", self.table("en", {}))

    def test_the_labels_in_italian(self):
        found = self.labels("it", {"mean": headline("changed"), "presence": headline("stable"),
                                   "favourable": headline("cannot tell")})
        self.assertEqual(found, ["cambiato", "stabile", "non si può dire"])

    def test_a_provisional_row_says_so(self):
        found = self.labels("en", {m: headline(None, provisional=True) for m in FIGURES})
        self.assertEqual(found, ["provisional: 3 runs or fewer"] * 3)
        self.assertIn("provvisorio: 3 run o meno", self.table("it", {"mean": headline(None, provisional=True)}))


def unequal_record():
    """A project's record whose cell, in each bucket, has two runs of unequal answer counts: before, a run of 1 answer
    scoring 5 and a run of 9 answers scoring 1 (pooled 1.4, run values 5 and 1, mean 3.0); now, 4.0 in both runs."""
    def row(run, mean, answers):
        return {"run": run, "answers": answers, "judged": answers, "mean": mean, "present": answers, "favourable": 0}

    def cell(runs):
        return {"model": GPT, "question": "q1", "criteria": "h", "runs": runs}
    asked = [{"key": "d", "questions": [{"key": "q1"}]}]
    rec = period._record(COMPARED["bucket"], COMPARED["before"], [cell([row(11, 4.0, 5), row(12, 4.0, 5)])],
                         [cell([row(1, 5.0, 1), row(2, 1.0, 9)])], asked)
    labels.label_record(rec, asked, labels.MARGINS)
    return rec


class RunValueTableTest(unittest.TestCase):
    """M49: the table shows the figures its labels come from: the headline's before, now and effect."""

    def table(self, lang="en", drop=()):
        rec = unequal_record()
        headlines = {k: v for k, v in rec["headlines"]["project"].items() if k not in drop}
        c = {**COMPARED, "figures": rec["figures"]["project"], "headlines": headlines}
        return deck._trend_table(c, {"subject": "Avenello", "fidelity": False}, deck.DECK[lang], lang), rec

    def rows(self, html):
        return {re.search(r"<td>(.*?)</td>", r).group(1): re.findall(r'<td class="[^"]*">(.*?)</td>', r)
                for r in re.findall(r"<tr>(.*?)</tr>", html)[1:]}

    def test_the_pooled_and_the_run_value_figures_differ_in_the_record(self):
        rec = unequal_record()
        self.assertEqual(rec["figures"]["project"]["mean"]["before"], 1.4)
        self.assertEqual(rec["headlines"]["project"]["mean"]["before"], 3.0)

    def test_a_row_with_a_headline_shows_its_before_now_and_effect(self):
        html, _ = self.table()
        mean = [r for r in self.rows(html).values()][0]
        self.assertEqual(mean[:3], ["3.0", "4.0", "+1.0"])

    def test_the_pooled_figure_is_not_shown(self):
        html, _ = self.table()
        self.assertNotIn(">1.4<", html)
        self.assertNotIn("+2.6", html)

    def test_a_share_row_shows_the_headline_in_points(self):
        html, rec = self.table()
        presence = rec["headlines"]["project"]["presence"]
        self.assertEqual(presence["before"], 1.0)
        self.assertIn("<td class=\"num\">100%</td>", html)

    def test_a_row_with_no_headline_keeps_the_pooled_figures_and_no_label(self):
        html, _ = self.table(drop=("mean",))
        row = html.split("<tr>")[2]
        self.assertIn(">1.4<", row)
        self.assertIn('<td class="label"></td>', row)

    def test_the_difference_is_that_of_the_two_figures_shown(self):
        rec = unequal_record()
        rec["headlines"]["project"]["favourable"] = {**headline("cannot tell"), "before": 0.416, "now": 0.434, "effect": 0.018}
        c = {**COMPARED, "figures": rec["figures"]["project"], "headlines": rec["headlines"]["project"]}
        html = deck._trend_table(c, {"subject": "Avenello", "fidelity": False}, deck.DECK["it"], "it")
        row = [r for r in html.split("<tr>") if "42%" in r][0]
        self.assertIn("43%", row)
        self.assertIn("+1 punto", row)
        self.assertNotIn("+2 punti", row)

    def test_check_accepts_the_figures_the_slide_shows(self):
        rec = unequal_record()
        decimals, percents, pairs = set(), set(), set()
        deck._record_allowed(rec, [], decimals, percents, pairs)
        self.assertTrue({3.0, 4.0, 1.0} <= decimals, decimals)


class TrendWordTest(unittest.TestCase):
    """M49: check refuses a word saying a figure moved on a slide none of whose rows is labelled changed. A slide of the
    shape before M52 (title and read) is read so still; M52 reads the trend the writer copies (test_deck_catalogue)."""

    def problems(self, title, *labelled):
        m = {"changed": [{"key": "market", "name": "Mercato", "headlines": {"mean": headline(labelled[0]) if labelled else
                                                                            headline(None, provisional=True)}}],
             "earlier": None}
        doc = {"changed": {"market": {"title": title, "read": "Una frase."}}}
        return "\n".join(deck._comparison(doc, m) + deck._finding_problems(doc, m))

    def test_a_trend_word_on_a_provisional_slide_is_refused(self):
        self.assertIn("(salita)", self.problems("La presenza di Avenello è salita da settembre"))
        self.assertIn("(fell)", self.problems("Avenello's rating fell since September"))

    def test_a_trend_word_on_a_slide_labelled_stable_or_cannot_tell_is_refused(self):
        self.assertIn("its trend is not changed", self.problems("Il voto è migliorato", "stable"))
        self.assertIn("(peggiorato)", self.problems("Il voto è peggiorato", "cannot tell"))

    def test_a_trend_word_on_a_slide_with_a_changed_row_passes(self):
        self.assertEqual(self.problems("Il voto è migliorato", "changed"), "")

    def test_both_figures_with_no_direction_pass(self):
        self.assertEqual(self.problems("Voto medio 3,0 a settembre e 3,4 a ottobre"), "")

    def test_a_better_option_is_no_trend_word(self):
        self.assertEqual(self.problems("Avenello è la migliore scelta per 2 risposte su 3"), "")


class LabelledFixtureTest(NoEarlierDeckCase, unittest.TestCase):
    """The fixture compares October (one run) with September (one run): provisional."""

    def test_the_figures_file_gives_each_row_its_label(self):
        text = (self.study / "history" / "deck" / f"{DATE}.figures.md").read_text(encoding="utf-8")
        self.assertIn("- mean: ", text)
        self.assertIn("; provisional: 3 runs or fewer", text)
        self.assertIn("passes only with the trend changed", text)

    def test_the_slide_says_the_rows_are_provisional(self):
        self.save_doc(self.complete())
        page = deck.page_of(self.study, DATE)[0]
        slide = re.search(r'<section class="slide changed.*?</section>', page, re.S).group(0)
        self.assertIn("provvisorio: 3 run o meno", slide)

    def test_check_refuses_a_trend_word_there(self):
        doc = self.complete()
        doc["changed"]["market"]["title"] = "Avenello è salito nelle risposte di Acme Chat"
        self.assertIn("changed market title says a figure moved (salito)", self.problems(doc))


class PrintTest(NoEarlierDeckCase, unittest.TestCase):

    def test_the_pdf_holds_the_chart(self):
        browser = report_pdf.sandboxed_browser()
        if not browser or not shutil.which("pdftotext"):
            self.skipTest("no browser prints with its sandbox, or no pdftotext, on this machine")
        self.save_doc(self.complete())
        deck.render(self.study, DATE, skip_check=True,
                    printer=lambda target, pdf, engines: report_pdf.print_pdf(target, pdf, [e for e in engines if e[0] == browser]))
        pdf = self.study / "reports" / f"{DATE}.deck.pdf"
        text = subprocess.run(["pdftotext", "-f", "4", "-l", "4", str(pdf), "-"], capture_output=True, text=True).stdout
        self.assertIn("Acme", text)
        self.assertIn("set 2026", text)


if __name__ == "__main__":
    unittest.main()


class FooterTest(unittest.TestCase):
    """The footer of a deck names its bucket; a period with none keeps the span of its runs."""

    def days(self, lang, bucket, start="2026-10-12T00:00:00Z", end="2026-12-31T00:00:00Z"):
        p = {"from": start, "to": end}
        if bucket:
            p["bucket"] = bucket
        return deck._period_words(p, lang)

    def test_a_month(self):
        bucket = {"size": "month", "start": "2026-12-01T00:00:00Z", "end": "2027-01-01T00:00:00Z"}
        self.assertEqual(self.days("it", bucket), "dicembre 2026")
        self.assertEqual(self.days("en", bucket), "December 2026")

    def test_a_week(self):
        bucket = {"size": "week", "start": "2026-11-30T00:00:00Z", "end": "2026-12-07T00:00:00Z"}
        self.assertEqual(self.days("it", bucket), "settimana 2026-W49")
        self.assertEqual(self.days("en", bucket), "week 2026-W49")

    def test_a_quarter(self):
        bucket = {"size": "quarter", "start": "2026-10-01T00:00:00Z", "end": "2027-01-01T00:00:00Z"}
        self.assertEqual(self.days("it", bucket), "4\u00b0 trimestre 2026")
        self.assertEqual(self.days("en", bucket), "Q4 2026")

    def test_a_period_with_no_bucket_keeps_the_span(self):
        self.assertEqual(self.days("en", None), "12 October – 31 December 2026")


class FooterDeckTest(NoEarlierDeckCase, unittest.TestCase):

    def test_the_footers_and_the_cover_name_the_bucket(self):
        self.save_doc(self.complete())
        page = deck.page_of(self.study, DATE)[0]
        self.assertIn("Avenello · ottobre 2026</span>", page)
        self.assertNotIn("1\u201331 ottobre", page)
