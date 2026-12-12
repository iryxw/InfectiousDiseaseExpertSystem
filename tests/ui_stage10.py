"""Real browser acceptance of the semantic graph plus all stage 8/9 workflows."""
import json

from playwright.sync_api import expect

from ui_stage8 import ROOT, run
from ui_stage9 import verify_explanations


SHOTS = ROOT / 'docs' / 'screenshots' / 'stage10'


def verify_network(page, context, base, encounter_id, saved):
    checks=verify_explanations(page,context,base,encounter_id,saved,screenshots=SHOTS/'regression-stage9')

    def wait_network():
        expect(page.locator('#network-app')).to_have_attribute('aria-busy','false',timeout=45000)
        expect(page.locator('#network-error')).to_be_hidden()

    page.goto(base+'/network')
    wait_network()
    expect(page.locator('.network-node')).to_have_count(24)
    expect(page.locator('.network-node.selected')).to_have_attribute('data-node-id','disease:influenza')
    expect(page.locator('#network-detail')).to_contain_text('Сезонный грипп')
    expect(page.locator('#network-detail .network-source a[href="https://www.cdc.gov/flu/hcp/clinical-signs/index.html"]').first).to_have_attribute('target','_blank')
    page.locator('#network-edge-labels').check()
    expect(page.locator('.network-edge text').first).to_be_visible()
    page.locator('#network-edge-labels').uncheck()
    page.locator('.network-workspace').screenshot(path=str(SHOTS/'01-influenza-neighborhood.png'))
    cough=page.locator('.network-node[data-node-id="symptom:cough"]')
    cough.press('Enter')
    expect(page.locator('#network-detail h2')).to_have_text('Кашель')
    before_node=cough.get_attribute('transform')
    circle=cough.locator('circle').bounding_box()
    page.mouse.move(circle['x']+circle['width']/2,circle['y']+circle['height']/2)
    page.mouse.down()
    page.mouse.move(circle['x']+circle['width']/2+25,circle['y']+circle['height']/2+20,steps=5)
    page.mouse.up()
    assert cough.get_attribute('transform')!=before_node

    svg=page.locator('#network-svg')
    original=svg.get_attribute('viewBox')
    page.get_by_role('button',name='Увеличить граф').click()
    assert svg.get_attribute('viewBox')!=original
    page.get_by_role('button',name='Вписать',exact=True).click()
    box=svg.bounding_box()
    before=svg.get_attribute('viewBox')
    page.mouse.move(box['x']+8,box['y']+12)
    page.mouse.down()
    page.mouse.move(box['x']+80,box['y']+55,steps=6)
    page.mouse.up()
    assert svg.get_attribute('viewBox')!=before
    page.get_by_role('button',name='Вписать',exact=True).click()

    page.locator('#network-query').fill('COVID')
    page.locator('#network-search').get_by_role('button',name='Найти',exact=True).click()
    page.locator('[data-search-node="disease:covid19"]').click()
    wait_network()
    expect(page.locator('#network-detail h2')).to_have_text('COVID-19')
    page.locator('[data-related="pathogen:sars_cov_2"]').first.click()
    wait_network()
    expect(page.locator('#network-detail h2')).to_have_text('SARS-CoV-2')
    checks.append('SVG-сеть: выбор узла, источники, типы связей, поиск, переход к возбудителю, масштаб и панорамирование')

    page.locator('#network-filter-panel > summary').click()
    for checkbox in page.locator('#network-types input').all():
        checkbox.uncheck()
    page.locator('#network-types input[value=disease]').check()
    page.locator('#network-types input[value=symptom]').check()
    for checkbox in page.locator('#network-relations input').all():
        checkbox.uncheck()
    page.locator('#network-relations input[value=has_symptom]').check()
    page.get_by_role('button',name='Применить фильтры').click()
    wait_network()
    expect(page.locator('.network-node')).to_have_count(55)
    expect(page.locator('.network-edge')).to_have_count(102)
    for checkbox in page.locator('#network-types input').all():
        checkbox.uncheck()
    page.get_by_role('button',name='Применить фильтры').click()
    wait_network()
    expect(page.locator('#network-empty')).to_be_visible()
    page.get_by_role('button',name='Все типы',exact=True).click()
    wait_network()
    expect(page.locator('.network-node')).to_have_count(114)
    page.get_by_role('button',name='Вся сеть',exact=True).click()
    wait_network()
    page.locator('#network-edge-labels').uncheck()
    page.locator('.network-workspace').screenshot(path=str(SHOTS/'02-full-network.png'))
    checks.append('Фильтры объектов/отношений, пустая сеть и полный граф 114 узлов / 194 ребра')

    page.get_by_text('Найти путь между объектами',exact=True).click()
    page.locator('#network-edge-labels').check()
    page.locator('#network-path-from').fill('disease:influenza')
    page.locator('#network-path-to').fill('pathogen:sars_cov_2')
    page.locator('#network-path').get_by_role('button',name='Найти путь').click()
    wait_network()
    expect(page.locator('#network-path-result')).to_contain_text('Длина пути: 3')
    expect(page.locator('.network-node.path-node')).to_have_count(4)
    expect(page.locator('.network-edge.path-edge')).to_have_count(3)
    page.locator('.network-workspace').screenshot(path=str(SHOTS/'03-structural-path.png'))
    page.locator('#network-direction').select_option('out')
    page.locator('#network-path').get_by_role('button',name='Найти путь').click()
    wait_network()
    expect(page.locator('#network-path-result')).to_contain_text('не найден')
    checks.append('Поиск и подсветка структурного пути, учёт направления и отсутствие пути')

    patient_id=saved['input_snapshot']['patient']['id']
    page.get_by_text('Синтетический пациент и обследование',exact=True).click()
    page.locator('#network-patient').select_option(patient_id)
    expect(page.locator('#network-encounter')).to_be_enabled()
    expect(page.locator('#network-detail h2')).to_contain_text('Учебный Пациент Альфа')
    page.locator('#network-encounter').select_option(encounter_id)
    wait_network()
    expected=sum(len(saved['input_snapshot'][key]) for key in ('conditions','observations','labs'))
    expect(page.locator('.network-edge.recorded')).to_have_count(expected)
    expect(page.locator('#network-detail')).to_contain_text('Состояние: неизвестно')
    expect(page.locator('#network-detail')).to_contain_text('Состояние: присутствует')
    page.locator('.network-workspace').screenshot(path=str(SHOTS/'04-synthetic-encounter.png'))
    assert context.request.get(base+'/api/encounters/'+encounter_id+'/result').json()==saved
    checks.append('Явный выбор синтетического среза, сохранение состояний и неизменность результата диагностики')

    page.set_viewport_size({'width':390,'height':844})
    page.goto(base+'/network?focus=disease:covid19')
    wait_network()
    page.locator('#network-svg').scroll_into_view_if_needed()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=str(SHOTS/'05-mobile-network.png'))
    page.set_viewport_size({'width':1440,'height':1000})

    page.route('**/api/network?*',lambda route:route.fulfill(status=503,content_type='application/json',
        body=json.dumps({'error':{'message':'Проверка ошибки загрузки сети'}})))
    page.reload()
    expect(page.locator('#network-error')).to_contain_text('Проверка ошибки загрузки сети')
    page.locator('#network-labels').uncheck()  # Safe even before any graph has loaded.
    page.unroute('**/api/network?*')
    page.locator('#network-retry').click()
    wait_network()
    checks.append('Мобильная сеть без переполнения, ошибка сервиса и повторная загрузка')

    page.goto(base+'/diseases?id=influenza')
    page.get_by_role('link',name='Показать в семантической сети').click()
    wait_network()
    expect(page.locator('.network-node.selected')).to_have_attribute('data-node-id','disease:influenza')
    page.goto(base+'/diagnosis?encounter='+encounter_id)
    expect(page.locator('#decision-explanation')).to_have_attribute('data-loaded','true',timeout=45000)
    assert context.request.get(base+'/api/encounters/'+encounter_id+'/result').json()==saved
    return checks


if __name__=='__main__':
    run(verify_result=verify_network,screenshots=SHOTS)
