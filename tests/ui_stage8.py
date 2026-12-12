"""Real Chrome + Flask + Prolog acceptance test; no mocked diagnoses.

Run directly: .venv/Scripts/python.exe tests/ui_stage8.py
Uses a temporary SQLite database, an available local port and installed Chrome.
"""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / 'docs' / 'screenshots'


def run(verify_result=None, screenshots=SHOTS, browser_args=None, context_setup=None):
    shots = Path(screenshots)
    shots.mkdir(parents=True, exist_ok=True)
    (ROOT / '.tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ui-stage8-', dir=ROOT / '.tmp') as tmp:
        db = str(Path(tmp) / 'acceptance.sqlite3')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        base = f'http://127.0.0.1:{port}'
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'utf-8'
        source = ('from app import create_app; '
                  f'create_app({{"DATABASE":{db!r}}}).run(host="127.0.0.1",port={port},debug=False)')
        server = subprocess.Popen([sys.executable, '-c', source], cwd=ROOT, env=env,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        try:
            for _ in range(100):
                try:
                    with urlopen(base + '/patients', timeout=1):
                        break
                except OSError:
                    time.sleep(.1)
            else:
                raise RuntimeError('Test server did not start')
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel='chrome', headless=True, args=browser_args or [])
                context = browser.new_context(viewport={'width':1440,'height':1000}, locale='ru-RU', timezone_id='Europe/Moscow')
                if context_setup is not None:
                    context_setup(context)
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                checks = []

                def visit(path):
                    page.goto(base + path)
                    expect(page.locator('#app')).to_have_attribute('aria-busy','false')
                    expect(page.locator('#message')).to_be_hidden()

                def shot(name, full=False):
                    page.screenshot(path=str(shots / name), full_page=full)

                visit('/patients')
                expect(page.locator('#app')).to_contain_text('Карточек пока нет')
                page.get_by_role('button',name='Новый пациент',exact=True).click()
                page.get_by_label('Вымышленное ФИО',exact=True).fill('Учебный Пациент Альфа (вымышленный)')
                page.get_by_label('Возраст, месяцев').fill('360')
                page.get_by_label('Пол',exact=True).select_option('female')
                page.locator('[name=condition_asthma]').select_option('present')
                page.get_by_label('Подтверждаю: данные вымышленные').check()
                page.get_by_role('button',name='Сохранить карточку').click()
                page.wait_for_url('**/patients?id=*')
                expect(page.locator('#app')).to_contain_text('Учебный Пациент Альфа')
                patient_id = page.url.split('id=')[1]
                checks.append('Создание вымышленного пациента через форму')
                page.get_by_role('button',name='Редактировать',exact=True).click()
                page.get_by_label('Возраст, месяцев').fill('372')
                page.get_by_role('button',name='Сохранить карточку').click()
                expect(page.locator('#app')).to_contain_text('31 год')
                shot('02-patient-card.png')
                checks.append('Редактирование и сохранение возраста и хронических состояний')

                # API only prepares enough synthetic cards to exercise real UI pagination.
                for i in range(11):
                    response=context.request.post(base+'/api/patients',data={'full_name':f'Учебный Пациент Бета {i:02} (вымышленный)','is_synthetic':True})
                    assert response.status == 201
                visit('/patients')
                expect(page.locator('tbody tr')).to_have_count(10)
                page.get_by_role('button',name='Далее',exact=True).click()
                expect(page.locator('tbody tr')).to_have_count(2)
                page.get_by_role('button',name='Назад',exact=True).click()
                expect(page.locator('tbody tr')).to_have_count(10)
                shot('01-patients.png')
                page.get_by_role('textbox',name='Поиск пациентов').fill('Альфа')
                page.get_by_role('button',name='Найти',exact=True).click()
                expect(page.locator('tbody tr')).to_have_count(1)
                checks.append('Поиск и пагинация списка пациентов')

                visit('/diagnosis?patient='+patient_id)
                page.get_by_role('button',name='Создать обследование').click()
                page.wait_for_url('**/diagnosis?encounter=*')
                expect(page.locator('#encounter-form')).to_be_visible()
                encounter_id=page.url.split('encounter=')[1]
                expect(page.locator('[data-symptom=cough] [name=state]')).to_have_value('unknown')
                expect(page.locator('[data-symptom=cough] [name=severity]')).to_be_disabled()
                for symptom in ('fever','cough','dyspnea'):
                    row=page.locator(f'[data-symptom={symptom}]')
                    row.locator('[name=state]').select_option('present')
                    row.locator('[name=severity]').select_option('moderate')
                    row.locator('[name=duration]').fill('48')
                page.locator('[data-symptom=rash] [name=state]').select_option('absent') if page.locator('[data-symptom=rash]').count() else None
                page.locator('[name=age_group]').select_option('adult')
                page.locator('[name=allergy]').select_option('present')
                page.get_by_role('button',name='Добавить результат анализа').click()
                lab=page.locator('.lab-row')
                lab.locator('[name=test]').select_option('sars_cov2_naat')
                lab.locator('[name=specimen]').select_option('respiratory_swab')
                lab.locator('[name=workflow]').select_option('completed')
                lab.locator('[name=value]').select_option('detected')
                lab.locator('[name=quality]').select_option('valid')
                lab.locator('[name=timing]').select_option('reviewed')
                page.get_by_role('button',name='Получить вопросы').click()
                expect(page.locator('#questions li').first).to_be_visible()
                checks.append('Три состояния симптомов, выраженность, длительность, анализ, уточняющие вопросы')
                page.get_by_role('button',name='Сохранить черновик',exact=True).click()
                expect(page.locator('#message')).to_contain_text('Черновик сохранён')
                visit('/diagnosis?encounter='+encounter_id)
                expect(page.locator('[data-symptom=cough] [name=duration]')).to_have_value('48')
                expect(page.locator('.lab-row [name=value]')).to_have_value('detected')
                page.evaluate('window.scrollTo(0,0)')
                shot('03-diagnosis-input.png')
                page.locator('#add-lab').scroll_into_view_if_needed()
                shot('04-laboratory-input.png')
                page.get_by_role('button',name='Выполнить диагностику',exact=True).click()
                expect(page.locator('.hypothesis').first).to_be_visible(timeout=45000)
                expect(page.locator('.warning')).to_contain_text('Требуется неотложная оценка')
                expect(page.locator('.score').first).to_contain_text('учебный балл')
                saved=context.request.get(base+'/api/encounters/'+encounter_id+'/result').json()
                assert saved['result']['clinical_probability'] is False
                assert saved['result']['safety']['priority']=='emergency_assessment'
                checks.append('Реальный вывод Prolog и заметные предупреждения безопасности')
                if verify_result is not None:
                    checks.extend(verify_result(page, context, base, encounter_id, saved))
                page.evaluate('window.scrollTo(0,0)')
                shot('05-saved-result.png')
                page.locator('.hypothesis').first.scroll_into_view_if_needed()
                shot('06-hypothesis-explanation.png')
                visit('/history')
                page.locator('[name=patient]').select_option(patient_id)
                page.locator('[name=from]').fill('2000-01-01')
                page.locator('[name=to]').fill('2100-01-01')
                page.get_by_role('button',name='Применить фильтры').click()
                expect(page.locator('tbody tr')).to_have_count(1)
                shot('07-history.png')
                page.get_by_role('link',name='Открыть результат').click()
                expect(page.locator('.hypothesis').first).to_be_visible()
                assert context.request.get(base+'/api/encounters/'+encounter_id+'/result').json()==saved
                checks.append('История, фильтры по пациенту и датам, открытие неизменного сохранённого результата')

                visit('/diseases')
                page.locator('[name=group]').select_option('respiratory')
                page.get_by_role('button',name='Найти',exact=True).click()
                expect(page.locator('#disease-list .panel')).to_have_count(3)
                shot('08-diseases.png')
                page.get_by_role('link',name='Сезонный грипп',exact=True).click()
                expect(page.locator('#app')).to_contain_text('Возбудители')
                expect(page.locator('.sources a[href="https://www.cdc.gov/flu/hcp/clinical-signs/index.html"]')).to_be_visible()
                shot('09-disease-card.png')
                visit('/knowledge')
                page.locator('#knowledge-file').select_option('inference.pl')
                page.locator('#knowledge-search').fill('hypothesis')
                expect(page.locator('#knowledge-source')).to_contain_text('hypothesis')
                shot('10-knowledge.png')
                checks.append('Справочник с фильтрами, карточки с источниками, просмотр и поиск правил')

                # An unavailable API produces a readable error and retry control.
                page.route('**/api/reference',lambda route:route.fulfill(status=503,content_type='application/json',body=json.dumps({'error':{'message':'Проверка недоступности сервиса'}})))
                page.goto(base+'/patients')
                expect(page.locator('#message')).to_contain_text('Проверка недоступности сервиса')
                expect(page.locator('#retry')).to_be_visible()
                shot('11-service-error.png')
                page.unroute('**/api/reference')
                visit('/patients?q=НичегоНеНайдено')
                expect(page.locator('#app')).to_contain_text('Пациенты не найдены')
                checks.append('Пустой поиск и ошибка сервиса с повторной загрузкой')

                # Imported contradictory observations must survive UI editing.
                imported=context.request.post(base+'/api/patients/'+patient_id+'/encounters',data={
                    'observations':[{'symptom_id':'cough','state':'present'},
                                    {'symptom_id':'cough','state':'absent'}]}).json()
                visit('/diagnosis?encounter='+imported['id'])
                expect(page.locator('[data-symptom=cough]')).to_have_count(2)
                page.get_by_role('button',name='Сохранить черновик',exact=True).click()
                expect(page.locator('#message')).to_contain_text('Черновик сохранён')
                imported_saved=context.request.get(base+'/api/encounters/'+imported['id']).json()
                assert {o['state'] for o in imported_saved['observations'] if o['symptom_id']=='cough'}=={'present','absent'}
                page.get_by_role('button',name='Выполнить диагностику',exact=True).click()
                expect(page.locator('.hypothesis').first).to_be_visible(timeout=45000)
                conflict=context.request.get(base+'/api/encounters/'+imported['id']+'/result').json()
                assert any(h['conflicts'] for h in conflict['result']['ranking'])
                checks.append('Противоречивые импортированные симптомы не теряются при сохранении; конфликт вычисляет Prolog')

                visit('/diagnosis?patient='+patient_id)
                page.get_by_role('button',name='Создать обследование').click()
                page.wait_for_url('**/diagnosis?encounter=*')
                page.get_by_role('button',name='Выполнить диагностику',exact=True).click()
                expect(page.locator('.hypothesis').first).to_be_visible(timeout=45000)
                expect(page.locator('#app')).to_contain_text('Недостаточно данных для обоснованного вывода')
                expect(page.locator('.score strong').first).to_have_text('—')
                checks.append('Пустое обследование сообщает о недостаточности данных, баллы остаются неопределёнными')

                injection_name='<img src=x onerror="window.uiInjected=true"> (вымышленный)'
                injected=context.request.post(base+'/api/patients',data={'full_name':injection_name,'is_synthetic':True}).json()
                visit('/patients?id='+injected['id'])
                expect(page.locator('#app h2').first).to_have_text(injection_name)
                assert not page.locator('#app img').count()
                assert page.evaluate('window.uiInjected') is None
                checks.append('Пользовательский текст экранируется и не исполняется как HTML')

                # Mobile layout has no horizontal page overflow.
                page.set_viewport_size({'width':390,'height':844})
                for path in ('/patients','/diagnosis?encounter='+encounter_id,'/history','/diseases','/knowledge'):
                    visit(path)
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), path
                visit('/diagnosis?encounter='+encounter_id)
                shot('12-mobile-result.png',full=True)
                mobile_draft=context.request.post(base+'/api/patients/'+patient_id+'/encounters',data={}).json()
                visit('/diagnosis?encounter='+mobile_draft['id'])
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.locator('[data-symptom=cough]').scroll_into_view_if_needed()
                shot('13-mobile-input.png')
                checks.append('Мобильная компоновка 390×844, отсутствие горизонтального переполнения пяти разделов')

                # Delete the card through the UI; completed history must survive.
                page.set_viewport_size({'width':1440,'height':1000})
                visit('/patients?id='+patient_id)
                page.get_by_role('button',name='Удалить',exact=True).click()
                page.get_by_role('button',name='Удалить карточку',exact=True).click()
                page.wait_for_url('**/patients')
                visit('/diagnosis?encounter='+encounter_id)
                expect(page.locator('#app')).to_contain_text('Учебный Пациент Альфа')
                assert context.request.get(base+'/api/encounters/'+encounter_id+'/result').json()==saved
                checks.append('Удаление карточки с сохранением исторического результата')
                assert not errors, errors
                report={'checks':checks,'page_errors':errors,'browser':browser.version,'viewports':['1440x1000','390x844'],'database':'Temporary synthetic SQLite; removed after test','result':'passed'}
                (shots/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
                print(json.dumps(report,ensure_ascii=False,indent=2))
                browser.close()
        finally:
            server.terminate()
            server.wait(timeout=15)


if __name__ == '__main__':
    run()
