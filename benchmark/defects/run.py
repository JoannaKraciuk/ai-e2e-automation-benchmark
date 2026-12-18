"""One validation control and five mutants. Only use isolated demo copies."""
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
series = sys.argv[1] if len(sys.argv)>1 else datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
assert Path(series).name == series and series.endswith('Z')
root = Path('runs')/series
root.mkdir(parents=True, exist_ok=True)
print(root,flush=True)
ui_series = os.environ.get('UI_SERIES', '')
if not ui_series or Path(ui_series).name != ui_series or not ui_series.endswith('Z'):
    sys.exit('Set UI_SERIES to the completed UI run ID.')
seed = Path('../ui/runs') / ui_series / 'base/cache'
if not seed.is_dir():
    sys.exit(f'Missing UI replay seed: {seed}')
project_id = json.loads((seed.parent/'C/output/report.json').read_text())['run']['project']['id']
changes = {
    'base': 'pass',
    'BUG-01': 'pass',
    'BUG-02': 'state.company = ""',
    'BUG-03': 'state.work_mode = "Remote" if state.work_mode == "Hybrid" else state.work_mode',
    'BUG-04': 'state.company = state.title',
    'BUG-05': 'state.technologies = state.technologies.split(",")[0]',
}


def build(source,case):
    begin = source.index('    if errors:',source.index('    errors = _validate_required_fields'))
    end = source.index('def _ensure_session_defaults',begin)
    source = source[:begin]+'''    for error in errors:
        st.error(error)
    st.caption("Walidacja zakończona")
    return


'''+source[end:]
    if case=='BUG-01':
        source = source.replace('errors.append("Uzupełnij pole: Link do oferty")','pass')
    source = source.replace('    _ensure_session_defaults()', '''    _ensure_session_defaults()
    st.caption("Tryb testowy bez zapisu")

    def on_validation():
        state = st.session_state
        '''+changes[case])
    source = source.replace('form_submit_button("Zapisz ofertę")',
                            'form_submit_button("Zapisz ofertę", on_click=on_validation)')
    assert 'append_offer_to_workbook(' not in source and 'on_click=on_validation' in source
    compile(source,'ui.py','exec')
    return source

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
        modified = build(source,case)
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


def run(case,v):
    folder=root/case/v
    if (folder/'done.json').exists():
        return
    folder.mkdir(exist_ok=True)
    number = len(list(folder.glob('attempt-*')))+1
    attempt = folder/f'attempt-{number}'
    attempt.mkdir()
    cmd=['npx','e2e','run','trial.e2e.ts','--workers','1','--retries','0','--action-timeout','5000',
         '--output',str(attempt/'output'),'--trace','off']
    if v=='C':
        shutil.copytree(seed,attempt/'cache')
        cmd+=['--cache-dir',str(attempt/'cache'),'--strict-cache']
    else:
        cmd+=['--no-cache']
    start=time.monotonic()
    p=subprocess.run(cmd,capture_output=True,env=dict(os.environ,REPLAY_PROJECT=project_id,VARIANT=v,LOG_DIR=str(attempt.resolve())))
    elapsed=round(1000*(time.monotonic()-start))
    write(attempt/'cli.json',dict(exit=p.returncode,cliMs=elapsed))
    print(attempt,p.returncode,elapsed,flush=True)
    report=json.loads((attempt/'output/report.json').read_text())['run']
    if not (attempt/'end.json').exists() or report['errors'] or (case=='base' and p.returncode):
        raise RuntimeError('Sprawdź raport przed wznowieniem')
    write(folder/'done.json',dict(attempt=attempt.name))
    subprocess.run([sys.executable,'report.py',series],check=True)


with socket.socket() as sock:
    sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    sock.bind(('127.0.0.1',18501))
for case in changes:
    (root/case).mkdir(exist_ok=True)
    with instance(case):
        for v in 'AC':
            run(case,v)
