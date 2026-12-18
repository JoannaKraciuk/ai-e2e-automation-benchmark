"""Stage 2. Run with the project virtualenv from the repository root."""
import difflib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
os.umask(0o077)
root = Path('runs') / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
root.mkdir(parents=True)
print(root, flush=True)
pom = Path('../../pages/JobOfferPage.ts').read_text()
page = Path('.work/JobOfferPage.ts')
company = '            company = st.text_input("Firma", key="company")'
title = '            title = st.text_input("Stanowisko", key="title")'
changes = {
    'base': ('', ''),
    'UI-01': ('form_submit_button("Zapisz ofertę")', 'form_submit_button("Zachowaj ofertę")'),
    'UI-02': (company, company.replace('key="company"', 'key="employer_css"')),
    'UI-03': (company+'\n'+title, title+'\n'+company),
    'UI-04': (company, '            st.text_input("Firma rekrutacyjna", key="agency")\n'+company),
    'UI-05': (company, company.replace('"Firma"', '"Pracodawca"')),
}
fixes = {'UI-01': ('Zapisz ofertę', 'Zachowaj ofertę'), 'UI-05': ('Firma', 'Pracodawca')}


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2))


def diff(old, new):
    return ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True)))


@contextmanager
def instance(case):
    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp)
        src = Path('../../src')
        for module in src.rglob('*.py'):
            target = app/'src'/module.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(module, target)
        source = Path('../../ui.py').read_text()
        old, new = changes[case]
        assert not old or source.count(old) == 1
        modified = source.replace(old, new, 1)
        (app/'ui.py').write_text(modified)
        (root/case/'ui.diff').write_text(diff(source, modified))
        (app/'data').mkdir(mode=0o500)
        server = subprocess.Popen([sys.executable,'-m','streamlit','run','ui.py',
            '--server.address=127.0.0.1','--server.port=18501','--server.headless=true',
            '--browser.gatherUsageStats=false'],cwd=app,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(120):
                if server.poll() is not None:
                    raise RuntimeError('Streamlit')
                try:
                    with urllib.request.urlopen('http://127.0.0.1:18501/_stcore/health',timeout=1) as res:
                        if res.status == 200 and server.poll() is None:
                            break
                except OSError:
                    time.sleep(.1)
            else:
                raise RuntimeError('Streamlit')
            yield app
        finally:
            server.terminate()
            server.wait()
            (app/'data').chmod(0o700)
            assert not list((app/'data').iterdir())


def run(case, variant, repair=False):
    dest = root/case/('repair' if repair else variant)
    dest.mkdir()
    cache = root/case/'cache'
    cmd = ['npx','e2e','run','trial.e2e.ts','--workers','1','--retries','0',
           '--action-timeout','5000','--output',str(dest/'output'),'--cache-dir',str(cache)]
    if variant != 'C':
        cmd.append('--no-cache')
    elif case != 'base':
        shutil.copytree(root/'base'/'cache',cache)
    start = time.monotonic()
    if repair:
        old, new = fixes[case]
        assert pom.count(old) == 1
        fixed = pom.replace(old,new)
        page.write_text(fixed)
        (dest/'pom.diff').write_text(diff(pom,fixed))
    p = subprocess.run(cmd,env=dict(os.environ, UI_LOG=str(dest.resolve()), UI_VARIANT=variant),
                       capture_output=True)
    elapsed = round(1000*(time.monotonic()-start))
    page.write_text(pom)
    write(dest/'cli.json',dict(exit=p.returncode,cliMs=elapsed))
    print(dest,p.returncode,elapsed,flush=True)
    r = json.loads((dest/'output/report.json').read_text())['run']
    steps = [s for t in r['results'] for a in t['attempts'] for s in a['steps']]
    if r['errors'] or (case=='base' and p.returncode) or not (dest/'after.json').exists():
        raise RuntimeError('Sprawdź raport')
    if case=='base' and variant=='C':
        assert any(s.get('cache',{}).get('write')=='saved' for s in steps)
    return p.returncode


with socket.socket() as sock:
    sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    sock.bind(('127.0.0.1',18501))
page.parent.mkdir(exist_ok=True)
page.write_text(pom)
for case in changes:
    (root/case).mkdir()
    with instance(case):
        for v in 'ABC':
            failed = run(case,v)
            if case=='base' and v=='A' and '--pause' in sys.argv:
                while not (root/'continue').exists():
                    time.sleep(1)
            if failed and v=='A' and case in fixes:
                run(case,v,True)

subprocess.run([sys.executable,'report.py',root.name],check=True)
