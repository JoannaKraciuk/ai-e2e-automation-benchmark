"""Rebuild phase 3 tables solely from archived evidence."""
import csv
from html import escape
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
root = here/'runs'/sys.argv[1]
labels = {
    'base':'Formularz bez defektu',
    'BUG-01':'Brak komunikatu o wymaganym linku',
    'BUG-02':'Utrata wartości Firma',
    'BUG-03':'Hybrid zmienia się na Remote',
    'BUG-04':'Stanowisko nadpisuje Firmę',
    'BUG-05':'Utrata SQL na końcu listy technologii',
}
correct = dict(company='Test Labs',title='QA Engineer',location='Łódź',
               contract_type='B2B',technologies='TypeScript, SQL',work_mode='Hybrid',link='')
mutations = {'BUG-02':dict(company=''), 'BUG-03':dict(work_mode='Remote'),
             'BUG-04':dict(company='QA Engineer'), 'BUG-05':dict(technologies='TypeScript')}
warning='Uzupełnij pole: Link do oferty'


def load(path):
    return json.loads(path.read_text())


def analyze(case,v):
    folder=root/case/v
    d=folder/load(folder/'done.json')['attempt']
    before,after,end=[load(d/(p+'.json')) for p in ('before','after','end')]
    assert before == dict(fields=correct,errors=[]) and after==end, d
    expected=correct | mutations.get(case,{})
    errors=[] if case=='BUG-01' else [warning]
    if case=='BUG-02':
        errors.insert(0,'Uzupełnij pole: Firma')
    assert after==dict(fields=expected,errors=errors), (d,after)
    report=d/'output/report.json'
    r=load(report)['run']
    a,=r['results'][0]['attempts']
    steps=a['steps']
    act=next((x for x in steps if x['api']=='agent.act'),{})
    cache=act.get('cache',{})
    calls=sum(x.get('metrics',{}).get('modelCalls',0) for x in steps)
    if v=='C':
        assert cache['mode']=='self-finalized' and cache['replayedActions']==7
        assert act['metrics']['modelCalls']==0
    cli=load(d/'cli.json')
    error=a.get('error',{})
    reason=error.get('message','').replace('\n',' ')
    failed=next((x['api'] for x in steps if x['status']=='failed'),'')
    passed=a['status']=='passed' and cli['exit']==0
    if passed:
        verdict='Kontrola OK' if case=='base' else 'Przeoczony'
    elif error.get('code')=='ASSERTION_FAILED' and case!='base':
        target={'BUG-01':'link','BUG-02':'firma','BUG-03':'tryb','BUG-04':'firma','BUG-05':'technologie'}[case]
        verdict='Wykryty' if target in reason.lower() else 'Do weryfikacji'
    else:
        verdict='Nierozstrzygnięty'
    return dict(case=case,variant=v,verdict=verdict,status='PASS' if passed else 'FAIL',
                failedStep=failed or 'N/A',reason=reason or 'N/A',cliMs=cli['cliMs'],
                replay=cache.get('mode','N/A'),calls=calls,tokens=r['usage']['modelTokens'],
                cost='N/A',evidence=str(report.relative_to(here)),browser=a['environment']['browser'])


rows=[analyze(c,v) for c in labels for v in 'AC' if (root/c/v/'done.json').exists()]
index={(x['case'],x['variant']):x for x in rows}
assert len({x['browser'] for x in rows})==1
summary={v:{k:sum(r['variant']==v and r['verdict']==k for r in rows) for k in
            ('Wykryty','Przeoczony','Nierozstrzygnięty','Do weryfikacji')} for v in 'AC'}
totals={key:sum(r[key] for r in rows) for key in ('calls','tokens')}
(root/'results.json').write_text(json.dumps(dict(series=root.name,labels=labels,summary=summary,
    totals=totals,rows=rows),ensure_ascii=False,indent=2)+'\n')
