"""Wording in the two report languages: the deck's labels, the sections of a comparison between two snapshots,
and the phrases by which an answer says it found no source."""

import re

SECTIONS = {
    "it": {
        "purpose": "Cosa abbiamo fatto e a che scopo",
        "themes": "Da dove vengono i temi",
        "dimensions": "Le dimensioni e come ci siamo arrivati",
        "questions": "Le domande",
        "scoring": "Come vengono valutate le risposte",
        "findings": "Cosa dicono gli assistenti",
        "changes": "Cosa è cambiato",
        "summary": "In sintesi",
        "limits": "Cosa un singolo run non mostra",
    },
    "en": {
        "purpose": "What we did and to what end",
        "themes": "Where the themes came from",
        "dimensions": "The dimensions and how we reached them",
        "questions": "The questions",
        "scoring": "How the answers are scored",
        "findings": "What the assistants say",
        "changes": "What changed",
        "summary": "In short",
        "limits": "What a single run cannot show",
    },
}

COMPARE_ORDER = ["purpose", "changes", "limits"]

# The report of `compare`, between two snapshots of one subject.
COMPARE = {
    "it": {
        "title": "{subject}: due snapshot a confronto",
        "purpose": "Abbiamo confrontato due snapshot di {subject}, quello del {first} e quello del {second}: {questions} "
                   "domande poste a {models}, con un run per parte.",
        "dimension": "Dimensione", "score": "Punteggio del {date}", "presence": "Presenza del {date}",
        "change": "Cambiamento tra i due snapshot", "no_figure": "nessun dato",
        "score_word": "punteggio", "presence_word": "presenza", "points": ("{n} punto", "{n} punti"),
        "labels": {"changed": "cambiato", "stable": "stabile", "cannot tell": "non si può dire"},
        "provisional": "provvisorio: {runs} run o meno",
        "rule": "La presenza è la quota di risposte che nominano {subject}. Ogni dato è la media dei valori dei run, con lo "
                "stesso peso per ogni domanda e assistente. Una differenza è segnata come cambiata quando il suo intervallo "
                "al 95% supera {score} punti sul punteggio o {presence} punti sulla presenza, stabile quando l'intervallo "
                "resta entro questi margini, e «non si può dire» negli altri casi; con {runs} run o meno per parte la "
                "differenza non ha etichetta.",
        "limits": "Ogni parte è un solo run: una differenza tra due singoli run non è una tendenza.",
        "limits_runs": "Gli snapshot contengono {first} e {second} run: con {runs} run o meno per parte la differenza non "
                       "ha etichetta.",
        "shared": "Sono confrontati solo gli assistenti presenti in entrambi gli snapshot: {models}.",
    },
    "en": {
        "title": "{subject}: two snapshots compared",
        "purpose": "We compared two snapshots of {subject}, of {first} and of {second}: {questions} questions put to "
                   "{models}, with one run on each side.",
        "dimension": "Dimension", "score": "Score on {date}", "presence": "Presence on {date}",
        "change": "Change between the snapshots", "no_figure": "no figure",
        "score_word": "score", "presence_word": "presence", "points": ("{n} point", "{n} points"),
        "labels": {"changed": "changed", "stable": "stable", "cannot tell": "cannot tell"},
        "provisional": "provisional: {runs} runs or fewer",
        "rule": "Presence is the share of answers that name {subject}. Each figure is the mean of the runs' values, each "
                "question and assistant weighing the same. A difference is labelled changed when its 95% interval lies "
                "beyond {score} points on the score or {presence} points on presence, stable when the interval lies within "
                "those margins, and cannot tell otherwise; a side of {runs} runs or fewer gives the difference with no "
                "label.",
        "limits": "Each side is one run: a difference between two single runs is not a trend.",
        "limits_runs": "The snapshots hold {first} and {second} runs: a side of {runs} runs or fewer gives a difference "
                       "with no label.",
        "shared": "Compared here are only the assistants of both snapshots: {models}.",
    },
}

