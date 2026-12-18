"""Generate offline reports from archived e2e runs. No browser or network calls."""
import csv
from hashlib import sha256
from collections import Counter
from html import escape
import json
from pathlib import Path
import statistics as stats
import sys

base = Path(__file__).resolve().parent
root = base / 'runs' / sys.argv[1]
NA = 'N/A'
variants = 'ABC'
labels = {'A': 'POM', 'B': 'AI bez replay', 'C': 'AI z replay'}


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def extract(path):
    run = read(path)['run']
    cli = read(path.with_name('cli.json'))
    n, v = path.parent.name.split('-')
    attempts = [a for t in run['results'] for a in t['attempts']]
    assert len(attempts) <= 1
    attempt = attempts[0] if attempts else {}
    steps = attempt.get('steps', [])
    agents = {s['api']: s for s in steps if s['api'].startswith('agent.')}
    act = agents.get('agent.act', {})
    cache = act.get('cache', {})
    error = attempt.get('error', {}) or next((s['error'] for s in steps if s.get('error')), {})
    code = error.get('code', NA)
    status = 'ENV'
    if cli['exit'] == 0 and attempt.get('status') == 'passed':
        status = 'PASS'
    elif code.startswith(('ASSERT', 'EXPECT', 'LOCATOR', 'AGENT_ASSERT')):
        status = 'FAIL'
    def calls(key):
        return agents.get(key, {}).get('metrics', {}).get('modelCalls', 0 if v=='A' else NA)
    def tokens(key):
        values = [s.get('model', {}).get(key) for s in agents.values()
                  if s.get('metrics', {}).get('modelCalls', 1)]
        return sum(values) if all(x is not None for x in values) and (agents or v=='A') else NA
    total = run['usage'].get('modelTokens', NA)
    a, b = calls('agent.act'), calls('agent.assert')
    shot = next(path.parent.rglob('*-assert.png'), None)
    digest = sha256(shot.read_bytes()).hexdigest() if shot else NA
    return dict(screenshotSHA256=digest, phase=path.parents[1].name, round=int(n), variant=v, start=run['startedAt'],
                status=status, code=code, cliMs=cli['cliMs'], testMs=attempt.get('durationMs', NA),
                runMs=run['durationMs'], negativeSteps=sum(s['durationMs']<0 for s in steps),
                calls=a+b if NA not in (a,b) else NA, actCalls=a, assertCalls=b,
                inputTokens=tokens('inputTokens'), outputTokens=tokens('outputTokens'),
                totalTokens=total, providerCached=tokens('cacheReadTokens'),
                replay=cache.get('mode', 'off' if v=='B' else NA),
                actions=cache.get('replayedActions', NA), write=cache.get('write', NA),
                cost=NA, browser=attempt.get('environment', {}).get('browser', NA),
                source=str(path.relative_to(base)))


def timing(values):
    if not values:
        return [NA]*5
    return [round(x/1000,3) for x in (stats.mean(values),stats.median(values),min(values),max(values))] + [
        round(stats.stdev(values)/1000,3) if len(values)>1 else NA]


def summarize(group):
    def total(k):
        vals = [r[k] for r in group]
        return sum(vals) if vals and NA not in vals else NA
    counts = Counter(r['status'] for r in group)
    n = len(group)
    def rate(d):
        return round(100*counts['PASS']/d,1) if d else NA
    return dict(n=n, passed=counts['PASS'], failed=counts['FAIL'], env=counts['ENV'],
                rate=rate(n), validRate=rate(n-counts['ENV']),
                cli=timing([r['cliMs'] for r in group]),
                test=timing([r['testMs'] for r in group if r['testMs']!=NA]),
                **{k:total(k) for k in ['calls','actCalls','assertCalls','inputTokens','outputTokens',
                                     'totalTokens','providerCached','negativeSteps']},
                replay=dict(Counter(r['replay'] for r in group)),cost=NA)


order = ['00-'+v for v in variants] + [f'{i+1:02}-{v}' for i in range(10) for v in ('ABC','BCA','CAB')[i%3]]
paths = sorted(root.glob('*/*/report.json'),key=lambda p: order.index(p.parent.name))
rows = [extract(p) for p in paths if p.with_name('cli.json').exists()]
warm = [r for r in rows if r['phase']=='warmup']
data = [r for r in rows if r['phase']=='measure']
summary = {v:summarize([r for r in data if r['variant']==v]) for v in variants}
first = read(paths[0])['run']
env = dict(first['environment'], runner=first['runner'],engine=first['targets'][0]['engine'],
           browsers=sorted(set(r['browser'] for r in rows)),model='chatgpt.responses/gpt-6.1-sol')
