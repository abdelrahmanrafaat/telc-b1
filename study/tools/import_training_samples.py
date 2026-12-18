from pathlib import Path
import json,re
root=Path(__file__).resolve().parents[2];study=root/'study';src=root/'research/telc-b1-2026-10-25/sources'
t=(src/'ec8418a2ec91e21b.txt').read_text()
start=t.index('Am Wochenende findet auf dem Rathausplatz');end=t.index('4014-TPR',start)
texts=[re.sub(r'\s+',' ',s).strip() for s in re.split(r'\n(?=In Stadtgärten|Immer weniger Menschen|Im Frühling|In Vortagsbäckereien)',t[start:end])]
assert len(texts)==5
headlines=['Deutsche müssen beim Brot sparen','Die schönsten Blumen für den Frühling kaufen','Gemeinsame Gartenarbeit in der Stadt','Gesund und umweltfreundlich kaufen','Hier bezahlt man nicht mit Geld','Neue Brotsorten für Allergiker','Märkte nicht mehr so beliebt','So brauchen Blumen nicht so oft Wasser','Tipps für den Gemüsegarten','Verkaufen leicht gemacht']
# Official solutions: Lektion 1, Aufgabe 6: 1e, 2c, 3g, 4h, 5d.
assert '6 1e, 2c, 3g, 4h, 5d' in (src/'ae2f61291a38b12c.txt').read_text()
sections={}
parts=[('reading1','Reading 1 · Match headings'),('reading2','Reading 2 · Answer questions'),('reading3','Reading 3 · Find matches'),('language1','Language 1 · grammar'),('language2','Language 2 · word choice'),('listening','Listening'),('writing','Writing'),('oralPrep','Speaking preparation'),('speaking','Speaking')]
for id,title in parts:sections[id]={'id':id,'title':title,'mode':'unavailable','questions':[],'reason':'This section is not included in the public sample chapter.'}
sections['reading1'].update(mode='headlines',first=1,last=5,weight=5,pace=15,headlines=headlines,texts=texts,questions=[{'number':i+1,'answer':a,'weight':5} for i,a in enumerate('ecghd')]);sections['reading1'].pop('reason')
sections['reading1']['source']='https://www.telc.net/fileadmin/user_upload/Downloads_Verlag/Pruefungstraining_telc_Deutsch_B1/Probekapitel/V01-4014-TPR-2501A_Pruefungstraining_Zertifikat_Deutsch_telc_Deutsch_B1_Probekapitel_WEB.pdf'
sections['reading1']['sourceDetail']='Replacement practice task from telc Prüfungstraining, page 13; official key: Lektion 1, Aufgabe 6.'
(study/'data/section_replacements.json').write_text(json.dumps([{'testId':'tamara','sectionId':'reading1','section':sections['reading1']}],ensure_ascii=False,indent=2)+'\n')
print('Prepared replacement Reading 1 for Test 15.')