with (root/'results.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
print(summary,totals)

md,html=[],[]
def text(line):
    md.append(line)
    html.append('<p>'+escape(line)+'</p>')


def title(line,n=2):
    md.append('#'*n+' '+line)
    html.append(f'<h{n}>{escape(line)}</h{n}>')


def table(headers,body):
    grid=[headers]+[[str(x) for x in row] for row in body]
    formatted=['| '+' | '.join(row)+' |' for row in grid]
    formatted.insert(1,'|'+'---|'*len(headers))
    md.append('\n'.join(formatted))
    html.append('<div><table>')
    for i,row in enumerate(grid):
        tag='th' if i==0 else 'td'
        html.append('<tr>'+''.join(f'<{tag}>{escape(x)}</{tag}>' for x in row)+'</tr>')
    html.append('</table></div>')


title('Job Offer Tracker · wykrywanie defektów',1)
text(f'Etap 3 · seria {root.name} · {rows[0]["browser"]}. Ukończone próby {len(rows)}/12. A wykorzystuje POM. C odtwarza akcje z fazy 2 i zleca ocenę modelowi. Pominięto wariant B ze względu na budżet.')
title('Macierz wykrycia')
text('Na formularzu kontrolnym oczekujemy PASS. Na kopii z błędem oczekujemy FAIL z powodu wprowadzonego defektu. PASS przy potwierdzonym defekcie to przeoczenie.')
table(['Próba','Stan po walidacji','A · POM','C · replay i AI'],
      [[k,label]+[index.get((k,v),{}).get('verdict','—') for v in 'AC'] for k,label in labels.items()])
for v in 'AC':
    n=summary[v]['Wykryty']
    html.append(f'<p><b>{v}</b> <meter min="0" max="5" value="{n}"></meter> {n}/5</p>')
if all(s['Wykryty']==5 for s in summary.values()):
    text('Obie metody wykryły wszystkie pięć kontrolowanych defektów. Nie wystąpił PASS mimo błędu. Pięć pojedynczych prób na wariant nie pozwala wnioskować o równoważności na innych formularzach.')
title('Metoda i ograniczenia')
text('Po wypełnieniu formularza link pozostaje pusty. Wspólny krok wywołuje walidację po sprawdzeniu znacznika kopii testowej. Kod tworzenia i zapisu oferty został wycięty z kopii. Każdy defekt znajduje się w oddzielnej kopii aplikacji bez danych użytkownika.')
text('BUG-01 usuwa komunikat wymagany przez walidator. BUG-02 symuluje utratę wpisanej firmy przy obsłudze formularza. BUG-03–05 zmieniają stan przy walidacji. Badamy skutki widoczne po operacji. Nie badamy obsługi każdego naciśnięcia klawisza ani zapisu do pliku.')
text('Niezależna kontrola porównuje wartości w DOM przed walidacją, po niej i po asercji. Obejmuje sześć pól, pusty link oraz pełną listę komunikatów. W BUG-02 pojawia się dodatkowy błąd wymaganej firmy. Kod klasyfikuje przyczynę według kroku, błędu asercji i nazwy pola. Uzasadnienia zawiera CSV.')
text('C używa --strict-cache z nagraniem z kontrolnego C fazy 2. Żadna z zaliczonych do serii prób nie wymagała modelu do obsługi pól. Wspólne kliknięcie walidacji jest deterministyczne. Oceniana jest wykrywalność przez asercje, bez możliwości naprawiania danych przez agenta.')
if root.name=='20261218T000150Z':
    text('Poza pomiarem pozostała pierwsza próba kontrolna C. REPLAY_STALE wskazało różny identyfikator projektu, bez wywołań modelu i bez tokenów. Po ustawieniu projectId z nagrania wznowiono od C.')
title('Zasoby')
text(f"Łącznie z kontrolami wykonano {totals['calls']} wywołań modelu. Liczba tokenów wyniosła {totals['tokens']}. Koszt N/A. Czas CLI obejmuje oczekiwanie na niespełnione asercje. Nie porównujemy tych czasów z fazą 1.")
table(['Próba','Wariant','e2e','Krok z błędem','CLI (ms)','Wywołania','Tokeny'],
      [[r[k] for k in ('case','variant','status','failedStep','cliMs','calls','tokens')] for r in rows])
style="""body{font:16px/1.6 system-ui;color:#172943;background:#f3f6fa;margin:0}
main{max-width:1060px;margin:auto;padding:4vw}h1{line-height:1.2;font-size:clamp(28px,4vw,46px)}
h2{border-top:2px solid #d5dfeb;padding-top:20px;margin-top:40px}
div{overflow:auto;background:white;border-radius:12px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{padding:10px;text-align:left;white-space:nowrap}th{background:#183856;color:white}
tr:nth-child(odd){background:#e8eff8}meter{width:65%;margin:0 12px;height:24px;vertical-align:middle}"""
(root/'report.md').write_text('\n\n'.join(md)+'\n')
(root/'report.html').write_text('<!doctype html><html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Wykrywanie błędów</title><style>'+style+'</style><main>'+'\n'.join(html)+'</main></html>')