save(root/'environment.json',env)
save(root/'results.json',dict(series=root.name,environment=env,warmup=warm,measurements=data,
                               timingOrder=['mean','median','min','max','sampleSD'],summary=summary))
with (root/'results.csv').open('w',newline='') as file:
    writer=csv.DictWriter(file,fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)
print(json.dumps(summary))

# Shared content for both formats.
md, html = [], []
def fmt(x):
    if isinstance(x,float):
        return f'{x:.3f}'.rstrip('0').rstrip('.').replace('.',',')
    if isinstance(x,int):
        return f'{x:,}'.replace(',',' ')
    return str(x)


def heading(title,level=2):
    md.append('#'*level+' '+title)
    html.append(f'<h{level}>{escape(title)}</h{level}>')


def paragraph(line):
    md.append(line)
    html.append('<p>'+escape(line)+'</p>')


def table(headers, body):
    lines = [headers]+[[fmt(c) for c in row] for row in body]
    formatted = ['| '+' | '.join(line)+' |' for line in lines]
    formatted.insert(1,'|'+'---|'*len(headers))
    md.append('\n'.join(formatted))
    html.append('<div class="scroll"><table>')
    for i,line in enumerate(lines):
        tag = 'th' if i==0 else 'td'
        html.append('<tr>'+''.join(f'<{tag}>{escape(x)}</{tag}>' for x in line)+'</tr>')
    html.append('</table></div>')


def chart(title,values):
    if not all(isinstance(x,(float,int)) for x in values) or max(values)<=0:
        return
    html.append('<figure><figcaption>'+title+'</figcaption>')
    for v,val in zip(variants,values):
        html.append(f'<div class="bar"><b>{v}</b><div><i class="{v}" style="width:{100*val/max(values):.2f}%"></i></div><strong>{fmt(val)}</strong></div>')
    html.append('</figure>')


def linechart():
    peak=max(r['cliMs'] for r in data)
    html.append('<figure><figcaption>Czas CLI w kolejnych rundach (s)</figcaption><svg viewBox="0 0 760 265" role="img" aria-label="Czasy CLI według rund i wariantów">')
    for j in range(5):
        y=220-50*j
        html.append(f'<path d="M56 {y}H708" stroke="#d8e1eb"/><text x="0" y="{y+4}">{fmt(round(peak*j/4000,1))}</text>')
    for i in range(10):
        html.append(f'<text x="{56+i*72}" y="245">{i+1}</text>')
    for v in variants:
        pts=[(56+72*(r['round']-1),220-200*r['cliMs']/peak) for r in data if r['variant']==v]
        coords=' '.join(f'{x},{y}' for x,y in pts)
        html.append(f'<polyline class="{v}" points="{coords}" fill="none" stroke-width="3"/>')
        for x,y in pts:
            html.append(f'<circle cx="{x}" cy="{y}" r="4" class="{v}"/>')
        if pts:
            html.append(f'<text x="{pts[-1][0]+10}" y="{pts[-1][1]+5}">{v}</text>')
    html.append('</svg></figure>')


heading('Job Offer Tracker · benchmark e2e',1)
paragraph(f'Seria {root.name} · {len(data)} prób właściwych · {len(warm)} rozgrzewki poza statystykami. A wykorzystuje POM. B i C wykonują ten sam test agentowy z wyłączonym (B) lub rozgrzanym (C) cache akcji e2e.')
if len(data)!=30:
    paragraph('WYNIKI CZĘŚCIOWE. Seria nie jest kompletna.')
heading('Powtarzalność')
table(['Wariant','Próby','PASS','FAIL','ENV','PASS %','% bez ENV'],
      [[v+' · '+labels[v]]+[s[k] for k in ('n','passed','failed','env','rate','validRate')] for v,s in summary.items()])
