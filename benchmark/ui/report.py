"""Read the archived UI experiment, without new model calls."""
import csv
import json
import re
import sys
from html import escape
from pathlib import Path

here = Path(__file__).resolve().parent
root = here/'runs'/sys.argv[1]
cases = {
    'base': 'Kontrola',
    'UI-01': 'Zapisz ofertę → Zachowaj ofertę',
    'UI-02': 'st-key-company → st-key-employer_css',
    'UI-03': 'Stanowisko przed Firmą',
    'UI-04': 'Firma rekrutacyjna przed Firmą',
    'UI-05': 'Firma → Pracodawca',
}
expected = {'company': 'Test Labs', 'title': 'QA Engineer', 'location': 'Łódź',
            'contract_type': 'B2B', 'technologies': 'TypeScript, SQL'}
initial = {k: '' if k in ('company','title') else 'Do uzupełnienia' for k in expected}


def read(path):
    return json.loads(path.read_text())


def check(dom, case, final):
    # Check identity independently of the locators and of the AI verdict.
    fields = dom['inputs']
    names = [x['name'] for x in fields]
    keys = [x['key'].removeprefix('st-key-') for x in fields]
    assert len(set(keys)) == len(keys)
    assert dom['save'] == ('Zachowaj ofertę' if case=='UI-01' else 'Zapisz ofertę')
    assert names[:2] == {
        'UI-03': ['Stanowisko','Firma'],
        'UI-04': ['Firma rekrutacyjna','Firma'],
        'UI-05': ['Pracodawca','Stanowisko'],
    }.get(case, ['Firma','Stanowisko'])
    company = 'employer_css' if case=='UI-02' else 'company'
    assert keys[names.index('Pracodawca' if case=='UI-05' else 'Firma')] == company
    values = dict(zip(keys,[x['value'] for x in fields]))
    if case=='UI-04' and values['agency'] != '':
        return False
    mode = re.findall(r' value="([^"]*)"',dom['mode'] or '')
    values['company'] = values[company]
    return (mode == ['Hybrid' if final else 'Do uzupełnienia']
            and all(values[k]==v for k,v in (expected if final else initial).items()))


def collect(folder):
    case, variant = folder.parent.name, folder.name
    path = folder/'output/report.json'
    r = read(path)['run']
    a, = [a for t in r['results'] for a in t['attempts']]
    assert a['environment']['browser']==browser
    steps = a['steps']
    assert check(read(folder/'before.json'),case,False), folder
    correct = check(read(folder/'after.json'),case,True)
    act = next((s for s in steps if s['api']=='agent.act'),{})
    cache = act.get('cache',{})
    calls = [s.get('metrics',{}).get('modelCalls',0) for s in steps]
    cli = read(folder/'cli.json')
    passed = cli['exit']==0 and a['status']=='passed'
    err = a.get('error',{})
    return dict(case=case, variant=variant, verdict='PASS' if passed else 'FAIL',
                state='OK' if correct else 'INNY', result='PASS' if passed and correct else 'FAIL',
                error=err.get('code','N/A'), lastFailure=next((s['api'] for s in steps if s['status']=='failed'),'N/A'),
                replay=cache.get('mode','off' if variant=='B' else 'N/A'),
                reason=cache.get('reason','N/A'), replayed=cache.get('replayedActions','N/A'),
                actCalls=act.get('metrics',{}).get('modelCalls',0), calls=sum(calls),
                tokens=r['usage']['modelTokens'], cliMs=cli['cliMs'], report=str(path.relative_to(here)))


browser = read(root/'base/A/output/report.json')['run']['results'][0]['attempts'][0]['environment']['browser']
rows = [collect(root/case/v) for case in cases for v in ['A','repair','B','C']
        if (root/case/v/'cli.json').exists()]
for row in rows:
    print(*[row[k] for k in ('case','variant','verdict','state','replay','reason','replayed','actCalls','error')])

by = {(r['case'],r['variant']):r for r in rows}
if not all((case,v) in by for case in cases for v in 'ABC'):
    sys.exit('Niepełna seria')
