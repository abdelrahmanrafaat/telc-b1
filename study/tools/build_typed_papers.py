#!/usr/bin/env python3
"""Build the offline paper bank from reviewed OCR and the clean booklet pages.

The numbered scan keys and all exceptions are kept here so the generated file is
reproducible.  Marked scan pages are never shown to the learner.  The clean
booklet pages are shown inline by exam part, without PDF navigation.
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

from recovered_papers import (
    CLOZE as RECOVERED_CLOZE,
    NOTICES as RECOVERED_NOTICES,
    R2_PASSAGES as RECOVERED_R2_PASSAGES,
    R2_QUESTIONS as RECOVERED_R2_QUESTIONS,
    WRITING as RECOVERED_WRITING,
)
from writing_prompts import CLEAN_INCOMING, MARA_SECOND_TASK, SCAN_INCOMING

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "study"
MANIFEST = json.loads((STUDY / "data/corpus/manifest.json").read_text(encoding="utf-8"))

PARTS = [
    ("reading1", "Reading 1 · Match headings", 1, 5, 5, 15),
    ("reading2", "Reading 2 · Answer questions", 6, 10, 5, 20),
    ("reading3", "Reading 3 · Find matches", 11, 20, 2.5, 25),
    ("language1", "Language 1 · grammar", 21, 30, 1.5, 15),
    ("language2", "Language 2 · word choice", 31, 40, 1.5, 10),
]

SCAN_NAMES = {
    1: "Petra", 2: "Eva", 3: "Sofi", 4: "Nadia", 5: "Nicol",
    6: "Andria", 7: "Annika", 8: "Iris", 9: "Sonja", 10: "Caroline",
    11: "Vera", 12: "Jennifer", 13: "Andreas", 14: "Thomas",
    15: "Tamara", 16: "Jan", 17: "Viktor", 18: "Rita",
    19: "Alex and Cora", 21: "Karla", 24: "Miroslav",
}
SCAN_REPEATS = {
    8: "Reading 1 repeats Eva's text and headings.",
    9: "Reading 1 repeats Annika's text and headings.",
    11: "Reading 2 repeats Caroline's passage and questions.",
    12: "Reading 1 repeats Petra's text with reordered headings.",
    13: "Reading 1 repeats Nadia's text and headings.",
    15: "Reading 2 repeats Jennifer's passage and questions.",
    19: "Reading 1 repeats Thomas's text and headings.",
    24: "Reading 2 repeats Karla's bee passage and questions.",
}

# Printed keys were read from the key pages.  The corrected entries below were
# checked against their task passages.  Missing parts stay disabled.
SCAN_KEYS = {
    1: ("bdcag", "bbccc"), 2: ("dabjf", "cbbaa"),
    3: ("jigcd", "caaaa"), 4: ("acgei", "bbbbb"),
    5: ("hbgef", "caaba"), 6: ("jefdg", "ccabb"),  # Q9: B, not printed C.
    7: ("jbfag", "abcaa"), 8: ("dabjf", "bbbca"),
    9: ("jbfag", None), 10: ("hdfai", "aaacb"),
    11: ("djebc", "aaacb"), 12: ("gajfd", "babba"),
    13: ("acgei", None), 14: ("iajdc", "abbac"),
    15: ("jcbie", "babba"), 16: (None, "acbca"),
    17: ("fiehc", "aaacb"),  # Q7/8: A, not printed C/B.
    18: ("bcjag", "ccbac"),
    19: ("iajdc", "babaa"),
    21: (None, "accca"),  # Q7 is C: cities create more habitat; the circled A is wrong.
    24: (None, "accca"),  # The same bee passage and questions as set 21.
}

HEADLINES = {
    1: [
        "Angebot für Reisende: Für wenig Geld öffentliche Verkehrsmittel benutzen",
        "Bildband: Babys im Garten", "Ein Schüler mit vielen Ideen",
        "Früh übt sich: Hotels bieten Skikurse für Zweijährige an",
        "Handbuch für Hobby-Fotografen", "Neu: Mit dem Taxi gratis zur Disco",
        "Neu: Taxi-Tickets für Discobesucher", "Schulkinder schreiben spannende Geschichten",
        "Skikurs für Eltern und Kinder", "Straßenbahn und Bus im Flugticket enthalten",
    ],
    2: [
        "Zufriedenheit im Job schützt vor Stress", "Erfolgreiche Männer können auch gute Väter sein",
        "Keiner lacht so fröhlich wie der Weihnachtsmann", "Wie Männer und Frauen lachen",
        "Weniger Arbeit – weniger Stress", "Schlechte Nachrichten? Sagen Sie es mit einem Lächeln",
        "Der Beruf ist für Männer wichtiger als die Familie", "Auch ältere Menschen leiden unter Stress",
        "Frauen reagieren besser auf schlechte Nachrichten als Männer",
        "Mit 70 Jahren macht das Leben am meisten Spaß",
    ],
    3: [
        "Arbeitsplatz: Bezahlung wichtiger als Zufriedenheit", "Ausstellungseröffnung an bayerischem Gymnasium",
        "Frauen: mehr Spaß am Beruf als Männer", "Gründe für Zufriedenheit am Arbeitsplatz",
        "Immer mehr Teilzeitarbeitsplätze für Männer", "Karriere ist Männern weniger wichtig als Frauen",
        "Technik für Kleinkinder", "Technisches Museum vergibt Umwelt- und Technikpreis",
        "Umwelt- und Technikpreis", "Wünsche von berufstätigen Eltern",
    ],
    4: [
        "Bilder mit dem Computer bearbeiten", "Kirche bietet Backkurs für Kinder an",
        "Kirche eröffnet neuen Treffpunkt", "Neu: Kochbuch über Wiener Fleischgerichte",
        "Neue Computerprogramme werden getestet", "Preis für bestes Lernprogramm",
        "Rezepte für Kuchen und Torten", "Studie zeigt: Kaffeetrinker sind glücklicher",
        "Warum die Wiener ins Café gehen", "Zürcher Fotografen stellen aus",
    ],
    5: [
        "Sportkurse für ältere Menschen", "Für Jugendliche ist der Computer etwas Alltägliches",
        "Das Interesse am Handel über Internet nimmt stark ab", "Arbeiten am Computer verursacht häufig Rückenschmerzen",
        "Internetnutzer machen viele Dinge gleichzeitig", "Firmen müssen auch über Internet für Produkte werben",
        "Auch Freizeitsportarten sollten trainiert werden", "Was man gegen Rückenschmerzen tun kann",
        "Kinder wollen mit dem Computer nur spielen", "Internetnutzer interessieren sich nicht fürs Fernsehen",
    ],
    6: [
        "Märchen-Festspiele in Bremen", "Griechische Botschaft bietet Sprachkurse für Schüler",
        "Universitätsstadt wird 300 Jahre", "Wissenschaft: Von der Körpergröße hängt das Gehalt ab",
        "Durch Handel reich geworden", "Interessante Universitätsstadt mit hoher Lebensqualität",
        "Latein in deutschen Schulen wieder beliebter", "Wer wenig lacht, verdient auch weniger",
        "Fremdsprachen: Schüler lernen nur Englisch und Französisch",
        "Griechisch wird in deutschen Schulen kaum unterrichtet",
    ],
    7: [
        "Finanzielle Unterstützung für Kunstprojekte mit Schülern", "Winterveranstaltung auf dem Eis mit Musik",
        "EU-Aktionsprogramm: Unterstützung für italienische Künstler", "Kunstausstellung von italienischen Schülern",
        "Deutschlernen mit neuer Methode im Radio", "Geld für gemeinsame europäische Projekte",
        "Elternverein organisiert Kunstausstellung", "Mit der Eisenbahn ins winterliche Wien",
        "Mehr Geld für österreichische Musikschulen", "Wie Sprachaufenthalte auswählen?",
    ],
    10: [
        "Familienbildung: Schwerpunkt Beruf und Familie", "Demonstration gegen Fluglärm",
        "Flughafen Frankfurt wird zehn Jahre alt", "Flughafen Frankfurt: beliebter Veranstaltungsort",
        "Experten gegen Vergrößerung des Flughafens", "Diskussion über Flughafen und Arbeitsplätze",
        "Neue Kurse: Spiele für Mütter und Kinder", "Umwelt und Flughafen: ein Informationsabend der Bürger",
        "Neue Kurse für Kinder", "Neue Kurse: Museumsführung für junge Väter",
    ],
    11: [
        "Abendwanderungen ab 89 Euro", "Ausflugsziele für Literaturinteressierte",
        "Hinweis für Besucher der Bregenzer Festspiele", "Ihre Zeitung folgt Ihnen in den Urlaub",
        "Laute Musik stört den Nachbarn", "Musikveranstaltungen am Nachmittag",
        "Neue Zeitung für Ihre Urlaubsplanung", "Rekord: 70.000 Besucher im Bücherdorf",
        "Schlechtes Wetter: Festspiele abgesagt", "Wandern ohne Gepäck",
    ],
    12: [
        "Früh übt sich: Hotels bieten Skikurse für Zweijährige an", "Neu: Mit dem Taxi gratis zur Disco",
        "Straßenbahn und Bus im Flugticket enthalten", "Neu: Taxi-Tickets für Discobesucher",
        "Skikurs für Eltern und Kinder", "Angebot für Reisende: Für wenig Geld öffentliche Verkehrsmittel benutzen",
        "Buchtipp: Babys im Garten", "Schulkinder schreiben spannende Geschichten",
        "Ratschläge für Hobby-Fotografen", "Ein Schüler mit vielen Ideen",
    ],
    14: [
        "Eine Karte – viele Vorteile", "Endlich Ferien ohne Kinder",
        "Günstiger Urlaub für Vereinsmitglieder", "Meer statt Berge",
        "Neues Wohnprojekt für Alleinerziehende", "Reisebüros weltweit vernetzt",
        "Schweizer Seen weiterhin sehr beliebt", "Söhne schenken mehr als Töchter",
        "Schöne werden großzügiger beschenkt", "Tipps: Wo auch Kinder ihren Spaß haben",
    ],
    15: [
        "Neue Untersuchung über Familien in der Schweiz", "Ein Jahr preiswert reisen",
        "Buchtipp: Ausflüge für Familien", "Bahnfahren im nächsten Jahr um 25 % teurer!",
        "Ein Unternehmen mit vielen beruflichen Möglichkeiten", "Neue Kindersendung im Fernsehen",
        "Der Film soll echt sein: Schweizer Filmteam in Indien", "Wie man im Zug Leute kennenlernt",
        "Jeden Tag ein Stück Wirklichkeit im Fernsehen", "Filmaufnahmen im Berner Oberland",
    ],
    17: [
        "Nur wenige lesen im Zug", "Bahnfahren bei älteren Menschen immer beliebter",
        "Per Internet leichter ans Ziel", "Männer fahren besser",
        "Hilfe beim Reisen mit der Bahn", "Frauen finden den richtigen Weg",
        "Neuer Deutschkurs in Solothurn", "Jetzt wird auch im Zug gelernt",
        "Lesen im Zug ist beliebt", "Neue Verkehrsregeln für Autofahrer",
    ],
    18: [
        "Schweizer sollen gesünder leben", "Neu im Trend: Jung und gesund – mit Schokolade!",
        "Studie zeigt: Heiraten macht dick", "Japanische Studie: Vielschläfer leben länger",
        "Die Mehrheit der Schweizer treibt aktiv Sport",
        "Statistik: Unverheiratete haben oft ein paar Kilos zu viel",
        "Teures Essen für mehr Jugend und Schönheit",
        "USA: Nachfrage nach neuen Lebensmitteln geht zurück",
        "Schokolade essen – jung bleiben", "Weniger schlafen – länger leben",
    ],
    19: [
        "Eine Karte mit vielen Vorteilen", "Endlich Ferien ohne Kinder",
        "Günstiger Urlaub für Vereinsmitglieder", "Lieber Meer als Berge",
        "Neues Wohnprojekt für Alleinerziehende", "Reisebüros weltweit vernetzt",
        "Schweizer Berge weiterhin sehr beliebt", "Söhne schenken mehr als Töchter",
        "Söhne werden großzügiger beschenkt", "Tipps: Wo auch Kinder ihren Spaß haben",
    ],
}
HEADLINES[8] = copy.deepcopy(HEADLINES[2])
HEADLINES[9] = copy.deepcopy(HEADLINES[7])
HEADLINES[13] = copy.deepcopy(HEADLINES[4])

UNNUMBERED_STARTS = {
    3: ["Eine aktuelle Umfrage", "MÜNCHEN: Schüler", "WIEN. Eine einmalige", "HAMBURG. Männer", "Für Zufriedenheit"],
    4: ["Die Kunst - und Medienschule", "Neuperlach-Süd", "Geheimnisse der modernen", "Am Montag wird", "Des Gallup"],
    5: ["Falsche Körperhaltung", "Der Com puter", "Inline-Skating", "Eine Studie der Fernsehgesellschaften", "Geschäfte über das Internet"],
    6: ["In Deutschland lernen", "Dem Meer verdankt", "Freiburg,", "In einer wissenschaftlichen", "Das Statistische"],
    10: ["Der Frankfurter Flughafen wird weiter", "Der Frankfurter Flughafen erfreut", "Eine Bürgergruppe mit", "Das neue Halbjahresprogramm", "Die Volkshochschule"],
    11: ["Wenn Sie verreisen", "Im Luftkurort", "Für den einen", "In dem Bücherdorf", "Die Bregenzer"],
}

R1_TEXT_OVERRIDES = {
    (1, 1): (
        "Die neuseeländische Fotografin Anne Geddes möchte, dass Menschen nach dem Betrachten "
        "ihrer Fotos die Welt mit anderen Augen sehen. In ihrem Bildband ‚Drunten im Garten‘ "
        "zeigt sie ungewöhnliche Bilder von Babys: auf Blumen, Blättern und Beeren, verkleidet "
        "als Morcheln, Melonen oder Marienkäfer, in Tulpen oder als Schmetterlinge. Die Fotos "
        "werden durch poetische Texte und Ratschläge ergänzt."
    ),
    (1, 2): (
        "Die meisten Skikurse für Kinder beginnen erst im Alter von vier Jahren. Im Kärntner "
        "Babydorf Trebesing ist das anders: Im Windel-Wedel-Camp lernen schon Zweijährige das "
        "Skifahren. Täglich üben die Kleinen zwei Stunden unter fachkundiger Anleitung auf einem "
        "flachen Hügel. Nach einigen Tagen fahren sie mit dem Babybus ins Skigebiet Innerkrems. "
        "Auch ein Kinderhotel am Faaker See bietet seinen jüngsten Gästen Skikurse an. Fast "
        "1000 Kinder haben dort schon Skifahren gelernt."
    ),
    (1, 3): (
        "Berlins jüngster Schriftsteller hat mehr Texte verfasst, als er Jahre zählt. Daniel Story, "
        "12, hat schon rund 50 Gedichte und Erzählungen am Computer geschrieben. Bereits mit "
        "sieben Jahren dichtete er seine ersten Verse; nun ist er stolz auf seine erste "
        "Autorenlesung. Wenn seine Freunde Fußball spielen, schreibt Daniel in seinem Zimmer. "
        "Warum? ‚Ich schreibe, weil ich nicht alles erleben kann, was ich denke.‘"
    ),
    (1, 4): (
        "Ob Sie privat oder geschäftlich unterwegs sind: Mit dem Stadt-Ticket können Sie günstig "
        "die öffentlichen Verkehrsmittel benutzen. Voraussetzung ist, dass Sie mit dem Flugzeug "
        "oder mit der Deutschen Bahn über mehr als 100 Kilometer angereist sind. Für einen "
        "Aufpreis von 2,50 Euro dürfen Sie nach Ihrer Ankunft bis zu 48 Stunden mit U-Bahn, "
        "S-Bahn, Straßenbahn und Bus fahren. Das Ticket gilt an zwei aufeinanderfolgenden Tagen, "
        "die Sie beim Kauf selbst auswählen."
    ),
    (1, 5): (
        "In Mecklenburg-Vorpommern können junge Leute jetzt zum halben Preis mit dem Taxi zur "
        "Disco fahren. Die vergünstigten Tickets gibt es bei der Allgemeinen Ortskrankenkasse "
        "(AOK) und an Esso-Tankstellen. Jugendliche und junge Erwachsene zwischen 16 und 25 "
        "Jahren dürfen sie an Wochenenden und Feiertagen zwischen 20 Uhr und 6 Uhr morgens "
        "benutzen. Die Taxifahrer bekommen den vollen Fahrpreis später von ihrer Zentrale erstattet."
    ),
    (2, 1): (
        "Frauen lachen auf viele Arten: Sie kichern, glucksen und manchmal klingt ihr Lachen "
        "fast wie Gesang. Bei Männern kommt das seltener vor. Gemeinsam ist beiden, dass sie "
        "beim fröhlichen Lachen Vokale im Zentrum des Mundes bilden. Das tiefe ‚Ho, ho, ho‘ des "
        "Weihnachtsmanns wird dagegen kaum als fröhlich empfunden, denn dieser Laut entsteht "
        "weiter hinten im Mundraum."
    ),
    (2, 2): (
        "Viel Arbeit bedeutet nicht unbedingt viel Stress. Frauen in medizinischen Berufen "
        "klagen trotz hoher Belastung seltener über stressbedingte Krankheiten als Raumpflegerinnen, "
        "Kindergärtnerinnen oder Berufsschullehrerinnen. Das ergab eine Untersuchung des "
        "Hamburger IPO-Instituts mit 1000 Frauen und Männern. Gegen Stress helfen laut Studie "
        "ein angenehmes Betriebsklima, ein gutes Verhältnis zur Chefin oder zum Chef und die "
        "Möglichkeit, die Arbeit selbstständig zu planen."
    ),
    (2, 3): (
        "Ein neues Buch zeigt, wie Männer ihre Fähigkeiten aus dem Arbeitsleben bei der "
        "Kindererziehung nutzen können und so zu guten Vätern werden. Gemeinsame Erziehung "
        "wird darin zur Partnerarbeit, geschicktes Verhandeln hilft beim Zähneputzen, und der "
        "Familienurlaub bietet Gelegenheit, die Kinder intensiv kennenzulernen."
    ),
    (2, 4): (
        "Eine Studie der Universität Essex hat ergeben, dass Menschen mit 70 Jahren am "
        "glücklichsten sind. Zwar haben viele dann gesundheitliche Probleme, aber sie genießen "
        "auch viel Freizeit und haben weniger Stress. Einen ersten Höhepunkt der Lebensfreude "
        "erreichen Menschen der Studie zufolge mit 15 Jahren. Zwischen 30 und 50 tragen sie "
        "meist die größte Verantwortung; Pflichten bestimmen ihren Alltag."
    ),
    (2, 5): (
        "Warum bleiben manche Managerinnen erfolgreich, wenn sie schlechte Nachrichten "
        "überbringen? Sie verbinden die Nachricht mit Humor. Ein Londoner Soziologe beobachtete, "
        "dass bei Reden mit unangenehmem Inhalt oft gelacht wird. Die Rednerinnen und Redner "
        "provozieren das Lachen mit bestimmten Wörtern oder einem breiten Lächeln. Die heitere "
        "Stimmung soll dem Publikum helfen, die Nachricht anzunehmen."
    ),
    (4, 5): (
        "Eine Studie des Gallup-Instituts untersuchte, warum Wienerinnen und Wiener ins Kaffeehaus gehen. "
        "Viele besuchen regelmäßig ein Café in der Nähe ihrer Wohnung. Sie bleiben im Durchschnitt 54 Minuten. "
        "Für die meisten ist das Plaudern mit Freunden der wichtigste Grund für den Besuch."
    ),
    (11, 1): (
        "Wenn Sie verreisen, wünschen wir Ihnen erholsame Ferien. Lassen Sie sich Ihre Zeitung kostenlos "
        "an Ihren Urlaubsort in Europa nachsenden. Der Bezugspreis bleibt unverändert. Informationen und "
        "Coupons finden Sie in unserem Reise-Service oder telefonisch bei der Hannoverschen Allgemeinen Zeitung."
    ),
    (18, 1): (
        "Der Schokolade-Boom zeigt sich hierzulande nicht nur im hohen Verbrauch: Jeder Schweizer "
        "isst fast zwölf Kilo Schokolade im Jahr. Er hat nun auch die Schönheitsindustrie erreicht. "
        "Vom 16. Januar bis zum 24. Februar bietet das Grand Hotel Bad Ragaz unter dem Namen "
        "Choco Therapy zahlreiche kosmetische Behandlungsmethoden mit Schokolade an. Die Bäder, "
        "Massagen und Hautcremes mit Kakao sind ernst gemeint, denn Kakao soll eine belebende "
        "Eigenschaft haben, die den Menschen jung und gesund aussehen lässt."
    ),
    (18, 2): (
        "Frisch verheiratete Paare nehmen oft schon in den Flitterwochen einige Kilos zu, weil sie "
        "ihre Essgewohnheiten ändern. Das belegt eine neue Studie. In Deutschland sind fast die "
        "Hälfte der verheirateten Frauen und circa zwei Drittel der Ehemänner übergewichtig. "
        "Alleinstehende sind vermutlich schlanker, weil sie besonderen Wert auf ihr Äußeres legen, "
        "mehr Sport treiben und sich selten Zeit für gemütliche Mahlzeiten nehmen."
    ),
    (18, 3): (
        "Wer acht Stunden und länger schläft, hat eine deutlich kürzere Lebenserwartung. Das "
        "berichtete das Apothekenmagazin Gesundheit am Mittwoch und bezog sich dabei auf eine "
        "neue japanische Studie. Schlecht für die Männer, denn laut dieser Studie schlafen Männer "
        "im Durchschnitt eine halbe Stunde länger pro Nacht als Frauen. Aber es gibt auch eine gute "
        "Nachricht für die Viel- und Langschläfer: Wer lange schläft, hat weniger Gewichtsprobleme "
        "und fühlt sich gesünder."
    ),
    (18, 4): (
        "Nach dem Motto ‚beschwingt und bewegt‘ starten die Schweizer Gesundheitsbehörden eine "
        "landesweite Bewegungskampagne. Dabei soll die Schweizer Bevölkerung aufgerufen werden, "
        "ausgewogen zu essen und sich täglich zu bewegen. Fast zwei Drittel der Bevölkerung in "
        "der Schweiz sind wenig aktiv und essen zu viel. Die Kampagne soll den Leuten zeigen, "
        "wie Sport und gesunde Ernährung ohne großen Aufwand in den Alltag integriert werden "
        "können, zum Beispiel mit einem Spaziergang am Mittag oder mit einem Apfel zum Znüni "
        "statt Schokolade."
    ),
    (18, 5): (
        "‚Du bist, was du isst‘ hat als Slogan ausgedient. Heute muss es heißen: ‚Gut aussehen "
        "mit dem richtigen Essen.‘ Der Trend kommt aus den USA. Dort kaufen bereits viele Leute "
        "neue teure Lebensmittel mit wissenschaftlichen Inhaltsstoffen, die dem Kunden ein "
        "jüngeres und schöneres Aussehen versprechen. So bietet ein New Yorker Nobelhotel das "
        "Menü gegen graue Haare an, das gegen das Älterwerden wirken soll. Aber wer wird schon "
        "eine solche Mahlzeit bestellen? Millionen von Leuten, so die Trendforscher. Und zwar "
        "aus dem einfachen Grund, weil jeder jung und gut aussehen will, und das mit möglichst "
        "wenig Aufwand."
    ),
}

R2_PASSAGE_OVERRIDES = {
    1: (
        "Leipzigerin geht in den USA auf Sendung\n\n"
        "Drei Monate Praktikum für junge Sachsen im Land der unbegrenzten Möglichkeiten\n\n"
        "‚Manchmal fühle ich mich wie ein Missionar‘, scherzt Ulrike Rudelt. Das Bild vom "
        "Deutschen, der Lederhosen trägt, Bier trinkt und Sauerkraut isst, hält sich ihrer "
        "Meinung nach in der amerikanischen Öffentlichkeit und wird besonders in der Werbung "
        "oft wiederholt. Dagegen kämpft die 25-Jährige. Sie macht ein dreimonatiges Praktikum "
        "am Institute of International Studies in Kalifornien und erzählt dort oft von ihrer Heimat.\n\n"
        "An der Universität in Monterey darf die Leipziger Studentin zunächst bei Seminaren "
        "zusehen und auch selbst unterrichten. Studierende und Lehrende interessieren sich sehr "
        "für die deutsche Sprache, Geschichte und Gegenwart. Besonders gern spricht Ulrike "
        "über den Mauerfall und die Entwicklung Ostdeutschlands nach der Wende. ‚Die Chancen, "
        "die ich jetzt habe, hatten meine Eltern nicht‘, sagt sie. Schon früher war sie nach dem "
        "Studium als Au-pair-Mädchen in England und absolvierte Austauschpraktika in den USA "
        "und den Niederlanden.\n\n"
        "Cornelia Schiemenz erlebte den American Way of Life zunächst bei einem einwöchigen "
        "Einführungsseminar in New York. Auf dem Programm standen Ausflüge und Vorträge über "
        "Welthandel, Arbeitslosigkeit, Wirtschaft und Kriminalität. In Denver lernt die 23-jährige "
        "Studentin nun die Arbeit eines Fernsehsenders kennen. Nach wenigen Tagen steht sie "
        "selbst vor der Kamera und produziert Beiträge. ‚Ich bin absolut glücklich‘, sagt sie.\n\n"
        "Antje Kutzer, die dritte Leipzigerin, kam nach Los Angeles. Nach dem Abitur hatte "
        "sie Reiseverkehrskauffrau gelernt. Anfangs hatte sie Heimweh. Dann stellte sie sich "
        "ihrer Chefin auf Englisch vor. Diese antwortete freundlich auf Deutsch und freute sich "
        "darüber, dass Antje ihre Arbeit kennenlernen wollte.\n\n"
        "Die drei Frauen gehören zu 20 jungen Berufsanfängerinnen und Berufsanfängern aus "
        "Ostdeutschland, die aus 2100 Bewerbungen für ein dreimonatiges Praktikum in den USA "
        "ausgewählt wurden. Bei der Auswahl achtet man auch auf frühere Auslandserfahrung. "
        "Die Unternehmen stellen hohe Anforderungen; das Programm ist mehr als eine Reise."
    ),
    2: (
        "Geheimnisse des Schlafes\n\n"
        "Schlafstörungen: Die meisten Ursachen sind harmlos\n\n"
        "Lange glaubte man, Schlaf sei nur ein Zustand, in dem der Körper Energie spart und "
        "alles langsamer abläuft. Erst in den 1950er-Jahren fand man heraus, dass Schlafen "
        "ein aktiver Vorgang mit verschiedenen Phasen ist. Der Schweizer Schlafforscher "
        "Alexander Borbély verglich diese Phasen mit einer Treppe, über die wir jede Nacht "
        "mehrmals gehen.\n\n"
        "Zuerst sind wir wach, dann schlafen wir ein und gelangen in einen tiefen Schlaf. "
        "Danach folgt wieder eine leichte Schlafphase mit lebhaften Träumen und schnellen "
        "Augenbewegungen. Daher heißt sie REM-Schlaf. Diese Phase dauert im Gegensatz zu "
        "anderen Phasen nur etwa 20 Minuten, ist aber für die Erholung besonders wichtig.\n\n"
        "Die Wissenschaft hat noch lange nicht alle Fragen des Schlafes gelöst. Sicher ist: "
        "Wir brauchen ihn für unsere körperliche Erholung, auch wenn er uns manchmal wie "
        "Zeitverschwendung vorkommt. Immerhin verbringen wir ein Drittel unseres Lebens "
        "schlafend.\n\n"
        "Warum können wir nicht immer sofort einschlafen, wenn wir müde sind? Viele Menschen "
        "in westlichen Industrieländern klagen über gelegentliche oder dauerhafte "
        "Schlafstörungen. Der Körper und besonders das Gehirn müssen erst die Eindrücke des "
        "Tages verarbeiten. Dieses empfindliche System kann schon durch kleine äußere oder "
        "innere Ursachen gestört werden.\n\n"
        "Zu den äußeren Ursachen gehören Lärm, eine ungewohnte Umgebung, spätes oder "
        "reichliches Essen, Kälte und Wärme. Innere Ursachen sind zum Beispiel Schmerzen, "
        "Angst oder Ärger über ungelöste Konflikte. Auch Krankheiten und Medikamente können "
        "den Schlaf beeinträchtigen.\n\n"
        "Wer nur gelegentlich nachts aufwacht oder einige Tage schlecht schläft, braucht "
        "sich keine Sorgen zu machen. Ein paar schlaflose Nächte lassen sich nachholen. "
        "Eine wirkliche Schlafstörung liegt erst vor, wenn Leistungsfähigkeit oder Gesundheit "
        "auf Dauer stark beeinträchtigt werden. Dann sollte man ärztlichen Rat suchen."
    ),
    18: (
        "Abenteuer Weltumrundung\n\n"
        "Von Antje Blinda\n\n"
        "CO₂-Ausstoß: null. Geplante Strecke: einmal um die Welt. Endlich wird der Traum von "
        "Louis Palmer wahr: Der Schweizer startet mit seinem Auto, das mit Sonnenenergie fährt, "
        "zur Weltumrundung. Er will damit zeigen, dass Autofahren auch geht, ohne der Umwelt "
        "zu schaden.\n\n"
        "‚Entwickelt für mich ein Fahrzeug für eine Weltreise, das mit Sonnenenergie fährt‘, "
        "forderte Louis Palmer Studenten an Schweizer Universitäten vor drei Jahren auf. Heute "
        "ist das Auto fertig: ein dreirädriges Fahrzeug mit zwei Sitzplätzen. Am 3. Juli starten "
        "er und sein siebenköpfiges Team in Luzern. Das Auto soll als erstes Solarfahrzeug die "
        "Welt umrunden.\n\n"
        "Die ganze Welt wartet auf revolutionäre Erfindungen für ein umweltbewusstes Auto, "
        "sagt der Schweizer. Er will darauf aufmerksam machen, dass die technischen Lösungen "
        "schon jetzt vorhanden sind. Mit 14 Jahren hatte Louis den Entschluss gefasst: Gegen "
        "die Veränderung des Klimas muss etwas getan werden. Die Lösung hatte er auch schon: "
        "Mit kräftigen Strichen zeichnete er ein Rennauto, verziert mit lachenden Sonnen. "
        "Der Rest war für ihn eine Frage der Organisation und einer konsequenten Lebensplanung. "
        "‚Ich unterteile mein Leben in drei Phasen‘, sagt Palmer und lacht über sich selbst: "
        "Zwischen 20 und 30 die Welt kennenlernen, zwischen 30 und 40 die Welt aufmerksam "
        "machen und zwischen 40 und 50 die Welt verändern.\n\n"
        "Phase eins begann mit 23 Jahren: Er zog aus, um 50 Länder auf allen Kontinenten zu "
        "bereisen. ‚Anstatt an die Uni zu gehen, habe ich die Welt studiert.‘ Mit dem Fahrrad "
        "fuhr er von Kenia nach Kapstadt, mit einem Segelflugzeug überflog er Südamerika und "
        "als Fotograf reiste er mehrmals nach Afghanistan.\n\n"
        "Phase zwei startete vor drei Jahren: Palmer konnte Studenten von vier Universitäten "
        "gewinnen, die für ihn das Auto bauten. Schwierig war es aber, Firmen und private "
        "Sponsoren für die finanzielle Unterstützung zu finden, meint Palmer. Doch auch das "
        "hat dann schließlich geklappt.\n\n"
        "Nun ist Palmer bereit für die Tour. ‚Ich habe keine Ahnung, was auf uns zukommt‘, "
        "sagt der erfahrene Globetrotter, der sechs Sprachen spricht. ‚Ich habe schon etwas "
        "Angst, zum Beispiel vor dem Straßenverkehr in Millionenstädten oder unvorhersehbaren "
        "Zwischenfällen. Das Schlimmste ist aber, wenn jeder Tag wie der andere ist.‘ In den "
        "nächsten 16 Monaten wird es dazu nicht kommen."
    ),
}

# Rita's question page is readable visually, but OCR interleaves its choices.
# Keep the verified transcription with the other reviewed source corrections.
R2_QUESTIONS_OVERRIDES = {
    18: [
        ("Mit 23 Jahren wollte Louis Palmer", [
            "für Studenten Reisen nach Südamerika organisieren.",
            "mit dem Fahrrad durch 50 verschiedene Länder fahren.",
            "viele verschiedene Länder kennenlernen.",
        ]),
        ("Sein Projekt konnte Palmer realisieren,", [
            "weil er einen Preis von einer Universität gewonnen hat.",
            "weil er finanzielle Unterstützung von vier Universitäten erhalten hat.",
            "weil ihn Firmen und Universitäten unterstützt haben.",
        ]),
        ("Schon als Jugendlicher", [
            "baute Louis an einem umweltfreundlichen Auto.",
            "wollte Louis etwas für die Umwelt tun.",
            "wusste Louis genau, wie er sein Leben einteilen will.",
        ]),
        ("Palmers Auto", [
            "fährt mit alternativer Energie.",
            "geht auf eine dreijährige Weltreise.",
            "hat genug Platz für sieben Personen.",
        ]),
        ("Louis Palmer", [
            "hat für die Weltreise sechs Sprachen gelernt.",
            "möchte mit seinem Auto nicht durch Großstädte fahren.",
            "wird sich in nächster Zeit nicht langweilen.",
        ]),
    ],
}

R2_QUESTION_FIXES = {
    (1, 7): {"prompt": "Die Eltern von Ulrike Rudelt"},
    (2, 6): {"prompt": "Der Schweizer Schlafforscher Alexander Borbély"},
    (3, 10): {"a": "erhält von den Kindern Geschenke aus verschiedenen Materialien."},
    (5, 6): {"prompt": "In den Computerkursen von Franz Krapfenbauer"},
    (6, 6): {"skip": "sul"},
    (7, 10): {"c": "studierte am Garnier-Institut."},
    (11, 7): {"b": "wollten lieber draußen im Freien spielen."},
    (14, 7): {"b": "werden Polizisten nur selten mit Du angesprochen."},
}

SCAN_WRITING = {
    1: ("Petra kann das Ferienhaus ihres Onkels im Schwarzwald kostenlos nutzen und lädt dich mit Familie oder Freunden ein.", ["Warum du gern nach Deutschland kommen möchtest", "Wie du anreisen willst", "Was ihr gemeinsam machen könntet", "Wen du mitbringen möchtest"], 100),
    2: ("Eva hat eine neue Stelle als Journalistin bei der Zeitschrift VIA. Sie fragt nach deinem Traumberuf und deinem Deutschlernen.", ["Deine Fortschritte beim Deutschlernen", "Reaktion auf Evas neue Stelle", "Was es bei dir Neues gibt", "Dein Traumberuf"], 0),
    3: ("Sophie arbeitet seit zwei Monaten gern in Würzburg, kennt dort aber außerhalb der Arbeit kaum jemanden und lädt dich zum Besuch ein.", ["Was es bei dir Neues gibt", "Was du in der Freizeit gern machst", "Tipps, wie Sophie Leute kennenlernen kann", "Reaktion auf ihren Besuchsvorschlag"], 0),
    4: ("Nadja schlägt vor, einen großen Garten am Stadtrand mit dir zu teilen.", ["Reaktion auf den Vorschlag", "Fragen zum Garten", "Wie du zum Garten kommst", "Was es bei dir Neues gibt"], 0),
    5: ("Nicoles Bruder ist für zwei Monate zu Besuch, sieht aber sehr viel Sport im Fernsehen. Sie bittet um Rat.", ["Eigene Erfahrungen mit Geschwistern oder Freunden", "Tipps für Nicole", "Deine Meinung über den Bruder", "Was du gern mit anderen unternimmst"], 0),
    6: ("Andreas ist aus dem Urlaub zurück. Sein neuer Kollege Roberto kennt in der Stadt noch niemanden; Andreas fragt, ob er Kollegen einladen soll.", ["Wie Andreas Roberto helfen kann", "Ob du lieber allein oder mit Kollegen arbeitest", "Was du nach dem Urlaub gemacht hast", "Was es bei dir Neues gibt"], 0),
    7: ("Annika möchte im Sommer mit dir günstig verreisen und dabei auch Sport machen.", ["Was du am Wochenende unternommen hast", "Wohin du gern reisen würdest", "Was du im Urlaub gern machst", "Wie ihr beim Reisen Geld sparen könnt"], 0),
    8: ("Iris hat ihre Deutschprüfung hinter sich und organisiert ein Abschlussfest für ihren Kurs. Sie fragt nach Ort und Musik.", ["Reaktion auf ihre Prüfung", "Deine Meinung zu einem Restaurant als Feierort", "Welche Musik ihr spielen könntet", "Deine Urlaubspläne"], 0),
    10: ("Caroline erwartet eine 16-jährige Schülerin aus deinem Land für zwei Wochen und möchte sie gut aufnehmen.", ["Reaktion auf den Besuch", "Vorschläge für Essen und Trinken", "Warum du lange nicht geschrieben hast", "Unternehmungen mit der Schülerin"], 0),
    11: ("Vera hat eine neue Arbeitsstelle. Der Arbeitsweg mit Bus und Fahrrad ist schwierig, und sie lädt dich zu einem Treffen ein.", ["Was es bei dir Neues gibt", "Wie du zur Arbeit oder zum Deutschkurs kommst", "Fragen zu Veras neuer Stelle", "Vorschlag für eine gemeinsame Unternehmung"], 0),
    12: ("Jennifers Schwester Janine heiratet im Oktober. Jennifer bittet um eine frühe Rückmeldung zu deiner Teilnahme.", ["Reaktion auf die Neuigkeit", "Übernachtungsmöglichkeit", "Dass du zur Hochzeit kommen möchtest", "Idee für ein Hochzeitsgeschenk"], 0),
    13: ("Andreas ist in eine größere Wohnung mit Arbeitszimmer gezogen und lädt dich im Sommer ein.", ["Deine Erfahrungen mit dem Computer", "Etwas über deine Wohnung", "Ob du Andreas besuchen möchtest", "Was es bei dir Neues gibt"], 0),
    14: ("Thomas plant für übernächsten Samstag einen Ausflug mit Bus und Schiff. Wegen eines gebrochenen Beins kann er noch nicht gut laufen.", ["Alternative bei schlechtem Wetter", "Einladung annehmen", "Fragen zum Ausflug", "Reaktion auf den Sportunfall"], 0),
    15: ("Tamara hat eine interessante neue Arbeitsstelle, ist oft unterwegs und möchte dich und deine Familie bei einer Dienstreise treffen.", ["Vorschlag zum Treffen", "Wen du mitbringen möchtest", "Frage zu ihrer neuen Stelle", "Warum du nicht geschrieben hast"], 0),
    16: ("Jan schreibt aus Rom über Museen, Parks, Essen und ein Rockkonzert. Er fragt nach deiner Lieblingsstadt und deinem nächsten Urlaub.", ["Deine Lieblingsstadt", "Welche Musik du magst", "Pläne für den nächsten Urlaub", "Treffen mit Jan"], 0),
    17: ("Viktor schickt Grüße und ein Buch von seiner Malta-Reise. Er möchte sich nach dem Urlaub wieder treffen.", ["Deine Hobbys", "Reaktion auf das Buch", "Pläne für den nächsten Urlaub", "Treffen mit Viktor"], 0),
    18: ("Rita erzählt von ihrer Hochzeit mit Karl und sucht ein Ziel für die Hochzeitsreise. Sie fragt nach deiner neuen Arbeitsstelle und lädt dich zu einem Besuch ein.", ["Deine neue Arbeitsstelle und wie dir die Arbeit gefällt", "Wie man in deinem Land heiratet", "Ein Vorschlag für Ritas und Karls Hochzeitsreise", "Ob und wann du Rita und Karl besuchen kannst"], 0),
}

# These two marked notice pages were read visually and rewritten as neutral text.
# Eligibility, opening times and rental-versus-sale distinctions are preserved.
NOTICE_DATA = {
    1: {
        "key": "gfjaxexcil",
        "situations": [
            "Sie möchten für ein Jahr in Wien Psychologie studieren und suchen eine günstige Mietwohnung.",
            "Sie möchten am Abend ins Kino gehen und suchen jemanden, der auf Ihr Kind aufpasst.",
            "Sie möchten in den Sommerferien nebenbei Geld verdienen und suchen einen Job.",
            "Sie organisieren ein Geburtstagsfest und brauchen einen Raum. Essen und Getränke möchten Sie selbst besorgen.",
            "Bekannte ziehen aus beruflichen Gründen nach Salzburg und suchen dort eine Mietwohnung.",
            "Ihre 23-jährige Freundin hat einen Computerkurs abgeschlossen und sucht eine Stelle.",
            "Ihr zwölfjähriger Sohn wünscht sich ein Buch über Sterne.",
            "Ihre Kinder möchten am Nachmittag einen geeigneten Film im Kino sehen.",
            "An einem warmen Sommerabend möchten Sie mit Freunden einen Film im Freien sehen.",
            "Ihre Freundin ist Erzieherin, arbeitslos und sucht eine Stelle als Kindermädchen in einer Familie.",
        ],
        "notices": [
            "Feiern im Café-Restaurant Weberknecht: großer Festsaal für bis zu 100 Gäste, mit Musikanlage, Buffet- und Getränketischen. Sie dürfen Speisen und Getränke selbst mitbringen; nur die Saalmiete fällt an.",
            "Privatkindergarten Bambi: helle, kindergerechte Räume, eigene Spielwiese, Betreuung Montag bis Freitag von 8 bis 18 Uhr.",
            "Kino-Center: mehrere Säle mit Nachmittagsvorstellungen; darunter Bambi für Kinder. Andere Filme laufen am Abend.",
            "Partyservice: Wir kümmern uns bei Ihrem Fest um Speisen und Getränke, Geburtstags- und Hochzeitsmenüs. Reservierung spätestens vier Wochen vorher.",
            "AirPlus sucht Sachbearbeiterin oder Sachbearbeiter für den Kundendienst. Bewerber zwischen 22 und 26 Jahren mit Matura/Abitur, guter Computerkenntnis und Interesse am Kundenkontakt.",
            "Lisa, 23-jährige Psychologiestudentin, hat Erfahrung im Umgang mit Kindern und betreut Ihre Kinder stundenweise. 10 Euro pro Stunde.",
            "Studentenhit in Wien: Einzimmerwohnung, 30 m², Bad und WC, in Uninähe. Befristete Vermietung für ein Jahr; 300 Euro monatlich inklusive Betriebskosten.",
            "Studenteneigentum in Wien: Ein- bis Zweizimmerwohnung in ruhiger Lage, zum Kauf für 50.000 Euro.",
            "Kino unter Sternen: Open-Air-Vorstellung im Augarten. Heute um 21:30 Uhr: Meet Me in St. Louis.",
            "Stadtkino sucht für die Sommermonate Juli bis September junge Mitarbeiterinnen und Mitarbeiter für Kartenverkauf und Buffet, zehn Stunden pro Woche am Abend.",
            "Volkshochschule Simmering: berufsorientierte PC-Kurse am Abend und am Wochenende.",
            "Familie Hock sucht eine zuverlässige, erfahrene, freundliche Babysitterin oder ein Kindermädchen. Arbeitszeit nach Absprache.",
        ],
    },
    2: {
        "key": "efhxcakxib",
        "situations": [
            "Ihr Bekannter ist Sportlehrer und sucht eine Nebenbeschäftigung in einem Verein.",
            "Ein Bekannter von Ihnen, 39, sucht eine Partnerin. Er reist und wandert gern.",
            "Ihre hübsche Freundin ist Studentin und sucht für die Sommersemesterferien einen Job.",
            "Sie suchen eine Konzertkarte für das kommende Wochenende.",
            "Ihre 30-jährige Freundin hat in einem Hotel in Spanien gearbeitet und sucht eine ähnliche Arbeit in Deutschland.",
            "Ihre 55-jährige Nachbarin sucht jemanden für Reisen und klassische Konzerte.",
            "Sie möchten kleinere Reparaturen an Ihrem Auto selbst machen lernen.",
            "Die 18-jährige Tochter einer russischen Bekannten sucht eine Au-pair-Stelle in Deutschland.",
            "Ihre 21-jährige Bekannte sucht eine Stelle als Kindergärtnerin.",
            "Eine Freundin sucht Tipps für eine erfolgreiche Bewerbung.",
        ],
        "notices": [
            "Ehemaliger Musiklehrer und Beethoven-Fan, jung gebliebener Rentner, sucht eine kultur- und musikbegeisterte Begleiterin über 50 für Konzerte, Opern und Reisen.",
            "Richtig bewerben: Das 11-Punkte-Programm zur erfolgreichen Bewerbung mit Musterbeispielen und Checklisten. Jetzt im Buchhandel.",
            "Hotel Vier Jahreszeiten sucht eine Rezeptionistin oder einen Rezeptionisten zwischen 20 und 35 Jahren mit freundlichem Auftreten und Fremdsprachenkenntnissen.",
            "Ratgeber Au-pair: Buch über die Suche und Auswahl eines Au-pair-Mädchens, Verträge, Alter und weitere Fragen.",
            "Sportclub Erbach sucht einen Jugendtrainer für die Vereinsjugend. Zwei Nachmittage pro Woche, je drei Stunden; Handball, Volleyball, Basketball und Fußball.",
            "Nette Lehrerin, über 30, sucht humorvollen und intelligenten Partner Ende 30 für Reisen, Wanderungen und Gespräche.",
            "Autohaus Robert & Sohn sucht ausgebildete Automechaniker oder Autoschlosser mit Freude am Beruf.",
            "Großes Modehaus sucht junge weibliche und männliche Models für Modenschauen in Deutschland und Österreich im Juli und August.",
            "Kindergarten Hokus Pokus sucht eine kinderliebe, kreative und geduldige Mitarbeiterin zum 1. September.",
            "Stadtverwaltung Erbach: kostenlose Broschüre über Sportvereine und Veranstaltungen in der Stadt.",
            "Handbuch Auto: bebilderte Anleitungen für viele Reparaturarbeiten am eigenen Auto.",
            "Familie in Berlin sucht ab Winter ein russisches Au-pair-Mädchen für Kinderbetreuung und leichte Hausarbeit. Mindestalter: 21 Jahre; Studentin, gute Referenzen und Russischkenntnisse.",
        ],
    },
}

# Blank markers deliberately remain in the text.  Every enabled gap has its
# original options and a key; Petra's broken source sentence at Q35 is excluded.
CLOZE_DATA = {
    1: {
        "language1": {
            "key": "baaabbaabb",
            "passage": (
                "Sehr geehrter Herr Meyerhofer,\n\nWie Sie wissen, miete ich nun schon seit drei Jahren eine Wohnung in (21) Haus. "
                "Ich (22) die ganze Zeit sehr zufrieden, denn im Haus war es immer ruhig, sauber und sicher. "
                "In der Zwischenzeit (23) sich die Wohnqualität durch die Eröffnung des Restaurants im Erdgeschoss "
                "aber deutlich verschlechtert. (24) spät abends höre ich nun täglich (25) Lärm der Restaurantgäste "
                "im Garten. Die Mülleimer im Hof sind immer überfüllt, die Parkplätze vor dem Haus, (26) eigentlich "
                "für die Mieter reserviert sind, sind immer besetzt, und das Treppenhaus ist ständig verschmutzt. "
                "Außerdem fühle ich mich (27) Haus nicht mehr sicher, weil das Restaurant oft die ganze Nacht "
                "(28) hat. Ich möchte Sie dringend bitten, sich um diese (29) zu kümmern und mit den "
                "Restaurantbesitzern zu sprechen. Vielleicht könnte (30) gemeinsam eine Lösung finden.\n\n"
                "Mit freundlichen Grüßen\nAnneliese Kühne"
            ),
            "choices": [
                ["Ihr", "Ihrem", "Ihren"], ["war", "wäre", "würde"], ["hat", "ist", "wurde"],
                ["Bis", "Nach", "Von"], ["dem", "den", "der"], ["denen", "die", "diese"],
                ["im", "in", "ins"], ["geöffnet", "öffnen", "öffnet"],
                ["Problem", "Probleme", "Problemen"], ["er", "man", "wir"],
            ],
        },
        "language2": {
            "key": "hdfieacblj",
            "passage": (
                "Sehr geehrter Herr Blanco Ruiz,\n\nich schreibe Ihnen auf die Anzeige, die (31) in der heutigen "
                "Bild-Zeitung aufgefallen ist. Da ich (32) einige Monate beruflich nach Südamerika gehe, "
                "muss ich sehr schnell Spanisch lernen. Für einen richtigen Sprachkurs habe ich leider (33) Zeit. "
                "Aber Ihre Methode interessiert mich, vor allem die Sprachübungen (34) den CDs. "
                "Ich denke, damit könnte ich ganz (35) [Satz im Scan unvollständig]. Ich arbeite (36) liebsten "
                "mit meinem PC. Sie schreiben, (37) Ihr Programm besonders die alltägliche Kommunikation fördert. "
                "Wie lange wird es dauern, (38) ich mich mit meinen Geschäftsfreunden richtig unterhalten kann? "
                "Und wie viele Stunden (39) Woche sollte man mindestens üben? Können Sie mir eine Musterlektion "
                "schicken? Ich (40) gerne ausprobieren, wie Ihre Methode funktioniert.\n\n"
                "Mit freundlichen Grüßen\nKarin Überschär"
            ),
            "bank": ["am", "bis", "dass", "für", "gute", "keine", "mich", "mir", "mit", "möchte", "ohne", "pro", "während", "wäre", "würden"],
            "disabled": {35: "The source sentence is incomplete; this item cannot be scored fairly."},
        },
    },
    2: {
        "language1": {
            "key": "bbbaaccbbc",  # Q26 is C ('trotzdem'), not the printed B.
            "passage": (
                "Sehr geehrter Herr Buschhaus,\n\nschade, (21) Sie CHIP nicht weiter beziehen (22). "
                "Die Belieferung beenden wir mit unserem (23) Heft. Sie erhalten daher die darauf folgende "
                "Ausgabe nicht (24). Wir (25) Sie natürlich nur ungern als Abonnenten und würden uns freuen, "
                "wenn Sie CHIP (26) ab und zu am Kiosk kaufen. Vielleicht gelingt es uns, (27) wieder von "
                "der Qualität von CHIP zu überzeugen. (28) Sie noch Fragen haben oder sich wieder für ein "
                "Abonnement entscheiden, stehen wir Ihnen gerne unter (29) Nummer 0781/639 6259 von "
                "montags bis freitags von 8 bis 18 Uhr zur Verfügung.\n\nMit (30) Grüßen\nIhr CHIP-Aboservice"
            ),
            "choices": [
                ["darum", "dass", "weil"], ["möchte", "möchten", "möchtest"],
                ["nächste", "nächsten", "nächstes"], ["mehr", "noch", "nur"],
                ["verlieren", "verliert", "verloren"], ["obwohl", "trotz", "trotzdem"],
                ["Ihnen", "sie", "Sie"], ["Aber", "Falls", "Wann"],
                ["das", "der", "die"], ["freundlich", "freundlichem", "freundlichen"],
            ],
        },
        "language2": {
            "key": "odfkgihanm",
            "passage": (
                "Sehr geehrter Herr Maier,\n\nich habe Ihre Anzeige in der Zeitung vom letzten (31) gelesen und "
                "interessiere mich sehr (32) das Angebot. Ich (33) mit meiner Mutter und ihrer Schwester, die "
                "beide schon etwas ältere Damen sind, im September ein paar (34) Urlaub machen und benötige "
                "daher einige Informationen. Ist die Benutzung des Hallenbads und der Sauna im Preis enthalten "
                "oder (35) wir diese extra bezahlen? Weiters würde mich interessieren, (36) Pensionisten eine "
                "Ermäßigung bekommen. Sie schreiben darüber leider (37) in Ihrer Anzeige. (38) möchte ich wissen, "
                "ob man in der Gegend um das Hotel einfache Wanderungen unternehmen kann. Ich wäre Ihnen "
                "sehr dankbar, (39) Sie mir Bildmaterial und eine Preisliste zukommen lassen könnten. "
                "Ich bedanke mich im (40) für die Informationen.\n\nMit freundlichen Grüßen\nAnneliese Schneeberger"
            ),
            "bank": ["außerdem", "dürfen", "erstens", "für", "keines", "möchte", "müssen", "nichts", "ob", "obwohl", "Tage", "über", "voraus", "wenn", "Wochenende"],
        },
    },
    16: {
        "language1": {
            # Q28 is A (unter), despite the printed key's B (neben).
            "key": "baaababaca",
            "passage": (
                "An alle Kunden\n\nSehr geehrter Herr Schröder,\n\n"
                "zum Start (21) das neue Geschäftsjahr haben wir uns für Sie etwas ganz Besonderes "
                "ausgedacht: einen attraktiven Gewinn! (22) dem Beginn des neuen Geschäftsjahres "
                "feiern wir unsere erfolgreiche Buchidee. Machen Sie mit! Es warten auf Sie sehr "
                "(23) Gewinne im Wert von vielen Tausend Euro. Mit Ihrer Kundennummer können Sie "
                "an einem Preisausschreiben teilnehmen. Senden Sie uns (24) das beigefügte "
                "Antwortschreiben zurück und bestellen Sie damit, ohne Risiko, das Buch des Monats. "
                "Sie erhalten dieses Buch mit (25) Versprechen, es nach zehn Tagen zurückgeben zu "
                "können, sollte es Ihnen nicht gefallen. Ohne irgendetwas zu zahlen! Behalten Sie "
                "das Buch, was wir (26) hoffen, zahlen Sie nur 50 Prozent des sonst üblichen Preises "
                "in einer Buchhandlung. Gleichzeitig nehmen Sie an einem Preisausschreiben (27). "
                "Bitte bedenken Sie: Sollte Ihre Kundennummer (28) den richtigen Zahlen sein, "
                "haben Sie die Chance, ein Auto, eine Reise und viele weitere Preise zu erhalten. "
                "Antworten Sie (29) noch diese Woche! Dann haben Sie in jedem Fall die Chance auf "
                "den Hauptgewinn, einen Mercedes der S-Klasse. Wenn Sie innerhalb der kommenden "
                "vier Wochen antworten, nehmen Sie immer (30) an unserer Gewinnverteilung teil, "
                "vorausgesetzt, Sie haben die richtige Kundennummer.\n\n"
                "Mit freundlichen Grüßen\nPetra Obermoser"
            ),
            "choices": [
                ["auf", "in", "über"], ["Mit", "Von", "Zwischen"],
                ["schöne", "schönen", "schönes"], ["einfach", "immer", "noch"],
                ["unsere", "unserem", "unseren"], ["natürlich", "schön", "viele"],
                ["mit", "teil", "zu"], ["unter", "neben", "vor"],
                ["bald", "bereits", "unbedingt"], ["noch", "schon", "schnell"],
            ],
        },
        "language2": {
            "key": "gkjmclidne",
            "passage": (
                "Sehr geehrte Frau Bauer,\n\n"
                "ich habe Ihre Anzeige in der Neuen Presse gelesen und bin an dem Filmprojekt "
                "sehr (31). Ich war schon (32) für einige Wochen im Ausland. Vor allem im Sommer "
                "habe ich während meines Studiums viele Sprachkurse besucht. Länger als ein halbes "
                "Jahr habe ich (33) einmal im Ausland gelebt, und zwar (34) zwei Jahren. Mein Chef "
                "machte mir damals das Angebot, acht Monate im Tochterunternehmen der Firma in "
                "Portugal zu (35), was ich dann auch getan habe.\n\n"
                "Am Anfang war es sehr schwer, weil ich niemanden kannte und alles sehr neu und "
                "(36) für mich war. Eigentlich wollte ich so schnell wie (37) wieder zurück. Aber "
                "dann habe ich nette Kollegen kennengelernt, die mir auch über die Kultur und das "
                "Leben in Portugal (38) haben.\n\n"
                "Ich glaube, dass meine Erfahrungen für viele andere Menschen, die auch im Ausland "
                "leben wollen, sehr interessant sein könnten, und ich (39) gerne auch vor der Kamera "
                "darüber erzählen. (40) Sie noch weitere Fragen an mich haben, können Sie mich gerne "
                "anrufen.\n\nMit freundlichen Grüßen\nKaroline Pointner"
            ),
            "bank": ["als", "anfangen", "arbeiten", "erzählt", "Falls", "informiert", "interessiert",
                     "möchten", "möglich", "nur", "öfter", "unbekannt", "vor", "würde", "zwischen"],
        },
    },
    17: {
        "language1": {
            # Q24 needs "lange Zeit" (A); Q28 needs "jemanden, von dem" (A).
            "key": "bbcabbcacb",
            "passage": (
                "Liebe Dominique,\n\n"
                "da ich dich telefonisch nicht erreiche, auch nicht per E-Mail, schreibe ich dir "
                "einen Brief. Es ist nämlich etwas ganz Besonderes (21): Stelle (22) vor, ich habe "
                "die Stelle bei der EU in Brüssel bekommen! Du weißt noch: Es gab ungefähr 300 "
                "Bewerber, und unter denen (23) die Besten ausgesucht. Ich hatte mich auf das "
                "Vorstellungsgespräch schon (24) Zeit vorher vorbereitet. Trotzdem, ohne meine "
                "Sprachkenntnisse und meine Auslandserfahrung (25) ich die Stelle sicher nicht "
                "bekommen. Aber ein bisschen Glück braucht man auch, (26) so etwas gelingt.\n\n"
                "Nun bitte ich dich (27) ein paar gute Tipps. Vielleicht kennst du auch jemanden, "
                "von (28) ich Informationen über das Leben in Belgien bekommen kann? Ich würde "
                "dich am liebsten kurz (29), um mit dir persönlich zu sprechen. Geht das vielleicht "
                "(30) zwei Wochen, zum Beispiel am übernächsten Wochenende? Bitte gib mir Bescheid.\n\n"
                "Herzliche Grüße\nKatie"
            ),
            "choices": [
                ["geschah", "geschehen", "geschieht"], ["dich", "dir", "du"],
                ["halten", "wären", "wurden"], ["lange", "langem", "langer"],
                ["habe", "hätte", "würde"], ["als", "damit", "ob"],
                ["für", "über", "um"], ["dem", "den", "denen"],
                ["getroffen", "treffe", "treffen"], ["bis", "in", "an"],
            ],
        },
        "language2": {
            # Q39 needs "Kosten dafür" (B), although the printed key lists M (wie).
            "key": "cijlhgdnba",
            "passage": (
                "Sehr geehrte Frau Campe,\n\n"
                "mein Deutschlehrer hat mich (31) informiert, dass Sie in St. Andreasburg "
                "Intensivkurse in Deutsch anbieten. Ich lerne (32) zwei Jahren Deutsch in "
                "Yverdon, einer kleinen Stadt in der Westschweiz. Es gefällt mir hier, aber ich "
                "lebe in einer französischsprachigen Region und auch meine Arbeitskollegen "
                "(33) nur Französisch oder Englisch mit mir. So habe ich einfach zu (34) "
                "Gelegenheit, Deutsch zu sprechen. Deshalb interessiere ich mich (35) für Ihre "
                "Intensivkurse. Die Oberpfalz (36) ich schon seit Langem einmal kennenlernen. "
                "Ich habe schon viel darüber gehört und gelesen, war aber selber noch nie dort.\n\n"
                "Bevor ich mich für einen Sprachkurs in St. Andreasburg entscheide, (37) ich noch "
                "einige Fragen. Bieten Sie auch Sprachkurse an, in denen man international "
                "anerkannte Diplome erwerben kann? (38) Studenten nehmen an einem Kurs teil? "
                "Kann man abends auch noch individuell mit dem Computer weiterlernen? Muss man "
                "für die Exkursionen extra bezahlen oder sind die Kosten (39) schon im Kursgeld "
                "enthalten? Für Ihre Antwort (40) meine Fragen bedanke ich mich vielmals.\n\n"
                "Mit freundlichen Grüßen\nNadia Grade"
            ),
            "bank": ["auf", "dafür", "darüber", "hätte", "kann", "können", "möchte", "sehr", "seit",
                     "sprechen", "vor", "wenig", "wie", "Wie viele", "wissen"],
        },
    },
    18: {
        "language1": {
            "key": "ccbabaacba",
            "passage": (
                "Liebe Catherine,\n\n"
                "ich hab's geschafft! Endlich habe ich einen Job bekommen. Wie versprochen möchte "
                "ich dir gleich (21) erzählen. Am Anfang (22) ich ziemlich enttäuscht, weil ich "
                "auf meine vielen Bewerbungsschreiben insgesamt (23) zwei Antworten bekommen "
                "habe. Aber zum Glück hat eine davon (24): Ich werde nun zwei Nachmittage in "
                "der Woche als Babysitterin (25) einer Familie arbeiten, die zwei Kinder hat. "
                "Sie sind drei und fünf Jahre alt und (26) sind sehr nett. Wir haben in der (27) "
                "Woche bereits vieles gemeinsam gemacht, sind in den Zoo und (28) Kindermuseum "
                "gegangen. (29) kann man eine Stadt gar nicht kennenlernen, und es macht mir "
                "viel Spaß!\n\n"
                "Für heute wünsche ich dir alles Gute. Schreibe mir bald, wie es dir (30).\n\n"
                "Liebe Grüße\nDeine Tanja"
            ),
            "choices": [
                ["dafür", "damit", "davon"], ["bin", "habe", "war"],
                ["doch", "nur", "schon"], ["gepasst", "passen", "passt"],
                ["an", "bei", "zu"], ["beide", "beiden", "beides"],
                ["ersten", "erster", "erstes"], ["im", "in", "ins"],
                ["Am besten", "Besser", "Gut"], ["geht", "geht's", "ging"],
            ],
        },
        "language2": {
            "key": "hibmdoeank",
            "passage": (
                "Ihre Anzeige in der Frankfurter Rundschau\n\n"
                "Sehr geehrte Frau Hermann,\n\n"
                "ich habe Ihre Anzeige in der Frankfurter Rundschau vom 5. Oktober gelesen und "
                "interessiere mich sehr für die 3-Zimmer-Wohnung. Zurzeit wohne ich noch in "
                "Krakau (Polen). Demnächst (31) ich aber aus beruflichen Gründen mit meinem "
                "Sohn (3 Jahre) (32) Frankfurt umziehen. Deshalb suche ich zum 1. November eine "
                "Wohnung, (33) möglichst zentral gelegen sein sollte. Ihre Wohnung (34) "
                "deshalb genau richtig für uns.\n\n"
                "Ich hätte jedoch noch einige Fragen zu Ihrer Anzeige: Ist die Wohnung auch "
                "für Kleinkinder (35)? Und gibt es in der näheren Umgebung einen Spielplatz, "
                "(36) mein Sohn spielen könnte? Außerdem würde ich (37) wissen, ob die Haltung "
                "von Haustieren in (38) Wohnung erlaubt ist. (39) es möglich ist, würden wir "
                "nämlich gerne unseren Hund mitbringen.\n\n"
                "Ich danke Ihnen (40) jetzt für Ihre Antwort und grüße Sie freundlich.\n\n"
                "Kasia Kloc"
            ),
            "bank": ["der", "die", "erst", "geeignet", "gerne", "hätte", "in", "muss",
                     "nach", "noch", "schon", "wann", "wäre", "Wenn", "wo"],
        },
    },
}

R2_PASSAGE_OVERRIDES.update(RECOVERED_R2_PASSAGES)
R2_QUESTIONS_OVERRIDES.update(RECOVERED_R2_QUESTIONS)
NOTICE_DATA.update(RECOVERED_NOTICES)
CLOZE_DATA.update(RECOVERED_CLOZE)
SCAN_WRITING.update({
    number: (data["summary"], data["points"], 0)
    for number, data in RECOVERED_WRITING.items()
})

CLEAN_PAPERS = {
    20: {
        "id": "marianne", "name": "Marianne", "resource": "standard", "first": 8,
        "keys": ["idbfh", "ccbaa", "badxeiklxg", "acaaababba", "hiabolmgef"],
        "writing": ("Marianne möchte zu Besuch kommen und bittet um Tipps für ihre Reise.", ["Ausflüge oder Unternehmungen", "Die beste Jahreszeit", "Geeignete Kleidung", "Vorbereitung auf die Reise"], 0, [19]),
        "speaking": [20, 21, 22, 23], "speakingTopic": "Gruppenreisen besprechen und eine Abschiedsfeier planen",
    },
    23: {
        "id": "maria", "name": "Maria", "resource": "maria", "first": 1,
        "keys": ["eagic", "bbbaa", "gjdxaixekb", "acbbcabbaa", "dglbominak"],
        "writing": ("Maria fragt nach deiner Schule und deiner Stadt.", ["Lieblingsfächer und Gründe", "Fortschritte beim Deutschlernen", "Einladung in deine Stadt", "Was du letztes Jahr gemacht hast"], 0, [12]),
        "speaking": [], "speakingTopic": "",
    },
    25: {
        "id": "barbara", "name": "Barbara", "resource": "barbara", "first": 7,
        "keys": ["ijagf", "ccaac", "jblifhexgx", "bbabbabacb", "dbeahkmjon"],
        "writing": ("Barbara heiratet und lädt dich zur Feier ein.", ["Wen du mitbringst", "Wie du anreist", "Wo du übernachten könntest", "Wie du helfen kannst"], 0, [18]),
        "speaking": [19, 20, 21, 22], "speakingTopic": "Gesundheit besprechen und den Geburtstag eines Kollegen planen",
    },
    26: {
        "id": "irmgard", "name": "Irmgard", "resource": "irmgard", "first": 7,
        "keys": ["bejfh", "cbacc", "hcgldxaebk", "cbbbcccbcb", "lfdenbgamk"],
        "writing": ("Irmgard Gärtner fragt, wie du weiter Deutsch lernen möchtest.", ["Wo du weiterlernst", "Pläne für das nächste Jahr", "Warum du Deutsch weiterlernen willst", "Wie du am liebsten lernst"], 0, [18]),
        "speaking": [19, 20, 21, 22], "speakingTopic": "Leben in einer Großstadt besprechen und eine gemeinsame Lerneinheit planen",
    },
    27: {
        "id": "laura", "name": "Laura", "resource": "laura", "first": 1,
        "keys": ["hfcjg", "accbb", "dlixfxecbj", "bcbaaababb", "jcelkoidmb"],
        "writing": ("Laura ist mit einer Musikgruppe unterwegs und schreibt über Freikarten und ein Treffen.", ["Deine Lieblingsmusik", "Tipps für deine Stadt", "Reaktion auf die Freikarten", "Ob ihr euch treffen könnt"], 0, [12]),
        "speaking": [20, 21, 22, 23], "speakingTopic": "Alleinleben besprechen und eine Gruppenaktivität planen",
    },
    28: {
        "id": "mara", "name": "Mara", "resource": "hungary", "first": 10,
        "keys": ["hfcjg", "accbb", "dlixfxecbj", "bcbaaababb", "jcelkoidmb"],
        "writing": ("Zwei Aufgaben: Antworte Mara und schreibe eine kurze Konzerteinladung.", ["Hotel und Treffpunkt", "Maras neuer Freund", "Grund für deine späte Antwort", "Eine Konzerteinladung an einen Freund"], 0, [22, 23]),
        "speaking": [24, 25, 26, 27, 28, 29], "speakingTopic": "Kontakt aufnehmen, eine Meinung austauschen und eine Aufgabe gemeinsam lösen",
        "writingMinutes": 60,
    },
    29: {
        "id": "marc", "name": "Marc", "resource": "marc", "first": 1,
        "keys": ["fbgcd", "bbcbb", "djxkflehxc", "abbbbbcaca", "ghdobeniml"],
        "writing": ("Marc berichtet von seinem Geburtstag und einer Motorradidee.", ["Wie du Geburtstag feierst", "Deine Meinung zu seiner Motorradidee", "Was du mit einer Million Euro machen würdest", "Ein Geburtstagsgruß"], 0, [12]),
        "speaking": [20, 21, 22, 23], "speakingTopic": "Reisen besprechen und eine Gruppenaufgabe planen",
    },
    30: {
        "id": "michaela", "name": "Michaela", "resource": "michaela", "first": 7,
        "keys": ["hgiae", "acbcb", "iaxfjhcedg", "cccabaaacb", "bjdhiefgkn"],
        "writing": ("Michaela schreibt aus Sydney über ihr Studium und eine mögliche Hochzeit.", ["Reaktion auf ihre Neuigkeiten", "Deine Englischkenntnisse", "Ob du sie besuchen kannst", "Eine Frage zu ihrem Studium"], 0, [18]),
        "speaking": [19, 20, 21, 22], "speakingTopic": "Familie besprechen und Kinderbetreuung für ein Wochenende planen",
    },
}

# Checked against the printed a–o banks, including the rows at the top of the
# scanned booklets. The printed crop remains available beside the answer form.
CLEAN_WORD_BANKS = {
    "standard": ["BESONDERS", "DA", "DAFÜR", "DAMALS", "DAMIT", "DANKBAR", "DESHALB", "FÜR", "GERNE", "KÖNNTEN", "MIT", "MÜSSTEN", "SCHLIESSLICH", "WANN", "WENN"],
    "maria": ["DAMIT", "DENEN", "DENN", "DESHALB", "DIE", "GANZ", "IM", "MUSS", "OB", "ODER", "UM", "VIEL", "WÄHREND", "WAS", "WÜRDE"],
    "barbara": ["ALS", "BESONDERS", "DA", "DARÜBER", "DASS", "DAZU", "DENN", "DOCH", "IMMER", "MEINTE", "OB", "SEHR", "UM", "WENIGSTENS", "WOLLTE"],
    "irmgard": ["AUSSERDEM", "DASS", "DENN", "DESHALB", "HÄTTE", "IHREN", "MIR", "MIT", "MÜSSTE", "SEINEN", "ÜBER", "VOM", "WÄRE", "WANN", "WENN"],
    "laura": ["ALS", "BALD", "BEIDE", "DARUM", "DIE", "DURFTE", "ERST", "HÄTTE", "KENNT", "MUSSTE", "SCHON", "WÄRE", "WENN", "WISST", "ÜBERHAUPT"],
    "hungary": ["ALS", "BALD", "BEIDE", "DARUM", "DIE", "DURFTE", "ERST", "HÄTTE", "KENNT", "MUSSTE", "SCHON", "WÄRE", "WENN", "WISST", "ÜBERHAUPT"],
    "marc": ["DEINE", "DER", "DIE", "EINIGE", "GANZ", "HÄTTE", "IHRE", "MIT", "MÖCHTE", "VIEL", "VON", "WANN", "WÄRE", "WEIL", "WEITERE"],
    "michaela": ["AUCH", "DARAN", "DASS", "FALLS", "HABE", "MÖGLICH", "NACH", "SEIT", "SICHER", "UNS", "UNTER", "WEIL", "WEIT", "WERDE", "WOLLTE"],
}


def pages_for(number: int) -> dict[int, str]:
    source = ROOT / MANIFEST[number - 1]["text"]
    raw = source.read_text(encoding="utf-8")
    return {
        int(page): content
        for page, content in re.findall(
            r"===== PAGE (\d+) =====\n(.*?)(?=\n===== PAGE|\Z)", raw, re.S
        )
    }


def tidy(text: str, *, keep_paragraphs: bool = True) -> str:
    """Join OCR line wraps, optionally flattening layout blocks in short texts."""
    text = text.split("ABDELLAH FARHAN", 1)[0]
    text = re.sub(r"(?m)^\s*(?:Mit CamScanner.*|\d{1,3}|[.]|[A-Z0-9=<>]{4,})\s*$", "", text)
    paragraphs = []
    for block in re.split(r"\n\s*\n", text):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        joined = " ".join(lines)
        joined = re.sub(r"\s+", " ", joined)
        joined = re.sub(r"\s+([,.!?;:])", r"\1", joined)
        joined = re.sub(r"^\s*[.:;–-]+\s*", "", joined)
        if joined:
            paragraphs.append(joined)
    return ("\n\n" if keep_paragraphs else " ").join(paragraphs).strip()


def reading1_texts(number: int, pages: dict[int, str], prior: dict[int, dict]) -> list[str]:
    copies = {8: 2, 9: 7, 12: 1, 13: 4, 19: 14}
    if number in copies:
        return copy.deepcopy(prior[copies[number]]["sections"]["reading1"]["texts"])
    if all((number, item) in R1_TEXT_OVERRIDES for item in range(1, 6)):
        return [R1_TEXT_OVERRIDES[(number, item)] for item in range(1, 6)]
    raw = pages[2].split("ABDELLAH FARHAN", 1)[0]
    if number in UNNUMBERED_STARTS:
        positions = [raw.find(marker) for marker in UNNUMBERED_STARTS[number]]
        assert all(pos >= 0 for pos in positions) and positions == sorted(positions), (number, positions)
        texts = [tidy(raw[start:end], keep_paragraphs=False) for start, end in zip(positions, positions[1:] + [len(raw)])]
    else:
        matches = list(re.finditer(r"(?m)^\s*([1-5])\s*\.\s+", raw))
        assert [int(match.group(1)) for match in matches] == [1, 2, 3, 4, 5], (number, [m.group(1) for m in matches])
        texts = [tidy(raw[match.end():matches[index + 1].start() if index < 4 else len(raw)], keep_paragraphs=False)
                 for index, match in enumerate(matches)]
    for item in range(1, 6):
        if (number, item) in R1_TEXT_OVERRIDES:
            texts[item - 1] = R1_TEXT_OVERRIDES[(number, item)]
    assert len(texts) == 5 and all(len(text) >= 120 for text in texts), (number, [len(t) for t in texts])
    return texts


def reading2_text(number: int, pages: dict[int, str]) -> str:
    if number in R2_PASSAGE_OVERRIDES:
        return R2_PASSAGE_OVERRIDES[number]
    raw = pages[3].split("ABDELLAH FARHAN", 1)[0]
    marker = "Auf dem Antwortbogen."
    assert marker in raw, number
    raw = raw.split(marker, 1)[1]
    raw = re.sub(r"^\s*\|\s*Leben\s*", "", raw)
    passage = tidy(raw)
    assert len(passage) >= 1500, (number, len(passage))
    return passage


def reading2_questions(number: int, pages: dict[int, str], key: str) -> list[dict]:
    if number in R2_QUESTIONS_OVERRIDES:
        return [
            {"number": qnum, "prompt": prompt, "choices": choices, "answer": answer}
            for qnum, ((prompt, choices), answer) in enumerate(
                zip(R2_QUESTIONS_OVERRIDES[number], key, strict=True), start=6
            )
        ]
    raw = pages[4].split("ABDELLAH FARHAN", 1)[0]
    markers = list(re.finditer(r"(?m)^\s*(6|7|8|9|10)\s*\.\s*", raw))
    assert [int(marker.group(1)) for marker in markers] == [6, 7, 8, 9, 10], number
    questions = []
    for index, match in enumerate(markers):
        qnum = int(match.group(1))
        chunk = raw[match.end():markers[index + 1].start() if index < 4 else len(raw)]
        lines = [tidy(line) for line in chunk.splitlines() if line.strip()]
        lines = [line for line in lines if len(line) > 2 and not line.isdigit()]
        fix = R2_QUESTION_FIXES.get((number, qnum), {})
        if "skip" in fix:
            lines = [line for line in lines if line != fix["skip"]]
        assert len(lines) == 4, (number, qnum, lines)
        question = {
            "number": qnum,
            "prompt": fix.get("prompt", lines[0]),
            "choices": [fix.get(letter, lines[i + 1]) for i, letter in enumerate("abc")],
            "answer": key[index],
        }
        questions.append(question)
    return questions


def section_base(part_id: str) -> dict:
    for pid, title, first, last, weight, pace in PARTS:
        if pid == part_id:
            return {
                "id": pid, "title": title, "first": first, "last": last,
                "weight": weight, "pace": pace,
            }
    raise KeyError(part_id)


def scan_section(number: int, part_id: str, pages: dict[int, str], prior: dict[int, dict]) -> dict:
    section = section_base(part_id)
    r1, r2 = SCAN_KEYS[number]
    if part_id == "reading1" and r1 and number != 16:
        section.update({
            "mode": "headlines", "headlines": HEADLINES[number],
            "texts": reading1_texts(number, pages, prior),
            "questions": [{"number": index + 1, "answer": answer} for index, answer in enumerate(r1)],
        })
    elif part_id == "reading2" and r2:
        if number in {11, 15, 24}:
            original = {11: 10, 15: 12, 24: 21}[number]
            copied = copy.deepcopy(prior[original]["sections"]["reading2"])
            section.update({field: copied[field] for field in ["mode", "passage", "questions"]})
        else:
            section.update({
                "mode": "multiple", "passage": reading2_text(number, pages),
                "questions": reading2_questions(number, pages, r2),
            })
    elif part_id == "reading3" and number in NOTICE_DATA:
        data = NOTICE_DATA[number]
        section.update({
            "mode": "notices", "situations": data["situations"], "notices": data["notices"],
            "questions": [{"number": index + 11, "answer": answer}
                          for index, answer in enumerate(data["key"])],
        })
    elif part_id in {"language1", "language2"} and number in CLOZE_DATA:
        data = CLOZE_DATA[number][part_id]
        section.update({
            "mode": "cloze", "passage": data["passage"],
            "questions": [
                {
                    "number": section["first"] + index,
                    "answer": answer,
                    **({"disabled": data["disabled"][section["first"] + index]}
                       if section["first"] + index in data.get("disabled", {}) else {}),
                }
                for index, answer in enumerate(data["key"])
            ],
        })
        if part_id == "language1":
            section["choices"] = data["choices"]
        else:
            section["bank"] = data["bank"]
    else:
        reasons = {
            "reading1": "This source page contains unrelated or incomplete text.",
            "reading2": "The passage or question page is missing or too damaged for fair scoring.",
            "reading3": "Marked or unclear notices cannot be reproduced reliably.",
            "language1": "The scan options or key cannot be verified for the whole part.",
            "language2": "The scan options or key cannot be verified for the whole part.",
        }
        section.update({"mode": "unavailable", "reason": reasons[part_id], "questions": []})
    return section


def writing_section(number: int) -> dict:
    if number not in SCAN_WRITING:
        return {"id": "writing", "title": "Writing", "mode": "unavailable",
                "reason": "The scan hides part of the four-point writing prompt."}
    situation, points, minimum = SCAN_WRITING[number]
    task = {"id": "email", "label": "Your reply", "situation": situation,
            "points": points, "minWords": minimum}
    task["incoming"] = (
        RECOVERED_WRITING[number]["incoming"]
        if number in RECOVERED_WRITING else SCAN_INCOMING[number]
    )
    return {
        "id": "writing", "title": "Writing", "mode": "writing", "minutes": 30,
        "tasks": [task], "maxPoints": 45,
        "note": "The incoming message and all four requested points are on this page.",
    }


def build_scanned(prior: dict[int, dict]) -> list[dict]:
    papers = []
    for number, name in SCAN_NAMES.items():
        pages = pages_for(number)
        sections = {part_id: scan_section(number, part_id, pages, prior)
                    for part_id, *_ in PARTS}
        sections["listening"] = {
            "id": "listening", "title": "Listening", "mode": "unavailable",
            "reason": "No matching, verified recording is available.",
        }
        sections["writing"] = writing_section(number)
        sections["oralPrep"] = {
            "id": "oralPrep", "title": "Speaking preparation", "mode": "unavailable",
            "reason": "The source has no reliable speaking task cards.",
        }
        sections["speaking"] = {
            "id": "speaking", "title": "Speaking", "mode": "unavailable",
            "reason": "The source has no reliable speaking task cards.",
        }
        paper = {
            "id": "alex-cora" if number == 19 else name.lower(), "number": number, "name": name,
            "source": MANIFEST[number - 1]["source"], "sourceKind": "Transcribed scan",
            "detail": "Marked scan pages were transcribed as neutral tasks; only verified parts are enabled.",
            "sections": sections,
            **({"repeats": SCAN_REPEATS[number]} if number in SCAN_REPEATS else {}),
        }
        prior[number] = paper
        papers.append(paper)
    return papers


def image_path(resource: str, page: int) -> str:
    path = STUDY / f"resources/pages/{resource}-p{page:02d}.webp"
    assert path.is_file() and path.stat().st_size > 1000, path
    return f"resources/pages/{resource}-p{page:02d}.webp"


def card_path(resource: str, name: str) -> str:
    path = STUDY / f"resources/cards/{resource}-{name}.webp"
    assert path.is_file() and path.stat().st_size > 1000, path
    return f"resources/cards/{resource}-{name}.webp"


def build_clean() -> list[dict]:
    papers = []
    for number, data in CLEAN_PAPERS.items():
        sections = {}
        for index, (part_id, _title, first, last, _weight, _pace) in enumerate(PARTS):
            section = section_base(part_id)
            key = data["keys"][index]
            assert len(key) == last - first + 1, (number, part_id, key)
            resource = data["resource"]
            questions = [{"number": qnum, "answer": answer}
                         for qnum, answer in zip(range(first, last + 1), key)]
            if part_id == "reading1":
                section.update({
                    "mode": "headlineCards",
                    "headlinesImage": card_path(resource, "headlines"),
                    "questions": [{**question, "card": card_path(resource, f"r1-q{question['number']:02d}")}
                                  for question in questions],
                })
            elif part_id == "reading2":
                section.update({
                    "mode": "multipleCards",
                    "passageImage": card_path(resource, "r2-passage"),
                    "questions": [{**question, "card": card_path(resource, f"r2-q{question['number']:02d}")}
                                  for question in questions],
                })
            elif part_id == "reading3":
                section.update({
                    "mode": "noticeCards",
                    "noticeImage": card_path(resource, "notices"),
                    "questions": [{**question, "card": card_path(resource, f"r3-q{question['number']:02d}")}
                                  for question in questions],
                })
                if resource == "maria":
                    section["contextNote"] = (
                        "*) Ein Camp ist ein Platz, wo junge Leute für einige Zeit zusammen sind, um gemeinsam etwas Interessantes zu erleben."
                    )
            elif part_id == "language1":
                section.update({
                    "mode": "grammarCards", "letterImage": card_path(resource, "l1-letter"),
                    "questions": [{**question, "card": card_path(resource, f"l1-q{question['number']:02d}")}
                                  for question in questions],
                })
            else:
                section.update({
                    "mode": "wordBankCards", "letterImage": card_path(resource, "l2-letter"),
                    "bankImage": card_path(resource, "l2-bank"),
                    "bank": CLEAN_WORD_BANKS[resource], "questions": questions,
                })
            sections[part_id] = section
        sections["listening"] = {
            "id": "listening", "title": "Listening", "mode": "unavailable",
            "reason": "A matching recording has not been verified for this test.",
        }
        situation, points, minimum, write_pages = data["writing"]
        if number == 28:
            tasks = [
                {"id": "letter", "label": "Task 1 · letter to Mara", "situation": situation,
                 "points": ["Hotel", "Treffpunkt", "Maras neuer Freund", "Grund für deine späte Antwort"],
                 "incoming": CLEAN_INCOMING[number], "minWords": 100},
                {"id": "shortEmail", "label": "Task 2 · concert email",
                 "situation": "Suggest a concert to a friend and explain why you want to go.",
                 "promptText": MARA_SECOND_TASK,
                 "points": ["Welches Konzert ihr besuchen möchtet", "Warum du dieses Konzert vorschlägst"],
                 "minWords": 60},
            ]
        else:
            tasks = [{"id": "email", "label": "Your reply", "situation": situation,
                      "points": points, "incoming": CLEAN_INCOMING[number], "minWords": minimum}]
        sections["writing"] = {
            "id": "writing", "title": "Writing", "mode": "writing",
            "minutes": data.get("writingMinutes", 30), "tasks": tasks,
            "images": [image_path(data["resource"], page) for page in write_pages],
            "maxPoints": 75 if number == 28 else 45,
            "note": "The incoming message and requested points are on this page. The original page is available below for reference.",
        }
        speaking_pages = [image_path(data["resource"], page) for page in data["speaking"]]
        if speaking_pages:
            for part_id, minutes in [("oralPrep", 20), ("speaking", 15)]:
                sections[part_id] = {
                    "id": part_id, "title": "Speaking preparation" if part_id == "oralPrep" else "Speaking",
                    "mode": "speaking", "minutes": minutes, "images": speaking_pages,
                    "topic": data["speakingTopic"],
                }
        else:
            for part_id, title in [("oralPrep", "Speaking preparation"), ("speaking", "Speaking")]:
                sections[part_id] = {
                    "id": part_id, "title": title, "mode": "unavailable",
                    "reason": "Speaking task cards are absent from this excerpt.",
                }
        papers.append({
            "id": data["id"], "number": number, "name": data["name"],
            "source": MANIFEST[number - 1]["source"], "sourceKind": "Clean booklet",
            "detail": "Unmarked question cards and answer controls are together on the page; no PDF opens.",
            "sections": sections,
            **({"repeats": "Laura: questions 1–40 are the same; the writing tasks differ."} if number == 28 else {}),
        })
    return papers


def validate(papers: list[dict]) -> None:
    assert len(papers) == 29 and [paper["number"] for paper in papers] == [*range(1, 22), *range(23, 31)]
    ids = [paper["id"] for paper in papers]
    assert len(ids) == len(set(ids))
    for paper in papers:
        sections = paper["sections"]
        assert list(sections) == [part[0] for part in PARTS] + ["listening", "writing", "oralPrep", "speaking"]
        enabled_parts = 0
        for part_id, _title, first, last, _weight, _pace in PARTS:
            section = sections[part_id]
            if section["mode"] == "unavailable":
                assert not section["questions"]
                continue
            enabled_parts += 1
            questions = section["questions"]
            assert [q["number"] for q in questions] == list(range(first, last + 1)), (paper["number"], part_id)
            assert all(q["answer"] in ("abc" if part_id in {"reading2", "language1"} else "abcdefghij" if part_id == "reading1" else "abcdefghijklx" if part_id == "reading3" else "abcdefghijklmno") for q in questions)
            if section["mode"] == "headlines":
                assert len(section["headlines"]) == 10 and len(section["texts"]) == 5
            elif section["mode"] == "multiple":
                assert len(section["passage"]) >= 1500
                assert all(len(q["choices"]) == 3 for q in questions)
            elif section["mode"] == "notices":
                assert len(section["situations"]) == 10 and len(section["notices"]) == 12
            elif section["mode"] == "cloze":
                assert all(f"({q['number']})" in section["passage"] for q in questions)
                assert len(section.get("choices", section.get("bank", []))) in {10, 15}
            elif section["mode"] == "headlineCards":
                assert section["headlinesImage"]
                assert all(q["card"] for q in questions)
            elif section["mode"] == "multipleCards":
                assert section["passageImage"]
                assert all(q["card"] for q in questions)
            elif section["mode"] == "noticeCards":
                assert section["noticeImage"]
                assert all(q["card"] for q in questions)
            elif section["mode"] == "grammarCards":
                assert section["letterImage"]
                assert all(q["card"] for q in questions)
            elif section["mode"] == "wordBankCards":
                assert section["letterImage"] and section["bankImage"]
                assert len(section["bank"]) == 15 and len(set(section["bank"])) == 15
            else:
                raise AssertionError((paper["number"], part_id, section["mode"]))
        assert enabled_parts >= 1, paper["number"]
        assert sections["listening"]["mode"] == "unavailable"
    assert sum(1 for p in papers if all(p["sections"][part[0]]["mode"] != "unavailable" and all(not q.get("disabled") for q in p["sections"][part[0]]["questions"]) for part in PARTS)) == 10


def main() -> None:
    prior: dict[int, dict] = {}
    papers = build_scanned(prior) + build_clean()
    replacements = json.loads((STUDY / "data/section_replacements.json").read_text(encoding="utf-8"))
    by_id = {paper["id"]: paper for paper in papers}
    for replacement in replacements:
        by_id[replacement["testId"]]["sections"][replacement["sectionId"]] = replacement["section"]
    papers.sort(key=lambda paper: paper["number"])
    validate(papers)
    enabled = sum(1 for paper in papers for part_id, *_ in PARTS if paper["sections"][part_id]["mode"] != "unavailable")
    questions = sum(1 for paper in papers for part_id, *_ in PARTS for question in paper["sections"][part_id]["questions"] if not question.get("disabled"))
    complete = [paper for paper in papers if all(
        paper["sections"][part_id]["mode"] != "unavailable"
        and all(not question.get("disabled") for question in paper["sections"][part_id]["questions"])
        for part_id, *_ in PARTS
    )]
    signatures = {
        tuple(question["answer"] for part_id, *_ in PARTS
              for question in paper["sections"][part_id]["questions"])
        for paper in complete
    }
    payload = {
        "inventory": {
            "numberedSets": len(MANIFEST), "sourcePdfs": len(MANIFEST) + 15,
            "siteReferencePdfs": 1, "profiles": len(papers),
            "fullWrittenProfiles": len(complete), "fullAudioSimulations": 0,
            "uniqueFullWrittenSets": len(signatures), "scoredParts": enabled,
            "enabledObjectiveItems": questions,
            "excludedNumberedSets": sorted(set(range(1, len(MANIFEST) + 1)) - {paper["number"] for paper in papers}),
        },
        "papers": papers,
    }
    output = STUDY / "data/typed_papers.js"
    output.write_text("window.TELC_TYPED_PAPERS = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"Wrote {output.relative_to(ROOT)}: {len(papers)} paper profiles, {enabled} scored parts, {questions} enabled objective items")


if __name__ == "__main__":
    main()