# The labels of the deck. A label states what its value asserts, in the words of the language.
DECK = {
    "it": {
        "of": "su",
        "cover_title": "Cosa rispondono gli assistenti AI su {subject}",
        "cover_what": "Abbiamo fatto {questions} domande {assistants}, come le farebbero {who}, "
                      "e abbiamo raccolto e valutato le {answers} risposte{parts}.",
        "cover_what_repeated": "Abbiamo fatto {questions} domande {assistants}, più volte, come le farebbero {who}, "
                               "e abbiamo raccolto e valutato le {answers} risposte{parts}.",
        "cover_parts": ": {reach} alle domande senza il nome di {subject} e {description} a quelle su {subject}",
        "assistant_one": "a un assistente AI",
        "assistant_many": "agli assistenti AI",
        "cover_first": "Primo report",
        "cover_next": "Aggiornamento",
        "cover_once": "Rilevazione singola",
        "cover_by": "A cura di {by}, con i dati di Sentl",
        "opening_title": "Cosa mostra questo report",
        "purpose": "Obiettivo",
        "question_one": "domanda",
        "question_many": "domande",
        "answer_many": "risposte",
        "overlap": "{count}, contate anche nelle altre colonne",
        "or": "o",
        "reading_title": "Come è fatta la rilevazione",
        "reading_answers": "I numeri contano risposte, non domande: ogni domanda va a {few} di questi assistenti, anche più "
                           "volte: {assistants}.",
        "reading_answers_always": "I numeri contano risposte, non domande: ogni domanda va più volte a {few} di questi "
                                  "assistenti: {assistants}.",
        "reading_answers_one": "I numeri contano risposte, non domande: ogni domanda è ripetuta, sempre a {assistants}.",
        "reading_projects": "I numeri contano risposte, non domande: ogni progetto pone le sue domande ai propri assistenti, "
                            "anche più volte, e la tabella in appendice dice quali: {assistants}.",
        "reading_projects_once": "I numeri contano risposte, non domande: ogni progetto ha posto ogni sua domanda una volta ai "
                                 "propri assistenti, e la tabella in appendice dice quali: {assistants}.",
        "reading_answers_once": "I numeri contano risposte, non domande: ogni domanda è stata posta una volta, a {few} di "
                                "questi assistenti: {assistants}.",
        "reading_scores": "Ogni risposta è valutata con un criterio scritto per la sua domanda prima di leggere le risposte: "
                          "{bands}.",
        "reading_few": "Ogni domanda ha al massimo {n} risposte: dicono quali assistenti nominano {subject}, non quanto spesso.",
        "reading_list": "Tutte le domande sono alla slide {n}.",
        "reading_list_many": "Tutte le domande sono alle slide {n}-{last}.",
        "origins_line": "Le domande vengono {origins}.",
        "origins": {"client_material": "dai materiali dell'azienda", "client_issue": "dalle richieste dell'azienda",
                    "client_analysis": "dalle analisi su {subject}", "search": "dalle ricerche su Google",
                    "probe": "da una prima prova con gli assistenti"},
        "found_kicker": "In sintesi",
        "actions_kicker": "Azioni suggerite",
        "appendix": "Appendice",
        "sources_kicker": "Quante risposte citano ogni fonte",
        "summary_caption": {"reach": "risposte che nominano {subject}", "description": "risposte favorevoli a {subject}",
                            "description_fidelity": "risposte fedeli ai fatti", "facts": "risposte che riportano il dato di oggi",
                            "facts_plain": "risposte che riportano il dato"},
        "summary_caption_several": {"reach": "risposte che nominano {subject}", "description": "risposte favorevoli",
                                    "description_fidelity": "risposte fedeli ai fatti",
                                    "facts": "risposte che riportano il dato di oggi",
                                    "facts_plain": "risposte che riportano il dato"},
        "first_action": "Prima azione suggerita",
        "all_actions": "Tutte le azioni: slide {n}",
        "versus": "Risposte su {b} che nominano ciascun nome:",
        "and": "e",
        "close": "Con {names} l'ordine può invertirsi.",
        "close_gap": {"more": "{name} ({n} in più)", "fewer": "{name} ({n} in meno)", "same": "{name} (stesso numero)"},
        "rank": "{subject}: posizione {rank} su {field} nomi monitorati.",
        "left_out": "Non si contano le risposte a domande che nominano già quel concorrente.",
        "one_assistant": "A queste domande risponde solo {assistant}.",
        "markets_rank": "Posizione di {subject} tra i {field} nomi monitorati, per mercato:",
        "named_by": "Assistenti che nominano {subject} in almeno una risposta:",
        "named_by_none": "in nessuna:",
        "groups": {"reach": "Domande senza il nome di {subject}", "description": "Domande su {subject}",
                   "facts": "Domande sui dati di {subject}"},
        "action": "Azione {n}",
        "action_site": "{site}: citato da {n} delle {y} risposte {where}.",
        "action_site_row": "{site}: citato da {n} delle {y} risposte su «{label}».",
        "action_here": "alle domande di questa slide",
        "action_there": "alle domande della slide {slide}",
        "action_lists": "{url} elenca {names}, non {subject}.",
        "action_lists_with": "{url} elenca {names}.",
        "share_kind": "deck di monitoraggio",
        "share_span": "dal {start} al {end}",
        "action_shows": "{url} riporta «{term}».",
        "action_page": "Pagina più citata: {page} ({n}).",
        "actions_head": ("N.", "Cosa fare", "Perché", "Slide"),
        "action_who": {"owned": "Sulle pagine di {subject}", "third": "Richiesta a un sito di terzi"},
        "actions_note": "Il prossimo report rimisura gli stessi numeri e li mette accanto a questi.",
        "actions_note_once": "Le stesse domande, rifatte più avanti, mostrano se questi numeri cambiano.",
        "trend_kicker": "{now} a confronto con {then}",
        "trend_caption": "Voto medio delle risposte di ogni produttore, da 1 a 5, {by}; la fascia evidenziata copre i due periodi confrontati.",
        "trend_new": "Un cerchio segna il primo periodo di un modello nuovo.",
        "trend_gap": "Una linea interrotta segna un periodo senza risposte.",
        "by_bucket": {"week": "settimana per settimana", "month": "mese per mese", "quarter": "trimestre per trimestre"},
        "trend_rows": {"mean": "Voto medio delle risposte, da 1 a 5", "presence": "Risposte che nominano {subject}",
                       "favourable": "Risposte favorevoli", "favourable_fidelity": "Risposte fedeli ai fatti",
                       "current": "Risposte col dato di oggi, tra quelle che riportano un dato"},
        "trend_difference": "Differenza",
        "trend_label": "Cambiamento",
        "labels": {"changed": "cambiato", "stable": "stabile", "cannot tell": "non si può dire"},
        "provisional": "provvisorio: {runs} run o meno",
        "points": ("{n} punto", "{n} punti"),
        "trend_basis": "La tabella confronta solo le risposte poste e valutate allo stesso modo {both}: {questions} "
                       "{asked} su {all_questions}, da {models} {assistants} su {all_models}. Ogni domanda e ogni "
                       "assistente pesano uguale.",
        "trend_assistants": ("assistente", "assistenti"),
        "trend_questions": ("domanda", "domande"),
        "in_both": {"week": "nelle due settimane", "month": "nei due mesi", "quarter": "nei due trimestri"},
        "trend_none": {"models": "Gli assistenti che hanno risposto nei due periodi ({then}, {now}) sono modelli diversi: "
                                 "i due periodi non sono confrontati.",
                       "criteria": "Nessuna domanda è stata posta allo stesso assistente e valutata allo stesso modo nei "
                                   "due periodi ({then}, {now}): i due periodi non sono confrontati."},
        "week_of": "settimana del {date}",
        "week_named": "settimana {week}",
        "quarter": "{n}° trimestre {year}",
        "quarter_short": "{n}° trim. {year}",
        "times_asked": {"one": "1 volta a ogni assistente", "many": "{n} volte a ogni assistente"},
        "readings": {"one": "in 1 rilevazione", "many": "in {n} rilevazioni"},
        "earlier_kicker": "Le azioni proposte il {then}",
        "earlier_head": ("Azione proposta", "Il dato del {then}", "Lo stesso dato del {now}"),
        "earlier_note": "I dati non dicono se un'azione è stata fatta né se ha spostato le risposte.",
        "reach_head": ("Tema", "Risposte che nominano {subject}", "", "Concorrenti più nominati (risposte)"),
        "former_head": "Solo col nome di prima (risposte)",
        "description_head": ("Tema", "Risposte"),
        "description_head_fidelity": ("Tema", "Risposte"),
        "facts_head": ("Dato di oggi", "Cosa riportano le risposte"),
        "facts_head_plain": ("Dato", "Cosa riportano le risposte"),
        "facts_heads": {"current": "Lo riportano", "outdated": "Solo un dato vecchio", "silent": "Non lo dicono"},
        "rated": {"4-5": "Risposta favorevole", "3": "Risposta neutra", "1-2": "Risposta sfavorevole",
                  "namesake": "Risposta su un omonimo"},
        "namesake_part": "Su un omonimo",
        "namesake_note": "Su un omonimo: risposte che descrivono {labels} invece di {subject}.",
        "stated": {"current": "Riporta il dato di oggi", "both": "Riporta il dato di oggi e uno vecchio",
                   "outdated": "Riporta solo un dato vecchio", "silent": "Non riporta il dato"},
        "stated_plain": {"current": "Riporta il dato"},
        "question_head": "Domanda",
        "bands": {"4-5": "Favorevoli", "3": "Neutre", "1-2": "Sfavorevoli"},
        "bands_fidelity": {"4-5": "Fedeli", "3": "Parziali", "1-2": "Lontane"},
        "bands_line": "favorevole se positiva per {subject}, sfavorevole se negativa o se manca quello che il criterio chiede, neutra altrimenti",
        "bands_line_fidelity": "fedele ai fatti, parziale o lontana",
        "fact_parts": {"current": "Riportano il dato di oggi", "outdated": "Riportano solo un dato vecchio",
                       "silent": "Non riportano il dato"},
        "fact_parts_plain": {"current": "Riportano il dato", "silent": "Non riportano il dato"},
        "fact_source": "Fonte: {source}, {date}",
        "fact_from": "Da {n} domande",
        "fact_sites": "Pagine che le {n} risposte col solo dato vecchio citano e quelle col dato di oggi quasi mai (tra parentesi, quante risposte).",
        "fact_authors": {"owned": "Di {subject}", "third": "Di terzi", "foil": "Dei concorrenti"},
        "question": "Domanda",
        "assistant": "Assistente",
        "sources_head": ("Gruppo di domande", "Citano pagine di {subject}", "Citano pagine dei concorrenti",
                         "Citano solo altri siti: stampa, comparatori, recensioni", "Altri siti più citati (risposte)"),
        "method_title": "Come è stata fatta la rilevazione",
        "method_head": ("Progetto su Sentl", "Domande", "Assistenti", "Risposte", "Quante volte sono state poste"),
        "frequency": {"daily": "in programma ogni giorno", "weekly": "in programma ogni settimana",
                      "monthly": "in programma ogni mese"},
        "no_foils": "nessun concorrente nominato",
        "no_sites": "nessun altro sito citato",
        "scope_note": "Non tutti gli assistenti ricevono tutte le domande: la tabella dice quali.",
        "assistants_changed": "Dal {date} le domande sono poste a {after}; prima erano poste a {before}. Le risposte di "
                              "prima e di dopo sono contate insieme.",
        "assistants_changed_then": "Dal {date} le domande sono poste a {after}; prima erano poste a {before}. I dati "
                                   "precedenti con cui questo report è confrontato vengono dalle risposte di prima.",
        "monitored_title": "Concorrenti monitorati",
        "owned_pages": "Pagine di {subject} più citate (risposte): {pages}.",
        "reviews": "siti di recensioni: {sites}",
        "sources_actions": "Le azioni riguardano {sites}.",
        "action_ref": "{site} (azione {n})",
        "action_refs": "{site} (azioni {n})",
        "site_naming": "{domain} ({n} risposte, {k} con {subject})",
        "namesake": "un'altra organizzazione di nome {name}",
        "limits_title": "Cosa queste risposte non dicono",
        "limit_unasked": "Le domande su {subject} non sono state fatte sui concorrenti.",
        "limit_versions": "Gli assistenti sono interrogati nelle versioni indicate, senza account né cronologia: l'app usata da "
                          "una persona può rispondere in modo diverso.",
        "where_title": "Dove leggere ogni risposta",
        "where": "Tutte le risposte, con le fonti citate, sono nell'app di Sentl.",
        "ask_title": "Per approfondire: da chiedere a Claude o ChatGPT collegati a Sentl",
        "questions_title": "Le {n} domande",
        "questions_more": "Le {n} domande ({page} di {pages})",
    },
    "en": {
        "of": "of",
        "cover_title": "What AI assistants answer about {subject}",
        "cover_what": "We put {questions} questions to {assistants}, as {who} would ask them, and collected and rated the "
                      "{answers} answers{parts}.",
        "cover_what_repeated": "We put {questions} questions to {assistants}, several times over, as {who} would ask them, and "
                               "collected and rated the {answers} answers{parts}.",
        "cover_parts": ": {reach} to the questions without {subject}'s name and {description} to those about {subject}",
        "assistant_one": "an AI assistant",
        "assistant_many": "AI assistants",
        "cover_first": "First report",
        "cover_next": "Update",
        "cover_once": "Single reading",
        "cover_by": "Prepared by {by}, with data from Sentl",
        "opening_title": "What this report shows",
        "purpose": "Purpose",
        "question_one": "question",
        "question_many": "questions",
        "answer_many": "answers",
        "overlap": "{count}, also counted in the other columns",
        "or": "or",
        "reading_title": "How the reading was made",
        "reading_answers": "Figures count answers, not questions: each question goes to {few} of these assistants, some "
                           "several times: {assistants}.",
        "reading_answers_always": "Figures count answers, not questions: each question goes several times to {few} of these "
                                  "assistants: {assistants}.",
        "reading_answers_one": "Figures count answers, not questions: each question is repeated, always to {assistants}.",
        "reading_projects": "Figures count answers, not questions: each project puts its questions to its own assistants, "
                            "some several times, and the table in the appendix says which: {assistants}.",
        "reading_projects_once": "Figures count answers, not questions: each project asked each of its questions once to its "
                                 "own assistants, and the table in the appendix says which: {assistants}.",
        "reading_answers_once": "Figures count answers, not questions: each question was asked once, to {few} of these "
                                "assistants: {assistants}.",
        "reading_scores": "Each answer is rated against criteria written for its question before the answers were read: "
                          "{bands}.",
        "reading_few": "Each question has at most {n} answers: they show which assistants name {subject}, not how often.",
        "reading_list": "Every question is listed on slide {n}.",
        "reading_list_many": "Every question is listed on slides {n}-{last}.",
        "origins_line": "The questions come from {origins}.",
        "origins": {"client_material": "the company's material", "client_issue": "the company's own requests",
                    "client_analysis": "analyses of {subject}", "search": "Google searches",
                    "probe": "a first trial with the assistants"},
        "found_kicker": "In short",
        "actions_kicker": "Suggested actions",
        "appendix": "Appendix",
        "sources_kicker": "How many answers cite each source",
        "summary_caption": {"reach": "answers naming {subject}", "description": "answers favourable to {subject}",
                            "description_fidelity": "answers faithful to the facts", "facts": "answers stating today's figure",
                            "facts_plain": "answers stating the figure"},
        "summary_caption_several": {"reach": "answers naming {subject}", "description": "favourable answers",
                                    "description_fidelity": "answers faithful to the facts", "facts": "answers stating today's figure",
                                    "facts_plain": "answers stating the figure"},
        "first_action": "First suggested action",
        "all_actions": "All the actions: slide {n}",
        "versus": "Answers out of {b} naming each name:",
        "and": "and",
        "close": "With {names} the order can reverse.",
        "close_gap": {"more": "{name} ({n} more)", "fewer": "{name} ({n} fewer)", "same": "{name} (same number)"},
        "rank": "{subject}: position {rank} of {field} names monitored.",
        "left_out": "Answers to a question that already names a competitor do not count for it.",
        "one_assistant": "Only {assistant} was asked these questions.",
        "markets_rank": "{subject}'s position among the {field} names monitored, by market:",
        "named_by": "Assistants naming {subject} in at least one answer:",
        "named_by_none": "in none:",
        "groups": {"reach": "Questions without {subject}'s name", "description": "Questions about {subject}",
                   "facts": "Questions on {subject}'s facts"},
        "action": "Action {n}",
        "action_site": "{site}: cited by {n} of the {y} answers {where}.",
        "action_site_row": "{site}: cited by {n} of the {y} answers on «{label}».",
        "action_here": "to the questions on this slide",
        "action_there": "to the questions on slide {slide}",
        "action_lists": "{url} lists {names}, not {subject}.",
        "action_lists_with": "{url} lists {names}.",
        "share_kind": "monitoring deck",
        "share_span": "{start} to {end}",
        "action_shows": "{url} shows «{term}».",
        "action_page": "Page cited most: {page} ({n}).",
        "actions_head": ("No.", "What to do", "Why", "Slide"),
        "action_who": {"owned": "On {subject}'s own pages", "third": "A request to a third-party site"},
        "actions_note": "The next report measures the same figures again and sets them beside these.",
        "actions_note_once": "Asking the same questions again later shows whether these figures change.",
        "trend_kicker": "{now} compared with {then}",
        "trend_caption": "Mean rating of each maker's answers, 1 to 5, {by}; shaded, the two periods compared.",
        "trend_new": "A ring marks the first period of a new model.",
        "trend_gap": "A break in a line marks a period with no answer.",
        "by_bucket": {"week": "week by week", "month": "month by month", "quarter": "quarter by quarter"},
        "trend_rows": {"mean": "Mean rating of the answers, 1 to 5", "presence": "Answers naming {subject}",
                       "favourable": "Favourable answers", "favourable_fidelity": "Answers faithful to the facts",
                       "current": "Answers stating today's figure, of those stating one"},
        "trend_difference": "Difference",
        "trend_label": "Change",
        "labels": {"changed": "changed", "stable": "stable", "cannot tell": "cannot tell"},
        "provisional": "provisional: {runs} runs or fewer",
        "points": ("{n} point", "{n} points"),
        "trend_basis": "The table compares only the answers asked and judged the same way {both}: {questions} of "
                       "{all_questions} {asked}, from {models} of {all_models} {assistants}. Each question and each "
                       "assistant weighs the same.",
        "trend_assistants": ("assistant", "assistants"),
        "trend_questions": ("question", "questions"),
        "in_both": {"week": "in both weeks", "month": "in both months", "quarter": "in both quarters"},
        "trend_none": {"models": "The assistants that answered in the two periods ({then}, {now}) are different models: the "
                                 "two are not compared.",
                       "criteria": "No question was asked of the same assistant and rated the same way in the two periods "
                                   "({then}, {now}): the two are not compared."},
        "week_of": "week of {date}",
        "week_named": "week {week}",
        "quarter": "Q{n} {year}",
        "quarter_short": "Q{n} {year}",
        "times_asked": {"one": "once to each assistant", "many": "{n} times to each assistant"},
        "readings": {"one": "in 1 reading", "many": "in {n} readings"},
        "earlier_kicker": "The actions proposed on {then}",
        "earlier_head": ("Action proposed", "The figure of {then}", "The same figure of {now}"),
        "earlier_note": "The figures do not say whether an action was taken or whether it moved the answers.",
        "reach_head": ("Topic", "Answers naming {subject}", "", "Competitors named most (answers)"),
        "former_head": "By the former name only (answers)",
        "description_head": ("Topic", "Answers"),
        "description_head_fidelity": ("Topic", "Answers"),
        "facts_head": ("Today's figure", "What the answers state"),
        "facts_head_plain": ("Figure", "What the answers state"),
        "facts_heads": {"current": "State it", "outdated": "Only an old figure", "silent": "Do not state it"},
        "rated": {"4-5": "Favourable answer", "3": "Neutral answer", "1-2": "Unfavourable answer",
                  "namesake": "Answer about a namesake"},
        "namesake_part": "About a namesake",
        "namesake_note": "About a namesake: answers describing {labels} instead of {subject}.",
        "stated": {"current": "States today's figure", "both": "States today's figure and an old one",
                   "outdated": "States only an old figure", "silent": "Does not state the figure"},
        "stated_plain": {"current": "States the figure"},
        "question_head": "Question",
        "bands": {"4-5": "Favourable", "3": "Neutral", "1-2": "Unfavourable"},
        "bands_fidelity": {"4-5": "Faithful", "3": "Partial", "1-2": "Far off"},
        "bands_line": "favourable if positive for {subject}, unfavourable if negative or missing what the criterion asks, neutral otherwise",
        "bands_line_fidelity": "faithful to the facts, partial or far off",
        "fact_parts": {"current": "State today's figure", "outdated": "State only an old figure", "silent": "Do not state it"},
        "fact_parts_plain": {"current": "State the figure", "silent": "Do not state it"},
        "fact_source": "Source: {source}, {date}",
        "fact_from": "From {n} questions",
        "fact_sites": "Pages the {n} answers with only the old figure cite and those with today's hardly ever do (answers in brackets).",
        "fact_authors": {"owned": "{subject}'s", "third": "Third parties", "foil": "Competitors"},
        "question": "Question",
        "assistant": "Assistant",
        "sources_head": ("Group of questions", "Cite {subject}'s pages", "Cite competitors' pages",
                         "Cite only other sites: press, comparison sites, reviews", "Other sites cited most (answers)"),
        "method_title": "How the reading was made",
        "method_head": ("Project in Sentl", "Questions", "Assistants", "Answers", "Times asked in the period"),
        "frequency": {"daily": "scheduled every day", "weekly": "scheduled every week", "monthly": "scheduled every month"},
        "no_foils": "no competitor named",
        "no_sites": "no other site cited",
        "scope_note": "Not every assistant gets every question: the table says which.",
        "assistants_changed": "From {date} the questions are put to {after}; before, they were put to {before}. The "
                              "answers from before and after are counted together.",
        "assistants_changed_then": "From {date} the questions are put to {after}; before, they were put to {before}. The "
                                   "earlier figures this report is compared with come from the answers before.",
        "monitored_title": "Competitors monitored",
        "owned_pages": "{subject}'s pages cited most (answers): {pages}.",
        "reviews": "review sites: {sites}",
        "sources_actions": "The actions are about {sites}.",
        "action_ref": "{site} (action {n})",
        "action_refs": "{site} (actions {n})",
        "site_naming": "{domain} ({n} answers, {k} with {subject})",
        "namesake": "another organisation named {name}",
        "limits_title": "What these answers do not say",
        "limit_unasked": "The questions about {subject} were not asked about competitors.",
        "limit_versions": "The assistants are asked in the versions listed, with no account or history: the app a person uses "
                          "may answer differently.",
        "where_title": "Where to read every answer",
        "where": "Every answer, with the sources it cites, is in the Sentl app.",
        "ask_title": "To go further: ask Claude or ChatGPT connected to Sentl",
        "questions_title": "The {n} questions",
        "questions_more": "The {n} questions ({page} of {pages})",
    },
}