assert all(by['base',v]['result']=='PASS' for v in 'ABC')
trials = [x for x in rows if x['case']!='base' and x['variant']!='repair']
repairs = [x for x in rows if x['variant']=='repair']
hits = {v:sum(r['result']=='PASS' and r['variant']==v for r in trials) for v in 'ABC'}
totals = {k:sum(r[k] for r in rows) for k in ('tokens','calls')}
report = dict(series=root.name,browser=browser,cases=cases,passed=hits,totals=totals,rows=rows)
(root/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
with (root/'results.csv').open('w',newline='') as out:
    writer = csv.DictWriter(out,fieldnames=rows[0],lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)

md,html = [],[]
def heading(text,level=2):
    md.append('#'*level+' '+text)
    html.append(f'<h{level}>{escape(text)}</h{level}>')


def paragraph(text):
    md.append(text)
    html.append('<p>'+escape(text)+'</p>')


def table(headers,body):
    grid=[headers]+[[str(x) for x in row] for row in body]
    lines=['| '+' | '.join(row)+' |' for row in grid]
    lines.insert(1,'|'+'---|'*len(headers))
    md.append('\n'.join(lines))
    html.append('<div><table>')
    for i,row in enumerate(grid):
        tag = 'th' if not i else 'td'
        html.append('<tr>'+''.join(f'<{tag} class="{x if x in ("PASS","FAIL") else ""}">{escape(x)}</{tag}>' for x in row)+'</tr>')
    html.append('</table></div>')


heading('Job Offer Tracker · odporność na zmiany UI',1)
paragraph(f'Etap 2 · {root.name} · {browser}. Pięć niezależnych zmian, po jednej próbie każdego wariantu. Osobno trzy kontrole i {len(repairs)} próby z poprawionym Page Object.')
paragraph('A używa dokładnych nazw w POM. B wykonuje agent.act i agent.assert bez replay. C otrzymuje za każdym razem świeżą kopię nagrania z kontroli C. Każdy wariant ma wypełnić pięć pól, wybrać Hybrid i potwierdzić widoczność przycisku zapisu bez klikania.')
heading('Wyniki przed poprawkami')
table(['Próba','Zmiana','A · POM','B · agent','C · replay'],
      [[case,label,*[by[case,v]['result'] for v in 'ABC']] for case,label in cases.items()])
for v in 'ABC':
    html.append(f'<p><b>{v}</b> <meter min="0" max="5" value="{hits[v]}"></meter> {hits[v]}/5</p>')
paragraph('Liczba zaliczonych eksperymentów bez kontroli i poprawek wynosi '+', '.join(f'{v} {hits[v]}/5' for v in 'ABC')+'. Wynik wymaga zarówno PASS testu, jak i poprawnego stanu końcowego.')
heading('Co zrobił agent')
table(['Próba','B · wywołania act','C · tryb','C · przyczyna','C · odtworzone akcje','C · wywołania act'],
      [[c,by[c,'B']['actCalls']]+[by[c,'C'][k] for k in ('replay','reason','replayed','actCalls')] for c in cases])
paragraph('self-finalized oznacza pełne odtworzenie akcji. agent-concluded oznacza przekazanie sterowania modelowi. missed oznacza brak pełnego dopasowania na starcie. Asercja agentowa działa na żywo. Pełne odtworzenie nie jest dowodem adaptacji modelu.')
heading('Diagnoza i sprawdzenie napraw')
table(['Próba','Błąd A','Krok','DOM przed poprawką','Zmiany POM','Po poprawce','Poprawka z testem (s)'],
      [[r['case'],by[r['case'],'A']['error'],by[r['case'],'A']['lastFailure'],by[r['case'],'A']['state'],
        1,r['result'],r['cliMs']/1000] for r in repairs])
paragraph('Poprawki w kopii POM zastępują pojedynczą nazwę. Pomiar monotoniczny obejmuje zastosowanie przygotowanej zmiany, zapis różnicy i pełny proces ponownego testu. Czas ludzkiej diagnozy i napisania poprawki pozostaje N/A.')
heading('Metoda i ograniczenia')
paragraph('Każda kopia powstaje z ui.py i modułów Python w src. Nie zawiera bazy ani CV. UI-02 zmienia klucz widżetu Streamlit, co zmienia klasę CSS kontenera oraz tożsamość widżetu. Nie badano zachowania zapisanego stanu. W UI-04 dodatkowa Firma rekrutacyjna ma pozostać pusta.')
paragraph('Przed i po próbie odczytano DOM. Kontrola obejmuje etykiety, kolejność, klasę CSS, przycisk, pięć wartości tekstowych według klucza oraz wartość listy. Zapis przycisku w DOM nie zastępuje testu jego widoczności. INNY oznacza, że formularz nie osiągnął oczekiwanego stanu.')
paragraph('Testy mają różne kryteria dopasowania etykiet. POM sprawdza dokładną nazwę, a agentowi wprost dopuszczono równoważne polskie etykiety. Przy wymaganiu dosłownego brzmienia ten sam PASS agenta mógłby ukryć regresję. Brak eksperymentów z defektami biznesowymi. Jedna próba na zmianę nie pozwala oszacować niezawodności.')
paragraph('Etap 2 stosuje widok 1280 × 2600, osobną kontrolę przycisku i przygotowanie niezależne od etykiety Firma. Czasów nie porównujemy z etapem 1. Wszystkie próby wykonano sekwencyjnie z jednym workerem i bez retries.')
heading('Koszt i przebieg')
paragraph(f"W całej serii z kontrolami i poprawkami e2e zarejestrowało {totals['calls']} wywołania modelu. Liczba tokenów wyniosła {totals['tokens']}. Koszt finansowy N/A.")
table(['Próba','Wariant','Test','DOM','CLI (ms)','Wywołania','Tokeny'],
      [[x[k] for k in ('case','variant','verdict','state','cliMs','calls','tokens')] for x in rows])
heading('Wnioski dla regresji')
for case in ('UI-01','UI-05'):
    a,b,c = [by[case,v] for v in 'ABC']
    if b['result']=='PASS' and a['result']=='FAIL':
        paragraph(f"{case}. B zaakceptował nową etykietę jako synonim. A zakończył się błędem w kroku {a['lastFailure']}.")
    if c['result']=='PASS':
        if c['replay']=='self-finalized':
            paragraph(f"{case}. C odtworzył akcje bez pomocy modelu. Model sprawdził wynik.")
        elif c['actCalls']:
            paragraph(f"{case}. Po zmianie C potrzebował modelu do obsługi formularza. Wywołania w agent.act wyniosły {c['actCalls']}.")
if all(by[c,'A']['result']=='PASS' for c in ('UI-02','UI-03','UI-04')):
    paragraph('Lokatory POM według roli i nazwy przetrwały zmianę klasy, przestawienie pól oraz dodanie podobnego pola. Do regresji z ustaloną treścią etykiet warto zachować dokładne asercje. Gdy obowiązuje cel funkcjonalny, można dopuścić jawnie określone synonimy w POM i ocenie agenta.')
if root.name=='20261217T234926Z':
    paragraph('Poza serią zachowano diagnostykę 20261217T234728Z. Pierwszy odczyt pola Tryb zwrócił samą etykietę, a kolejna próba odczytu wartości zakończyła się błędem INVALID_ARGUMENT przed użyciem modelu. W nowej serii kontrola A odczytała już pełny element HTML. Od kontroli B dodatkowo oczekiwano na listę i przycisk według identyfikatora testowego. Wszystkie próby UI-01–05 korzystają z identycznego przygotowania.')
style="""
body{font:16px/1.6 system-ui;color:#162e46;background:#f4f7fb;margin:0}
main{max-width:1080px;margin:auto;padding:4vw}h1{line-height:1.2;font-size:clamp(28px,4vw,46px)}
h2{border-top:2px solid #d5dfeb;padding-top:20px;margin-top:40px}
div{overflow:auto;background:white;border-radius:12px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{padding:10px;text-align:left;white-space:nowrap}th{background:#183856;color:white}
tr:nth-child(odd){background:#e8eff8}.PASS{color:#00634b;font-weight:bold}.FAIL{color:#ab3020;font-weight:bold}
meter{width:65%;margin:0 12px;height:24px;vertical-align:middle}
@media print{table{font-size:10px}td,th{padding:4px}tr,h2{break-inside:avoid}}
"""
(root/'report.md').write_text('\n\n'.join(md)+'\n')
(root/'report.html').write_text('<!doctype html><html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Odporność UI · Job Offer Tracker</title><style>'+style+'</style><main>'+'\n'.join(html)+'</main></html>')
