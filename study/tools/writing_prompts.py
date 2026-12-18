"""Reviewed incoming messages for the writing tasks.

Page numbers are PDF pages in the numbered set, except Mara's second task,
which comes from the complete Hungary booklet. Obvious OCR and source typos
are normalized; the facts and requests are kept.
"""

SCAN_INCOMING = {
    # Set 1, page 12
    1: """Liebe(r) ...,

ich habe eine tolle Überraschung. Stell dir vor, was mir mein Onkel angeboten hat. Er rief mich am Samstag an. Er hat ein großes Ferienhaus im Schwarzwald. Das Haus kann ich für die Ferien kostenlos haben. Ich kann auch Freunde mitbringen! Wäre das nichts für uns? Wir könnten uns alle dort treffen: du, deine Eltern und Freunde und ich mit meiner Familie und meinen Freunden. Ich würde mich wahnsinnig freuen, wenn das klappen würde. Bitte schreibe mir so schnell du kannst, damit wir alles planen können. Urlaub im Schwarzwald, das wird traumhaft schön!

Herzliche Grüße
Petra""",
    # Set 2, page 12. The printed handout has a typo in the word before "von VIA".
    2: """Liebe(r) ...,

wie geht es denn so mit dem Deutschlernen? Kommst du gut voran, und was machst du im Moment so? Stell dir vor, ich habe die neue Stelle bei der Zeitschrift VIA bekommen! Ich arbeite jetzt als Journalistin, und das war ja immer mein Traumberuf!

VIA wird vor allem von jüngeren Leuten gelesen. Deshalb schreiben wir viel über Berufe und Ausbildungen und auch über Freizeit und Sport. Für die nächsten Hefte von VIA planen wir jetzt eine neue Serie über Berufswünsche. Was ist eigentlich dein Traumberuf? Wenn du möchtest, schicke ich dir gerne einmal eine Ausgabe von VIA, damit du siehst, was ich so mache.

Ich freue mich schon auf deine Antwort.

Herzliche Grüße
Eva""",
    # Set 3, page 13
    3: """Liebe(r) ...,

wir haben lange nichts mehr voneinander gehört. Ich hoffe, es geht dir gut. Gibt es bei dir Neuigkeiten? Ich bin nun schon seit zwei Monaten in Würzburg, und mein neuer Job gefällt mir sehr gut. In der Firma fühle ich mich wohl, mit meinen Kollegen verstehe ich mich prima und die Arbeit macht mir großen Spaß.

Allerdings habe ich ein Problem: Außer meinen Kollegen kenne ich hier in der Stadt noch niemanden. In meiner Freizeit bin ich oft allein und weiß nicht, was ich machen soll. Wie könnte ich neue Leute kennenlernen? Hast du vielleicht einen Tipp für mich?

Würzburg ist wirklich eine schöne Stadt mit vielen Sehenswürdigkeiten. Hast du Lust, mich mal an einem Wochenende zu besuchen? Ich würde mich sehr freuen.

Viele Grüße
Sophie""",
    # Set 4, page 12
    4: """Liebe(r) ...,

ich hoffe, dir geht es gut. Stell dir vor, bei mir gibt es Neuigkeiten. Du weißt doch, dass wir schon lange von einem Garten geträumt haben. Jetzt haben wir endlich einen am Stadtrand gefunden. Da er sehr groß ist, wollte ich dich fragen, ob du nicht Lust hast, den Garten mit uns zu teilen.

Die Miete ist gar nicht so hoch. Du könntest dort Salat und Gemüse anpflanzen, natürlich auch Blumen, ganz wie du willst. Es gibt auch Obstbäume und eine große Wiese, auf die man sich einfach hinlegen kann. Wir könnten im Garten auch grillen. Was denkst du? Wäre das nicht toll?

Antworte mir bald.

Alles Liebe
Deine Nadja""",
    # Set 5, page 12
    5: """Liebe(r) ...,

entschuldige, dass ich dir so lange nicht mehr geschrieben habe. Mein älterer Bruder, der schon lange im Ausland lebt, ist jetzt für zwei Monate bei uns. Wir unternehmen einiges zusammen, zum Beispiel gehen wir nachmittags ins Schwimmbad oder abends ins Kino.

Wir verstehen uns eigentlich ganz gut, aber dennoch habe ich ein Problem mit ihm: Wenn es im Fernsehen Sportsendungen gibt, dann bekomme ich ihn nicht mehr weg vom Fernseher! Er sitzt dann stundenlang da und sieht fern, ganz egal, wie schön das Wetter draußen ist. Was soll ich bloß tun? Überhaupt nichts sagen oder soll ich deswegen mit ihm streiten? Er fährt bald wieder weg und ich möchte doch mit ihm zusammen sein. Was würdest du machen?

Hast du vielleicht ein paar Tipps oder Ratschläge für mich?

Herzliche Grüße
Nicole""",
    # Set 6, page 12
    6: """Liebe(r) ...,

heute habe ich Zeit, dir ein paar Zeilen zu schreiben. Der Urlaub war so schön, aber seit ich zurück bin, habe ich im Büro sehr viel Arbeit. Bestimmt brauche ich schon bald wieder Urlaub!

Während ich weg war, hat sich hier einiges geändert: Es gibt einen neuen Kollegen, er heißt Roberto. Die größte Veränderung ist, dass er mit mir in meinem Büro arbeitet. Ich habe endlich jemanden, mit dem ich mich zwischendurch ein bisschen unterhalten kann! Roberto ist aus Spanien hierher gezogen. Er kennt noch niemanden hier, außer mir natürlich, und ist meistens allein. Denkst du, dass ich ihn und ein paar andere Arbeitskollegen einmal einladen sollte? Was würdest du tun?

Melde dich doch bald einmal bei mir!

Viele Grüße
Andreas""",
    # Set 7, page 12
    7: """Liebe(r) ...,

wie geht es dir? Hattest du ein schönes Wochenende? Hier hat es die ganze Zeit geregnet, deshalb bin ich zu Hause geblieben.

Du hattest vorgeschlagen, dass wir im Sommer zusammen verreisen könnten. Die Idee finde ich super! An welches Reiseziel denkst du? Ich bin gerne am Meer, mag aber auch Städtereisen. Wichtig ist für mich nur, dass ich auch ein bisschen Sport machen kann. Die Reise sollte aber nicht zu viel kosten, denn ich habe vor Kurzem schon viel für eine Autoreparatur bezahlen müssen. Was meinst du: Wie können wir günstig Urlaub machen? Es muss ja kein Luxushotel sein.

Schreib mir bald, dann können wir anfangen zu planen.

Viele Grüße
Annika""",
    # Set 8, page 12
    8: """Liebe(r) ...,

endlich habe ich die Deutschprüfung hinter mir. Ich glaube, es ist gut gelaufen. Jetzt soll ich für unseren Kurs eine Party organisieren. Du hast doch kürzlich erzählt, dass du für euren Kurs auch ein Abschlussfest organisiert hast. Sicher kannst du mir ein paar Tipps geben. Ich habe mir gedacht, wir könnten vielleicht in einem Restaurant feiern. Da kann jeder essen und trinken, was er will. Was meinst du? Essen zu kochen ist doch ziemlich viel Arbeit. Und natürlich brauchen wir Musik. Welche Musik ist am besten geeignet? Was schlägst du vor?

Melde dich bald. Ich freue mich schon auf deine Antwort.

Liebe Grüße
Iris""",
    # Set 10, page 12
    10: """Liebe(r) ...,

du hast schon so lange nicht mehr geschrieben. Wie geht es dir? Heute habe ich eine Bitte. Vielleicht kannst du uns helfen?

Eine 16-jährige Schülerin aus deinem Land wird uns besuchen und zwei Wochen bei uns in Goldbach bleiben. Natürlich möchten wir, dass sie sich wohlfühlt. Dein Land kennen wir nur von deinen Erzählungen, denn wir waren selbst noch nicht da. Bitte gib uns ein paar Informationen, zum Beispiel über typische Gewohnheiten oder typisches Essen. Was können wir tun und wie können wir uns vorbereiten?

Wir freuen uns schon auf deine Antwort. Schon einmal vielen Dank und liebe Grüße
Caroline""",
    # Set 11, page 12
    11: """Liebe(r) ...,

wie geht es dir und deiner Familie? Bei mir läuft alles prima. Endlich habe ich eine neue Arbeitsstelle. Ich habe nur ein kleines Problem: Es ist ein bisschen zu weit, um zu Fuß zu gehen. Und der Bus fährt nur alle 30 Minuten. Früher bin ich meist mit dem Fahrrad gefahren, aber hier gibt es keine Fahrradwege. Da ist ja auch noch mein Daniel, den ich morgens in den Kindergarten bringen muss. Der liegt zum Glück gleich neben meiner neuen Firma. Wie kommst du denn zur Arbeit oder zum Deutschkurs?

Wollen wir uns nicht mal wieder treffen und alle zusammen etwas unternehmen? Ich würde mich freuen.

Liebe Grüße
Vera""",
    # Set 12, page 12
    12: """Liebe(r) ...,

entschuldige, dass ich mich erst jetzt wieder melde. Ich weiß, wir hatten ausgemacht, uns öfter zu schreiben. Aber es war so viel los in letzter Zeit. Ich habe eine Neuigkeit für dich: Meine kleine Schwester Janine heiratet im Oktober, und ich habe ihr versprochen, schon mal allen Freunden zu schreiben und Bescheid zu sagen. Die offizielle Einladung bekommst du natürlich noch von ihr direkt. Eddi, ihr zukünftiger Mann, ist echt nett, und wir mögen ihn alle sehr. Er ist Koch und arbeitet hier in einem Hotel.

Wir planen jetzt alles. Gib mir deshalb möglichst bald Bescheid, ob du kommst und mit wem.

Herzliche Grüße
Jennifer""",
    # Set 13, page 8
    13: """Liebe(r) ...,

es tut mir wirklich leid, dass ich dir schon so lange nicht geschrieben habe. Bei mir ist im letzten Monat ziemlich viel los gewesen. Vor drei Wochen bin ich in eine neue Wohnung gezogen, weil die alte für mich zu klein war. Mittlerweile habe ich mich schon sehr schön eingerichtet, mit ein paar neuen Möbeln. Ich fühle mich wirklich wohl! Hast du nicht Lust, im Sommer zu mir zu Besuch zu kommen?

In meiner neuen Wohnung habe ich jetzt auch ein kleines Arbeitszimmer für meine ganzen Bücher und den Schreibtisch mit dem Computer. Wie ist das bei dir? Machst du eigentlich viel am Computer?

Lass doch mal wieder etwas von dir hören!

Liebe Grüße und bis bald
Andreas""",
    # Set 14, page 12
    14: """Liebe(r) ...,

nach unserem schönen gemeinsamen Erlebnis letztes Jahr möchte ich auch dieses Jahr wieder einen Ausflug für uns alle organisieren. Ich hoffe sehr, dass ihr Zeit habt und mitkommen könnt. Ich freue mich schon jetzt, euch alle bald wiederzusehen! Das Dumme ist nur, dass ich mir vor drei Wochen beim Basketball das Bein gebrochen habe und noch nicht so gut zu Fuß bin. Deshalb habe ich einen gemütlichen Ausflug mit Bus und Schiff geplant. Hoffentlich ist dann auch das Wetter gut für die Schiffsfahrt! Wohin es geht, möchte ich euch aber noch nicht verraten. Das soll eine Überraschung werden.

Termin: übernächster Samstag.
Zeit und Treffpunkt: 9:30 Uhr bei mir.

Bitte schreibt mir, ob ihr beim Ausflug dabei sein könnt!

Thomas""",
    # Set 15, page 12
    15: """Liebe(r) ...,

wie geht es dir? Du hast mir schon so lange nicht mehr geschrieben, dass ich mir Sorgen mache. Hoffentlich ist bei euch alles in Ordnung. Es wird wirklich Zeit, dass wir uns wiedersehen.

Anfang des Jahres habe ich meinen Arbeitsplatz gewechselt. Meine neue Stelle ist sehr interessant, aber auch anstrengend. Ich bin nun beruflich sehr viel unterwegs. Demnächst muss ich auch in eure Gegend reisen. Dann könnten wir uns doch einmal am Abend treffen und gemeinsam etwas unternehmen. Wie findest du meine Idee? Ich würde auch sehr gerne deine Familie kennenlernen.

Bitte antworte mir bald!

Herzliche Grüße
Deine Tamara""",
    # Set 16, page 12
    16: """Liebe(r) ...,

ich sende dir ganz viele Grüße aus Rom! Du weißt ja, wie sehr mir diese Stadt gefällt. Ich bin hier von morgens bis abends nur unterwegs. Diese Museen, Parks, Plätze und natürlich das Essen, wunderbar! Gestern Abend war ich in einem Rockkonzert. Ich fand die Musik ganz toll und die Stimmung war super.

Leider ist mein Urlaub schon fast vorbei und in drei Tagen muss ich wieder zurück nach Deutschland. Welche Stadt ist eigentlich deine Lieblingsstadt? Hast du schon Pläne für deinen nächsten Urlaub? Vielleicht können wir uns ja mal wieder treffen.

Herzliche Grüße
Jan""",
    # Set 17, page 12
    17: """Liebe(r) ...,

ich sende dir sonnige Grüße von der wunderschönen Insel Malta. Katja, die Kinder und ich sind ganz glücklich! Strand, Kultur, Sport, all das ist hier möglich. Gestern haben wir uns sogar ein Auto gemietet und einen Ausflug gemacht. Auch für mein Hobby, das Fotografieren, habe ich sehr viel Zeit. Ich habe schon ganz viele Fotos gemacht. Ich schicke dir mit diesem Brief auch ein Buch über Malta, damit du siehst, wie interessant dieses Land ist. Hoffentlich gefällt dir das Buch.

Leider ist unser Urlaub auch schon in wenigen Tagen vorbei. Wie wäre das: Vielleicht können wir uns ja wieder einmal treffen?

Bis hoffentlich bald
Viktor""",
    # Set 18, page 9. The passage was checked against the rendered page because OCR is obscured.
    18: """Liebe(r) ...,

endlich habe ich Zeit, dir wieder mal zu schreiben. Schade, dass du bei unserer Hochzeit nicht dabei sein konntest! Wir waren mit Freunden und Verwandten über 50 Personen. Ich habe ein langes, weißes Kleid getragen, und Karl hat sich für diesen Tag einen teuren, schwarzen Anzug gekauft, obwohl er sonst immer nur Jeans trägt. Natürlich gab es ein wunderbares Festessen und danach wurde getanzt. Karl und ich haben viele Geschenke bekommen, vor allem auch Geld für unsere Hochzeitsreise. Wir wissen aber noch gar nicht, wohin wir fahren wollen.

Wie läuft es eigentlich bei dir? Du hast doch eine neue Stelle. Wie gefällt dir die Arbeit? Karl und ich würden uns sehr freuen, wenn du uns wieder mal besuchen würdest!

Liebe Grüße
Rita""",
}