paragraph('PASS oznacza pozytywny werdykt testu. FAIL oznacza niepowodzenie sprawdzenia lub lokatora. ENV oznacza błąd środowiska. Brak niezależnej kontroli końcowego DOM w B i C ogranicza interpretację werdyktu agenta.')
# SHA-256 of the visually inspected screenshot from round 1, variant C.
reference = '5c31786e49a857dd93d79f0b5c327d4c3a9d8cf62b47d999337557be63a281f3'
screens = [r['screenshotSHA256'] for r in data if r['variant'] in 'BC']
if screens and set(screens) == {reference}:
    paragraph(f'Kontrola po wykonaniu testów. Wszystkie zrzuty z asercji B i C ({len(screens)}) są bajtowo identyczne z ręcznie sprawdzonym obrazem z pierwszej rundy C serii 20261217T233502Z. Widać na nim sześć oczekiwanych wartości. Sumy SHA-256 zapisano w wynikach.')
if data:
    linechart()
heading('Czas w sekundach')
for kind,caption in [('cli','Cały proces npx e2e run'),('test','Próba testu według e2e')]:
    heading(caption,3)
    table(['Wariant','Średnia','Mediana','Min','Maks','SD próby'],[[v,*s[kind]] for v,s in summary.items()])
    if kind=='cli':
        chart('Mediana czasu CLI (s)',[s[kind][1] for s in summary.values()])
neg=[r for r in data if r['negativeSteps']]
paragraph(f'Główną miarą jest czas od uruchomienia procesu do jego zakończenia (Python time.monotonic), wraz ze startem CLI, przeglądarką i raportowaniem. SD ma mianownik n − 1. Raporty z ujemnym czasem co najmniej jednego kroku e2e: {len(neg)}. Czasy prób e2e są surowe i mogą być zniekształcone przez zegar środowiska. Nie sumujemy czasów kroków.')
heading('Model i cache')
table(['Wariant','act','assert','Wywołania','Wejście','Wyjście','Tokeny razem','Z cache dostawcy','Koszt'],
      [[v]+[s[k] for k in ('actCalls','assertCalls','calls','inputTokens','outputTokens','totalTokens','providerCached','cost')] for v,s in summary.items()])
chart('Tokeny łącznie bez rozgrzewki',[s['totalTokens'] for s in summary.values()])
c=summary['C']['replay']
paragraph(f"C · pełne odtworzenia {c.get('self-finalized',0)}, częściowe z przekazaniem agentowi {c.get('agent-concluded',0)}, chybienia {c.get('missed',0)}. B używa --no-cache. Tokeny odczytane z cache dostawcy wchodzą w wejście modelu. Flaga e2e nie wyłącza tego mechanizmu. Koszt N/A z powodu braku zweryfikowanego rozliczenia.")
if len(data)==30 and all(r['totalTokens']!=NA and r['calls']!=NA for r in rows):
    paragraph(f"Łączne wykorzystanie modelu wraz z trzema rozgrzewkami wyniosło {fmt(sum(r['calls'] for r in rows))} wywołań i {fmt(sum(r['totalTokens'] for r in rows))} tokenów. Nie obejmuje to pracy Codexa nad benchmarkiem.")
heading('Rozgrzewka')
table(['Wariant','Wynik','CLI (s)','Wywołania','Tokeny','Replay','Zapis'],[[r['variant'],r['status'],r['cliMs']/1000,r['calls'],r['totalTokens'],r['replay'],r['write']] for r in warm])
heading('Warunki i zakres')
paragraph(f"{env['os']}, {env['runtime']}, e2e {env['runner']['version']}, @e2e-dev/web {env['engine']['version']}, {', '.join(env['browsers'])}, {env['model']}. Jeden worker, zero powtórzeń po błędzie, kolejność ABC → BCA → CAB. Każda próba w oddzielnym procesie. Wspólny lokalny serwer Streamlit z tymczasową kopią kodu i pustym katalogiem danych.")
paragraph('Przed każdą próbą wspólny kod przygotowujący formularz weryfikuje sześć wartości początkowych. Obie implementacje wprowadzają Test Labs, QA Engineer, Łódź, B2B, TypeScript, SQL oraz wybierają Hybrid. A używa porównania wartości, B i C przekazują kontrolę modelowi. Nie badano zapisu oferty.')
heading('Utrzymywalność')
files=['scenarios/deterministic.e2e.ts','scenarios/agent.e2e.ts','scenarios/setup.ts','../pages/JobOfferPage.ts','../test-data/job-offer.ts']
table(['Plik','Linie fizyczne','Niepuste','getByRole'],[[f,len(lines),sum(bool(l.strip()) for l in lines),sum(l.count('getByRole(') for l in lines)] for f in files for lines in [(base/f).read_text().splitlines()]])
paragraph('Liczby obejmują całe pliki. Page Object i dane są używane też poza benchmarkiem. A korzysta z trzech definicji lokatorów dla pól tekstowych, listy i opcji. Żadna nie powtarza się w scenariuszu. B i C współdzielą opis sześciu pól i używają POM we wspólnym przygotowaniu. Po zmianie etykiety Firma przegląd kodu wskazuje jedno miejsce w mapie POM dla A oraz dodatkowo jeden opis dla B/C. Nie zmieniano interfejsu. Faktyczna liczba poprawek, czas naprawy, adaptacja i wykrywalność defektów pozostają N/A.')
heading('Wnioski i ograniczenia')
if all(s['passed']==10 for s in summary.values()):
    paragraph('Wszystkie warianty zaliczyły po 10 prób. Przy tak małej próbie i jednym formularzu wyniki nie rozstrzygają różnic w niezawodności. Próby C współdzielą celowo nagranie, a stan usługi AI i obciążenie hosta pozostają poza kontrolą.')