# The quick deck (DEVPLAN M33): what its slides print beside the writer's texts. Its other words are the deck's (DECK).
QUICK = {
    "it": {
        "kind": "Sintesi",
        "share_kind": "sintesi",
        "cover_what": "Abbiamo fatto {questions} domande {assistants} e raccolto {answers} risposte{parts}.",
        "cover_what_repeated": "Abbiamo fatto {questions} domande {assistants}, più volte, e raccolto {answers} "
                               "risposte{parts}.",
        "naming": "risposte che nominano {subject}",
        "rival_one": "concorrente più nominato: {names}",
        "rival_many": "concorrenti più nominati: {names}",
        "rivals_named": "concorrenti nominati: {names}",
        "no_rival": "nessun concorrente nominato",
        "bands": "favorevoli · neutre {mid} · sfavorevoli {bad}",
        "bands_namesake": "su un omonimo {n}",
        "bands_fidelity": "fedeli · parziali {mid} · lontane {bad}",
        "quote_who": "{assistant}, alla domanda «{question}»",
        "sources_kicker": "Da dove leggono le risposte e come sono contate",
        "sources_title": "I siti più citati e come abbiamo contato",
        "reach_col": "Nelle {n} risposte alle domande senza il nome di {subject}",
        "description_col": "Nelle {n} risposte alle domande su {subject}",
        "own_site": "sito di {subject}",
        "no_sites": "Nessun sito citato",
        "count_note": "Il numero accanto a ogni sito conta le risposte che lo citano.",
        "assistants": "Assistenti interrogati: {makers}.",
        "asked_always": "Ogni domanda è stata posta più volte nel periodo.",
        "asked_some": "Alcune domande sono state poste più volte nel periodo.",
        "rating": "Le risposte alle domande su {subject} sono valutate da 1 a 5, con un criterio scritto per ogni "
                  "domanda: {bands}.",
        "rating_bands": "favorevole 4 o 5, neutra 3, sfavorevole 1 o 2",
        "rating_bands_fidelity": "fedele ai fatti 4 o 5, parziale 3, lontana 1 o 2",
        "presence": "Per le domande senza il nome di {subject} si conta in quante risposte compare {names}.",
        "action_check": "Da verificare",
    },
    "en": {
        "kind": "Summary",
        "share_kind": "summary",
        "cover_what": "We put {questions} questions to {assistants} and collected {answers} answers{parts}.",
        "cover_what_repeated": "We put {questions} questions to {assistants}, several times over, and collected {answers} "
                               "answers{parts}.",
        "naming": "answers naming {subject}",
        "rival_one": "competitor named most: {names}",
        "rival_many": "competitors named most: {names}",
        "rivals_named": "competitors named: {names}",
        "no_rival": "no competitor named",
        "bands": "favourable · neutral {mid} · unfavourable {bad}",
        "bands_namesake": "about a namesake {n}",
        "bands_fidelity": "faithful · partial {mid} · far off {bad}",
        "quote_who": "{assistant}, asked “{question}”",
        "sources_kicker": "Where the answers read from, and how they are counted",
        "sources_title": "The sites cited most and how we counted",
        "reach_col": "In the {n} answers to the questions without {subject}'s name",
        "description_col": "In the {n} answers to the questions about {subject}",
        "own_site": "{subject}'s site",
        "no_sites": "No site cited",
        "count_note": "The number beside each site counts the answers citing it.",
        "assistants": "Assistants asked: {makers}.",
        "asked_always": "Each question was asked more than once in the period.",
        "asked_some": "Some questions were asked more than once in the period.",
        "rating": "The answers to the questions about {subject} are rated from 1 to 5, against criteria written for each "
                  "question: {bands}.",
        "rating_bands": "favourable 4 or 5, neutral 3, unfavourable 1 or 2",
        "rating_bands_fidelity": "faithful to the facts 4 or 5, partial 3, far off 1 or 2",
        "presence": "For the questions without {subject}'s name, the figure counts the answers in which {names} appears.",
        "action_check": "To check",
    },
}