CLEAN_INCOMING = {
    # Set 20, page 12
    20: """Liebe(r) ...,

danke für deine nette Einladung! Ich komme dich sehr gerne besuchen, um dein Land kennenzulernen. Wie du weißt, war ich ja noch nie da. Wann wäre die beste Zeit, dich zu besuchen? Ich weiß noch nicht einmal, ob es bei euch im Sommer sehr heiß wird. Allzu große Hitze mag ich nämlich nicht so sehr. Und gibt es sonst noch irgendwelche Dinge, die ich wissen sollte, bevor ich diese Reise mache?

Bitte schreib mir möglichst bald, damit ich mich gut auf die Reise vorbereiten kann.

Herzliche Grüße
Marianne""",
    # Set 23, page 12
    23: """Wien, den ...
Liebe(r) ...,

jetzt bin ich schon über ein Jahr in Österreich und finde es ganz toll hier. Nur in der Schule war es am Anfang nicht so leicht. Der Unterricht war natürlich auf Deutsch und ich habe gar nichts verstanden! Zum Glück habe ich sofort Freunde gefunden, die mir sehr geholfen haben.

Eigentlich ist mein Lieblingsfach Chemie. Und vielleicht noch Mathe, weil wir da eine nette Lehrerin haben. Chemie interessiert mich einfach und ich kann so richtig zeigen, was ich kann! Und was gibt es bei dir Neues? Ich habe lange nichts mehr von dir gehört. Was hast du alles gemacht? Was macht dein Deutsch?

Also, schreib mir bald mal.

Bis dann
Maria""",
    # Set 25, page 12
    25: """Liebe(r) ...,

ich habe lange nichts mehr von mir hören lassen, aber in der letzten Zeit ist hier so viel passiert. Ich habe dir doch schon von Urs geschrieben, dem jungen Mann, den ich beim Skifahren kennengelernt habe.

Stell dir vor, wir haben uns entschlossen zu heiraten. Schon im Sommer! Wir wollen ein ganz großes Fest machen mit beiden Familien und vielen Freunden. Ich würde mich natürlich freuen, wenn du auch kommst. Vielleicht kannst du mir sogar helfen. Merk dir schon mal Samstag, den 12. August. Die offizielle Einladung schicke ich dir dann später. Du kannst gern noch jemanden mitbringen.

Also, das wäre es erst mal für heute. Antworte mir bald!

Herzliche Grüße
Barbara""",
    # Set 26, page 12
    26: """Liebe(r) ...,

ich danke Ihnen sehr herzlich für Ihre E-Mail. Sie fragen mich in Ihrer E-Mail auch, ob und wie Sie weiterlernen sollen. Nun, das ist nicht so einfach zu beantworten, weil ich dafür zuerst einige Informationen von Ihnen brauche. Es ist wichtig zu wissen, ob Sie Deutsch für Ihren Beruf brauchen oder ob Sie einfach nur so weiterlernen wollen. Möchten Sie noch einmal einen Kurs besuchen oder wollen Sie nur zu Hause lernen? Vielleicht planen Sie auch, noch einmal nach Deutschland zu kommen. Lernen Sie gern mit Büchern oder lieber mit dem Computer oder am Fernseher?

Ich hoffe, dass Sie mir bald antworten, damit ich Ihnen das passende Programm empfehlen kann.

Herzliche Grüße
Ihre Irmgard Gärtner""",
    # Set 27, page 12
    27: """Liebe(r) ...,

du weißt ja, dass ich schon lange nach einem Job suche, der mit meinem Hobby Musik zu tun hat. Stell dir vor, nun habe ich den perfekten Job gefunden. Ich gehe für sechs Monate mit der berühmten deutschen Musikgruppe Wohnraumhelden auf Tournee durch verschiedene Länder, als Assistentin des Managers. Dabei kommen wir auch ganz in die Nähe deiner Stadt. Leider war ich ja noch nie da. Kannst du mir ein paar Tipps geben, was ich dort so machen kann?

Im Moment sind wir noch mit der Planung beschäftigt. Deshalb weiß ich noch nicht genau, wann es losgeht. Wenn ich den genauen Termin kenne, melde ich mich sofort bei dir. Ich hoffe, dass wir uns dann einmal treffen können, und natürlich organisiere ich auch Freikarten für dich und deine Freunde. Ich freue mich schon!

Liebe Grüße
Laura""",
    # Set 28, page 13
    28: """Liebe(r) ...,

wie geht es dir? Warum hast du in den letzten Wochen nicht mehr geschrieben? Leider haben wir uns ja auch schon sehr lange nicht mehr gesehen. Doch das kann sich bald ändern. Mein neuer Freund und ich haben in zwei Wochen Urlaub und möchten eine Reise mit dem Auto machen.

Dabei möchten wir dich auch gerne treffen. Schließlich möchte ich dir ja auch meinen Freund vorstellen. Vielleicht hast du eine Idee, wo wir uns treffen könnten. Kannst du uns auch ein schönes Hotel bei euch in der Nähe empfehlen? Antworte mir bald!

Herzliche Grüße
Mara""",
    # Set 29, page 12
    29: """Liebe(r) ...,

wie geht es dir? Ich bin ja nun schon wieder ein Jahr älter geworden und habe ein großes Geburtstagsfest gemacht. Weißt du, was mir meine Freunde geschenkt haben? Lottoscheine für ein ganzes Jahr! Das wäre doch toll, wenn ich eine Million Euro gewinnen würde. Dann könnte ich mir viele Wünsche erfüllen. Zum Beispiel würde ich mir sofort ein Motorrad kaufen und dich besuchen! Was meinst du dazu? Was würdest du denn mit einer Million Euro machen?

Übrigens, wann hast du eigentlich Geburtstag? Was machst du denn da? Melde dich doch mal! Ich freue mich auf deine Antwort.

Viele Grüße
Marc""",
    # Set 30, page 12
    30: """Liebe(r) ...,

herzliche Grüße aus Sydney! Ich hoffe, es geht dir gut. Wie du weißt, lebe ich jetzt seit Januar hier. Mein Englisch hat sich schon verbessert und die Stadt ist toll. Das Studium macht mir großen Spaß. Außerdem habe ich eine Neuigkeit für dich: Ich habe einen neuen Freund. Er heißt David und ist mein absoluter Traumtyp. Das kommt vielleicht jetzt etwas plötzlich, aber wir werden wahrscheinlich im nächsten Jahr heiraten. Das Leben steckt eben voller Überraschungen!

Wenn du Zeit und Lust hast, kannst du mich gern besuchen, etwas Englisch üben und David kennenlernen. Ich werde dir auch alle Sehenswürdigkeiten hier zeigen. Nimm dir einfach die Zeit und komm für ein paar Tage vorbei!

Liebe Grüße und hoffentlich bis bald
Michaela""",
}

MARA_SECOND_TASK = (
    "Du möchtest mit einem Freund oder einer Freundin ein Konzert besuchen. "
    "Schreibe eine kurze E-Mail und schlage vor, welches Konzert ihr besuchen sollt und warum. "
    "Schreibe mindestens 60 Wörter."
)