if len(data)==30 and all(s['passed']==10 for s in summary.values()):
    a,b,d=[s['cli'][1] for s in summary.values()]
    if a<d<b:
        paragraph(f'Regresja. W tym scenariuszu wybieramy A. Mediana czasu procesu B wyniosła {fmt(round(b/a,2))}× mediany A, a C {fmt(round(d/a,2))}×. Włączenie replay obniżyło medianę względem B o {fmt(round(100*(1-d/b),1))}%. A wykonał wszystkie sprawdzenia bez wywołań modelu.')
    if summary['C']['assertCalls']>0:
        paragraph('Utrzymanie. C ogranicza pracę modelu podczas obsługi formularza, lecz agent.assert nadal potrzebuje usługi AI. W stałych scenariuszach POM pozwala współdzielić lokatory i dokładnie wskazać sprawdzaną wartość. Krótszy czas naprawy żadnego wariantu nie został potwierdzony.')
paragraph('Eksploracja i generowanie. Opis B pozwolił zlecić działania na żywo. Codex i MCP posłużyły wcześniej do rozpoznania pól i przygotowania POM, a wykonanie A nie wymaga sesji MCP. Te zastosowania można łączyć. Nie mierzono szybkości tworzenia testów ani jakości eksploracji, więc nie da się wskazać zwycięzcy w tych obszarach.')
paragraph('Zakres obejmuje etap 1. Zmiany UI i błędy biznesowe wymagają odrębnej zgody. Brak wyniku dla danej metryki oznaczono N/A.')
heading('Próby właściwe w kolejności wykonania')
table(['Runda','Wariant','Wynik','CLI (s)','e2e (s)','Wywołania','Tokeny','Replay'],
      [[r['round'],r['variant'],r['status'],r['cliMs']/1000,r['testMs']/1000 if r['testMs']!=NA else NA,r['calls'],r['totalTokens'],r['replay']] for r in data])
style="""
body{font:16px/1.6 system-ui;color:#172943;background:#f3f6fa;margin:0}
main{max-width:1060px;margin:auto;padding:4vw}h1{font-size:clamp(28px,4vw,48px);line-height:1.15}
h2{border-top:2px solid #cbd9eb;padding-top:20px;margin-top:42px}
.scroll,figure{background:white;border-radius:12px;overflow:auto;margin:18px 0}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{padding:10px;text-align:right;white-space:nowrap}td:first-child,th:first-child{text-align:left}
th{background:#193458;color:white}tr:nth-child(odd){background:#e8eff8}
figure{padding:22px}figcaption{font-weight:bold;margin-bottom:12px}
.bar{display:grid;grid-template-columns:30px 1fr 100px;align-items:center;margin-top:8px}
strong{text-align:right}.bar div{background:#eef3f8}.bar i{display:block;height:18px;background:var(--ink)}
.A{--ink:#08756c}.B{--ink:#b94316}.C{--ink:#5544b8}
svg{width:100%;min-width:520px}polyline{stroke:var(--ink)}circle{fill:var(--ink)}text{fill:#274465;font:14px system-ui}
@media print{figure,tr,h2{break-inside:avoid}table{font-size:10px}td,th{padding:4px}}
"""
(root/'report.md').write_text('\n\n'.join(md)+'\n')
(root/'report.html').write_text('<!doctype html><html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Benchmark · Job Offer Tracker</title><style>'+style+'</style><main>'+'\n'.join(html)+'</main></html>')