def join(items, lang):
    items = list(items)
    if len(items) < 2:
        return "".join(items)
    return ", ".join(items[:-1]) + f" {DECK[lang]['and']} " + items[-1]


# An Italian article or preposition written before a placeholder, and the values read with a vowel: a date on the 8th
# (otto) or the 11th (undici).
_ELIDABLE = re.compile(r"\b(il|al|dal|del|nel|sul)\s+\{(\w+)\}", re.IGNORECASE)
_VOWEL = re.compile(r"(?:8|11)(?!\d)")


def fill(template, lang, **values):
    """`template` formatted with `values`. In Italian, an article or a preposition before a value read with a vowel is
    elided: «dall'8 ottobre», «dell'11 ottobre», «l'8 ottobre». The English is formatted as written."""
    if lang == "it":
        def elide(m):
            word, name = m.group(1), m.group(2)
            if not _VOWEL.match(str(values.get(name, ""))):
                return m.group(0)
            short = ("L'" if word[0].isupper() else "l'") if word.lower() == "il" else word + "l'"
            return short + "{" + name + "}"
        template = _ELIDABLE.sub(elide, template)
    return template.format(**values)


# Phrases by which an answer says the assistant found no source of the kind the question asks
# for, matched on the folded answer (lower case, no accents). Each is anchored on the
# assistant's own search: the first person, "the provided results", or evidence that is not
# available or limited as such. Product sentences ("limited integrations", "a limited free
# plan") name no evidence, and a sentence whose subject is a third party (THIRD_PERSON: users,
# customers) reports someone else's experience, so neither counts.
EVIDENCE_EN = r"(?:information|data|details|reviews|sources|reports|testimonials|figures)"
EVIDENCE_IT = r"(?:informazion[ei]|dati|dettagli|recensioni|fonti|testimonianze|notizie)"
MISSING_EVIDENCE = {
    "en": [
        r"\b(?:not accessible|not available|unavailable|not found|limited|scarce|sparse|absent) (?:in|from|among) the "
        r"(?:provided |available |retrieved |returned |search )?(?:search )?(?:results|sources)\b",
        r"\bi (?:could not|couldn't|was unable to|am unable to|did not|didn't|cannot|can't) (?:find|locate|access|retrieve)"
        r"\b[^.]{0,60}?\b" + EVIDENCE_EN + r"\b",
        r"\bi (?:found|have found|see) (?:no|little|limited|few|only limited)\b[^.]{0,40}?\b" + EVIDENCE_EN + r"\b",
        r"\bno (?:(?:specific|reliable|public|detailed|recent|verified|employee|independent|current) )*" + EVIDENCE_EN
        + r" (?:(?:was|were|is|are|could be|can be) )?(?:found|available|located|publicly available)\b",
        r"\bthere (?:is|are|'s) (?:very |quite |only )?(?:limited|little|scarce|no|few) "
        r"(?:(?:public|reliable|specific|detailed|verified|independent|employee) )*" + EVIDENCE_EN + r"\b",
        r"\b" + EVIDENCE_EN + r" (?:on|about|for|regarding) [^.]{0,80}?\b(?:is|are|was|were|remains|remain) "
        r"(?:quite |very |rather |somewhat |fairly |extremely )?(?:limited|scarce|sparse|unavailable|not available|"
        r"hard to find)\b(?! to\b)",
        r"\b" + EVIDENCE_EN + r"\b[^.]{0,40}?\b(?:is|are) not publicly available\b",
    ],
    "it": [
        r"\b(?:non (?:e|sono) (?:stat[oaie] )?(?:accessibil[ei]|disponibil[ei]|trovat[oaie]|reperibil[ei])|"
        r"limitat[oaie]|scars[oaie]|assent[ei]) (?:nei|negli|nelle|tra i|tra le|dai|dalle) (?:risultati|fonti)\b",
        r"\bnon (?:ho|abbiamo) (?:trovato|reperito|individuato|potuto (?:trovare|reperire|consultare|accedere a))\b"
        r"[^.]{0,60}?\b" + EVIDENCE_IT + r"\b",
        r"\bnon (?:sono riuscit[oaie]|siamo riuscit[ie]) a (?:trovare|reperire)\b[^.]{0,60}?\b" + EVIDENCE_IT + r"\b",
        r"\bnon e stato possibile (?:trovare|reperire|accedere a)\b[^.]{0,60}?\b" + EVIDENCE_IT + r"\b",
        r"\bnon (?:sono|risultano|ci sono) (?:(?:disponibil[ei]|reperibil[ei]|pubblicamente disponibili) )?"
        r"(?:(?:molte|poche) )?" + EVIDENCE_IT + r"\b",
        r"\bnessun[ao]? (?:informazione|fonte|recensione|dato|testimonianza)\b[^.]{0,40}?"
        r"\b(?:disponibil[ei]|trovat[oaie]|reperibil[ei])\b",
        r"\b(?:le )?" + EVIDENCE_IT + r" (?:pubblic[hei]+ )?(?:su|sul|sullo|sulla|sui|sugli|sulle|riguardo a|"
        r"riguardo al|riguardo alla|relative a|relativi a) [^.]{0,80}?\b(?:sono|risultano|appaiono) "
        r"(?:piuttosto |molto |abbastanza |alquanto )?(?:limitat[ei]|scars[ei]|poch[ei]|insufficienti)\b",
        r"\bci sono (?:poche|scarse|pochissime) " + EVIDENCE_IT + r"\b",
    ],
}

