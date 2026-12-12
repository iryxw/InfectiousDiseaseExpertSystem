"""Reproducible offline audit. Runtime code/config and machine networking unchanged.

Run directly with installed dependencies and Chrome:
    .venv/Scripts/python.exe tests/offline_audit.py
Writes evidence to docs/offline-audit/. All databases and OWL fixtures are temporary.
"""
import argparse
import ast
from collections import Counter
import hashlib
import importlib.metadata
import json
import os
import re
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'docs' / 'offline-audit'
PROTECTED = ('AGENTS.md', 'Kursovoy_otchet.docx')


def hashes():
    return {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in PROTECTED}


def save(name, value):
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE/name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def inventory():
    html=sorted((ROOT/'templates').glob('*.html'))
    css=sorted((ROOT/'static'/'css').glob('*.css'))
    javascript=sorted((ROOT/'static'/'js').glob('*.js'))
    python=sorted([ROOT/name for name in ('app.py','api.py','config.py','network_api.py','web.py')]+
                  [path for folder in ('services','models','database') for path in (ROOT/folder).glob('*.py')])
    prolog=sorted((ROOT/'knowledge').glob('*.pl'))
    imports=[]
    for path in python:
        tree=ast.parse(path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            names=([alias.name for alias in node.names] if isinstance(node,ast.Import) else
                   [node.module] if isinstance(node,ast.ImportFrom) and node.module else [])
            for name in names:
                imports.append({'file':path.relative_to(ROOT).as_posix(),'line':node.lineno,'module':name})
    clients=('requests','httpx','urllib','http.client','aiohttp','socket','websocket','grpc','boto3')
    external_imports=[row for row in imports if any(row['module']==name or row['module'].startswith(name+'.') for name in clients)]
    resources=[]
    calls=[]
    for path in html+css+javascript:
        text=path.read_text(encoding='utf-8')
        for index,line in enumerate(text.splitlines(),1):
            for match in re.finditer(r'''(?:src|href)\s*=\s*["']((?:https?:)?//[^"']+)''',line,re.I):
                resources.append({'file':path.relative_to(ROOT).as_posix(),'line':index,'url':match.group(1)})
            for match in re.finditer(r'''fetch\s*\(\s*(['"])(.*?)\1''',line):
                calls.append({'file':path.relative_to(ROOT).as_posix(),'line':index,'literal_prefix':match.group(2)})
    css_external=[]
    for path in css:
        for match in re.finditer(r'''(?:url\(\s*|@import\s+)["']?((?:https?:)?//[^\s"')]+)''',path.read_text(encoding='utf-8'),re.I):
            css_external.append({'file':path.relative_to(ROOT).as_posix(),'url':match.group(1)})
    source_urls=re.findall(r'source\([^,]+,\s*"[^"]*",\s*"([^"]+)"',
                           (ROOT/'knowledge'/'facts.pl').read_text(encoding='utf-8'))
    outbound_prolog=[]
    for path in prolog:
        for index,line in enumerate(path.read_text(encoding='utf-8').splitlines(),1):
            if re.search(r'\b(http_open|http_get|http_post|tcp_connect|udp_send|open_socket)\s*\(',line):
                outbound_prolog.append({'file':path.relative_to(ROOT).as_posix(),'line':index})
    save('static-inventory.json',{
        'files':{group:[p.relative_to(ROOT).as_posix() for p in paths] for group,paths in
                 [('html',html),('css',css),('javascript',javascript),('runtime_python',python),('prolog',prolog)]},
        'literal_external_html_js_resources':resources,'external_css_resources':css_external,
        'fetch_calls':calls,'runtime_http_client_imports':external_imports,
        'prolog_outbound_call_candidates':outbound_prolog,
        'source_hyperlinks':{'count':len(source_urls),'domains':dict(Counter(urlparse(url).hostname for url in source_urls))},
        'project_ontology_files':[p.relative_to(ROOT).as_posix() for p in (ROOT/'ontology').rglob('*') if p.is_file() and p.suffix in {'.owl','.rdf','.ttl'}],
        'note':'Static scan plus manual review; dynamic source hyperlinks are not resource downloads. No claim of whole-system packet capture.'})


def components(workspace):
    assert os.environ.get('OFFLINE_AUDIT_GUARD_ACTIVE') == '1'
    def external_tcp():
        with socket.socket() as connection:
            connection.settimeout(1)
            connection.connect(('198.51.100.1', 80))
    attempts = []
    for action, call in [
        ('external_tcp', external_tcp),
        ('external_dns', lambda: socket.getaddrinfo('offline-audit.example.invalid', 443)),
    ]:
        try:
            call()
        except PermissionError:
            attempts.append(action)
        else:
            raise AssertionError('Network guard negative control failed: '+action)

    import sqlite3
    import networkx as nx
    from owlready2 import World, Thing, DataProperty, FunctionalProperty, sync_reasoner
    from pyswip import Prolog
    from sklearn.tree import DecisionTreeClassifier
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    assert list(Prolog().query('X is 2 + 3')) == [{'X': 5}]
    db_path = workspace/'probe.sqlite3'
    with sqlite3.connect(db_path) as db:
        db.execute('CREATE TABLE probe (value TEXT)')
        db.execute('INSERT INTO probe VALUES (?)', ('synthetic offline probe',))
        db.commit()
    with sqlite3.connect(db_path) as db:
        assert db.execute('SELECT value FROM probe').fetchone()[0] == 'synthetic offline probe'

    world = World()
    onto = world.get_ontology('http://example.invalid/offline-audit.owl#')
    with onto:
        class Sample(Thing):
            pass
        class flag(DataProperty, FunctionalProperty):
            range = [bool]
        class Classified(Sample):
            equivalent_to = [Sample & flag.value(True)]
    individual = Sample('synthetic_probe', flag=True)
    owl_path = workspace/'probe.owl'
    onto.save(file=str(owl_path), format='rdfxml')
    assert not list(onto.imported_ontologies)
    restored = World()
    with owl_path.open('rb') as source:
        local = restored.get_ontology('http://example.invalid/offline-audit.owl#').load(fileobj=source)
    assert list(local.classes()) and any(i.name == 'synthetic_probe' for i in local.individuals())
    restored.close()
    reasoner = {'status': 'not_checked'}
    try:
        sync_reasoner(world, debug=0)
        assert Classified in individual.is_a
        reasoner = {'status': 'passed', 'engine': 'bundled HermiT, local Java, synthetic fixture without imports'}
    except Exception as error:
        reasoner = {'status': 'failed', 'error_type': type(error).__name__, 'message': str(error)[:1500]}
    finally:
        world.close()

    assert nx.shortest_path(nx.path_graph(3), 0, 2) == [0, 1, 2]
    assert DecisionTreeClassifier(random_state=0).fit([[0], [1]], [0, 1]).predict([[1]]).tolist() == [1]
    figure = Figure()
    FigureCanvasAgg(figure)
    figure.subplots().plot([0, 1], [0, 1])
    png = workspace/'probe.png'
    figure.savefig(png)
    assert png.read_bytes().startswith(b'\x89PNG')
    pip = subprocess.run([sys.executable, '-m', 'pip', 'check'], capture_output=True, text=True, timeout=60)
    assert pip.returncode == 0, pip.stdout+pip.stderr
    swipl = subprocess.run(['C:/Tools/swipl/bin/swipl.exe', '--version'], capture_output=True, text=True, timeout=15)
    java = subprocess.run(['java', '-version'], capture_output=True, text=True, timeout=15)
    packages = ['Flask','pyswip','owlready2','networkx','scikit-learn','matplotlib','pytest','playwright']
    result = {'guard_active': True, 'negative_controls_blocked': attempts,
              'python': sys.version, 'python_executable': sys.executable,
              'packages': {p: importlib.metadata.version(p) for p in packages},
              'sqlite': sqlite3.sqlite_version, 'sqlite_file_roundtrip': 'passed',
              'prolog_query': 'passed', 'swipl': swipl.stdout.strip(),
              'owl_local_save_load': 'passed', 'owl_external_imports': 0, 'reasoner': reasoner,
              'java': (java.stderr+java.stdout).strip(),
              'networkx': 'passed', 'sklearn_synthetic_smoke': 'passed', 'matplotlib_local_png': 'passed',
              'pip_check': pip.stdout.strip()}
    save('components.json', result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


def browser(workspace):
    assert os.environ.get('OFFLINE_AUDIT_GUARD_ACTIVE') == '1'
    import ui_stage10
    from ui_stage8 import run
    from playwright.sync_api import Error as BrowserError, expect

    local_requests = 0
    automatic_external = []
    deliberate_external = []
    phase = {'value': 'application'}

    def setup(context):
        def route_request(route):
            nonlocal local_requests
            url = urlparse(route.request.url)
            if url.scheme in {'data','about','blob'}:
                route.continue_()
            elif url.scheme in {'http','https'} and url.hostname in {'127.0.0.1','localhost','::1'}:
                local_requests += 1
                route.continue_()
            else:
                entry={'url':route.request.url,'resource_type':route.request.resource_type}
                (deliberate_external if phase['value']=='probe' else automatic_external).append(entry)
                route.abort('internetdisconnected')
        context.route('**/*', route_request)

    def verify(page, context, base, encounter_id, saved):
        checks = ui_stage10.verify_network(page, context, base, encounter_id, saved)
        # Ontology and evaluation are placeholders, but must also open locally.
        for path in ('/ontology','/evaluation'):
            page.goto(base+path)
            expect(page.locator('h1')).to_be_visible()
        phase['value']='probe'
        target=context.new_page()
        try:
            target.goto('http://198.51.100.1/offline-audit-probe', timeout=10000)
        except BrowserError:
            pass
        else:
            raise AssertionError('External browser negative control unexpectedly succeeded')
        finally:
            target.close()
            phase['value']='application'
        assert deliberate_external and not automatic_external
        page.goto(base+'/diagnosis?encounter='+encounter_id)
        expect(page.locator('#decision-explanation')).to_have_attribute('data-loaded','true',timeout=45000)
        assert context.request.get(base+'/api/encounters/'+encounter_id+'/result').json()==saved
        return checks+['Внешняя сеть заблокирована, отрицательная контрольная попытка браузера отклонена']

    shots=workspace/'screenshots'
    ui_stage10.SHOTS=shots
    # Reserve a local proxy endpoint that refuses connections, without changing OS settings.
    with socket.socket() as proxy:
        proxy.bind(('127.0.0.1', 0))
        port=proxy.getsockname()[1]
        flags=['--disable-background-networking','--disable-component-update','--disable-sync',
               '--no-first-run','--disable-quic',
               f'--proxy-server=http://127.0.0.1:{port}',
               '--proxy-bypass-list=127.0.0.1;localhost;[::1]',
               '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1, EXCLUDE [::1]']
        run(verify_result=verify,screenshots=shots,browser_args=flags,context_setup=setup)
    verification=json.loads((shots/'verification.json').read_text(encoding='utf-8'))
    save('browser-verification.json',verification)
    save('browser-network.json',{'loopback_resource_requests':local_requests,
                               'automatic_external_requests':automatic_external,
                               'deliberate_external_requests_blocked':deliberate_external,
                               'chromium_arguments':flags,'fresh_browser_context':True})


def controller():
    before=hashes()
    inventory()
    (ROOT/'.tmp').mkdir(exist_ok=True)
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    results={}
    try:
        with tempfile.TemporaryDirectory(prefix='offline-audit-',dir=ROOT/'.tmp') as tmp:
            workspace=Path(tmp)
            guard=workspace/'sitecustomize.py'
            guard.write_text('from offline_guard import install\ninstall()\n',encoding='utf-8')
            env=os.environ.copy()
            env['PYTHONPATH']=os.pathsep.join([str(workspace),str(ROOT/'tests'),str(ROOT),env.get('PYTHONPATH','')])
            env['OFFLINE_AUDIT_EVENTS']=str(workspace/'python-events.jsonl')
            env['PYTHONIOENCODING']='utf-8'
            env['PIP_DISABLE_PIP_VERSION_CHECK']='1'
            env['MPLBACKEND']='Agg'
            steps={
                'components':[sys.executable,str(Path(__file__).resolve()),'--worker','components','--workspace',str(workspace)],
                'pytest':[sys.executable,'-m','pytest','-q','-p','no:cacheprovider','--basetemp',str(workspace/'pytest'),'--tb=short'],
                'browser':[sys.executable,str(Path(__file__).resolve()),'--worker','browser','--workspace',str(workspace)],
                'plunit':['C:/Tools/swipl/bin/swipl.exe','-q','-s','tests/api_bridge.pl','-g',
                          "consult('tests/inference.pl'),consult('tests/knowledge_base.pl'),consult('tests/environment.pl'),run_tests",'-t','halt'],
            }
            for name,command in steps.items():
                result=subprocess.run(command,cwd=ROOT,env=env,capture_output=True,timeout=300)
                output=result.stdout.decode('utf-8',errors='replace')+result.stderr.decode('utf-8',errors='replace')
                (EVIDENCE/(name+'.log')).write_text(output,encoding='utf-8')
                results[name]={'exit_code':result.returncode,'log':name+'.log'}
                print(name+': exit '+str(result.returncode),flush=True)
                if result.returncode:
                    print(output[-4500:],flush=True)
            events_path=Path(env['OFFLINE_AUDIT_EVENTS'])
            events=[json.loads(line) for line in events_path.read_text(encoding='utf-8').splitlines()] if events_path.exists() else []
            save('python-network.json',{'blocked_events':events,
                                       'expected_negative_controls':['198.51.100.1','offline-audit.example.invalid']})
    finally:
        after=hashes()
        save('summary.json',{'steps':results,'protected_before':before,'protected_after':after,
                             'protected_unchanged':before==after,
                             'scope':'Process-local Python audit hook and isolated Chromium route/proxy/DNS restrictions; OS adapter/firewall unchanged'})
    assert before==after
    assert results and all(r['exit_code']==0 for r in results.values()),'Offline checks failed; see evidence logs'


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--worker',choices=['components','browser'])
    parser.add_argument('--workspace',type=Path)
    args=parser.parse_args()
    if args.worker=='components':
        components(args.workspace)
    elif args.worker=='browser':
        browser(args.workspace)
    else:
        controller()
