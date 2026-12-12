"""Stage 8 workflow plus real browser checks of server-generated explanations."""
from pathlib import Path

from playwright.sync_api import expect

from ui_stage8 import run, ROOT


SHOTS = ROOT / 'docs' / 'screenshots' / 'stage9'


def verify_explanations(page, context, base, encounter_id, saved, screenshots=SHOTS):
    shots = Path(screenshots)
    shots.mkdir(parents=True, exist_ok=True)
    host = page.locator('#decision-explanation')
    expect(host).to_have_attribute('data-loaded', 'true', timeout=45000)
    data = context.request.get(base+'/api/encounters/'+encounter_id+'/explanation').json()
    assert data['source_context'] == 'matching'
    assert data['diagnosis_version'] == saved['result']['version']
    card = page.locator('.hypothesis').first
    expect(card).to_contain_text('полный справочный рейтинг')
    expect(card.locator('.explanation-score')).to_be_visible()
    expect(card.locator('.explanation-features')).to_be_visible()
    expect(card.locator('.explanation-citations a').first).to_be_visible()
    expect(page.locator('.explanation-safety-active')).to_contain_text('Одышка')
    page.locator('.warning').scroll_into_view_if_needed()
    page.screenshot(path=str(shots/'explanation-safety.png'))
    card.locator('.explanation-score').scroll_into_view_if_needed()
    page.screenshot(path=str(shots/'explanation-score.png'))

    card.locator('.explanation-step-link').first.click()
    expect(page.locator('#inference-chain')).to_have_attribute('open','')
    opened = page.locator('.explanation-node details[open]').first
    expect(opened).to_contain_text('Использованные факты')
    expect(opened.locator('.explanation-step-link').first).to_be_visible()
    opened.scroll_into_view_if_needed()
    page.screenshot(path=str(shots/'explanation-chain.png'))
    opened.locator('.explanation-step-link').first.click()
    expect(page.locator('.explanation-node details[open]')).to_have_count(2)

    page.route('**/api/encounters/*/explanation', lambda route: route.fulfill(
        status=503, content_type='application/json', body='{"error":{"message":"Test unavailable"}}'))
    page.reload()
    expect(page.locator('#retry-explanation')).to_be_visible()
    expect(page.locator('.hypothesis').first).to_be_visible()
    assert context.request.get(base+'/api/encounters/'+encounter_id+'/result').json() == saved
    page.unroute('**/api/encounters/*/explanation')
    page.locator('#retry-explanation').click()
    expect(page.locator('#decision-explanation')).to_have_attribute('data-loaded','true',timeout=45000)

    page.set_viewport_size({'width':390,'height':844})
    page.locator('.hypothesis').first.locator('.explanation-score').scroll_into_view_if_needed()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=str(shots/'explanation-mobile.png'))
    page.set_viewport_size({'width':1440,'height':1000})
    assert context.request.get(base+'/api/encounters/'+encounter_id+'/result').json() == saved
    return ['Подробные основания и источники, таблицы вкладов, цепочка и переход к предпосылке',
            'Ошибка объяснений и повторная загрузка сохраняют исходный результат',
            'Подробные объяснения на мобильном экране без переполнения документа']


if __name__ == '__main__':
    run(verify_result=verify_explanations, screenshots=SHOTS)