# A third party as the subject of the sentence, before the phrase: its experience, not the
# assistant's search.
THIRD_PERSON = {
    "en": r"\b(?:users?|customers?|clients?|consumers?|buyers?|shoppers?|subscribers?)\b(?: [\w'-]+){0,3}? "
          r"(?:say|says|said|report|reports|reported|complain|complains|complained|note|noted|mention|mentioned|"
          r"could|can|cannot|can't|were|are|did|do|does|have|had)\b",
    "it": r"\b(?:utenti|utente|clienti|cliente|consumatori|acquirenti|abbonati)\b(?: [\w'-]+){0,3}? "
          r"(?:dicono|dice|hanno detto|segnalano|segnala|lamentano|lamenta|riferiscono|raccontano|non)\b",
}


# Phrases that mark an outdated term as past in the sentence that states it ("Mark Ross has left the company", "l'ex
# direttore Mario Rossi"), matched on the folded answer: the answer then states the current fact. A fact may add its own
# (`former`). Plain past tenses ("costava 1,90 €") are left out, since an answer uses them for a price it still gives.
MONTHS_EN = r"(?:january|february|march|april|may|june|july|august|september|october|november|december)"
MONTHS_IT = r"(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)"
FORMER = {
    "en": [
        r"\b(?:has|had|have) (?:since |already )?(?:left|stepped down|departed|moved on)\b",
        r"\bleft (?:the (?:company|firm|business|group|role|post|position|board)|in \d{4})\b",
        r"\bformer(?:ly)?\b", r"\bex\b", r"\bpreviously\b", r"\bno longer\b", r"\bused to\b", r"\bin the past\b",
        r"\buntil (?:(?:early|late|mid) )?(?:\d{1,2} )?(?:" + MONTHS_EN + r" )?(?:\d{1,2}, )?\d{4}\b",
        r"\b(?:was|were|has been|have been|had been) (?:replaced|succeeded)\b", r"\bsucceeded by\b",
    ],
    "it": [
        r"\bnon (?:(?:e|sono|era|erano|ricopre|guida|dirige|lavora|costa|costano) )?piu\b",
        r"\bin precedenza\b", r"\bprecedentemente\b", r"\bin passato\b", r"\bun tempo\b", r"\bex\b",
        r"\b(?:ha|hanno|aveva|avevano) lasciato\b", r"\bsi (?:e|sono) dimess[oaie]\b", r"\bsostituit[oaie] da\b",
        r"\bfino (?:al|a|alla|all') ?(?:\d{1,2}°? )?(?:" + MONTHS_IT + r" )?\d{4}\b",
        r"\bprima (?:era|erano|costava|costavano|guidava|dirigeva)\b",
    ],
}
