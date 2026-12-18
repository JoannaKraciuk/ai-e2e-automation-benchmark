"""Run the isolated demo benchmark from the project virtual environment."""
import json
import os
import shutil
import socket
import subprocess as sp
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

os.chdir(Path(__file__).resolve().parent)
os.umask(0o077)
root = Path('runs') / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
root.mkdir(parents=True)
if set(sys.argv[1:]) - {'--pause'}:
    sys.exit('Usage: python benchmark/run.py [--pause]')
print(root, flush=True)


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False))


def run(v, n):
    dest = root / ('warmup' if not n else 'measure') / f'{n:02}-{v}'
    name = 'deterministic' if v == 'A' else 'agent'
    cmd = ['npx','e2e','run',f'scenarios/{name}.e2e.ts','--workers','1','--retries','0',
           '--output',str(dest),'--cache-dir',str(root/'cache'),'--trace','off']
    if v != 'C':
        cmd.append('--no-cache')
    start = time.monotonic()
    p = sp.run(cmd, capture_output=True)
    elapsed = round(1000*(time.monotonic()-start))
    dest.mkdir(parents=True,exist_ok=True)
    write(dest/'cli.json',dict(exit=p.returncode,cliMs=elapsed))
    print(dest,p.returncode,elapsed,flush=True)
    if not (dest/'report.json').exists():
        raise RuntimeError('Brak raportu CLI')
    r=json.loads((dest/'report.json').read_text())['run']
    if any((app/'data').rglob('*')):
        raise RuntimeError('Zmiana danych')
    if p.returncode and (not n or r['errors']):
        raise RuntimeError('Przerwano serię')
    steps = [s for t in r['results'] for a in t['attempts'] for s in a['steps']]
    if not n and v == 'C' and not any(
        s['api'] == 'agent.act' and s.get('cache', {}).get('write') == 'saved'
        for s in steps
    ):
        raise RuntimeError('Brak potwierdzenia zapisu cache')

with tempfile.TemporaryDirectory() as tmp:
    app=Path(tmp)
    shutil.copy('../ui.py',app)
    src = Path('../src')
    for module in src.rglob('*.py'):
        target = app / 'src' / module.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(module, target)
    (app/'data').mkdir(mode=0o500)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',18501))
    server=sp.Popen([sys.executable,'-m','streamlit','run','ui.py','--server.address=127.0.0.1',
                     '--server.port=18501','--server.headless=true','--browser.gatherUsageStats=false'],
                     cwd=app,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    try:
        for i in range(100):
            if server.poll() is not None: raise RuntimeError('Streamlit')
            try:
                with urllib.request.urlopen('http://127.0.0.1:18501/_stcore/health',timeout=1) as res:
                    if res.status==200: break
            except OSError: time.sleep(.1)
        else: raise RuntimeError('Streamlit')
        for v in 'ABC':
            run(v, 0)
        if "--pause" in sys.argv:
            print("Sprawdź rozgrzewkę",flush=True)
            while not (root / "continue").exists():
                time.sleep(1)
        for i in range(10):
            for v in ('ABC', 'BCA', 'CAB')[i % 3]:
                run(v, i + 1)
    finally:
        server.terminate()
        server.wait()
        (app/'data').chmod(0o700)

sp.run([sys.executable, 'report.py', root.name], check=True)
