"""Stage 11 browser acceptance, including existing stage 8 workflows."""
from playwright.sync_api import expect
from ui_stage8 import ROOT, run

SHOTS = ROOT / "docs/screenshots/stage11"


def verify_ontology(page, context, base, encounter_id, saved):
    page.goto(base + "/ontology")
    expect(page.locator("h1")).to_have_text("Онтология")
    expect(page.locator(".ontology-entity")).to_have_count(119)
    page.locator("#ontology-query").fill("disease:influenza")
    page.get_by_role("button", name="Найти", exact=True).click()
    expect(page.locator(".ontology-entity")).to_have_count(1)
    page.locator(".ontology-entity > summary").click()
    expect(page.locator(".ontology-entity")).to_contain_text("cdc.gov/flu")
    page.screenshot(path=str(SHOTS / "01-influenza.png"), full_page=True)
    page.locator("#ontology-kind").select_option("class")
    page.locator("#ontology-query").fill("")
    page.get_by_role("button", name="Найти", exact=True).click()
    expect(page.locator(".ontology-entity")).to_have_count(14)
    page.locator(".ontology-entity").filter(has_text="DiseaseStage").first.locator("summary").click()
    page.screenshot(path=str(SHOTS / "02-classes.png"), full_page=True)
    page.locator("#ontology-kind").select_option("object_property")
    page.locator("#ontology-query").fill("causedBy")
    page.get_by_role("button", name="Найти", exact=True).click()
    page.locator(".ontology-entity > summary").click()
    expect(page.locator(".ontology-entity")).to_contain_text("causes")
    page.screenshot(path=str(SHOTS / "03-property.png"))
    page.locator("#ontology-query").fill("нет_совпадений")
    page.get_by_role("button", name="Найти", exact=True).click()
    expect(page.locator("#ontology-app")).to_contain_text("Совпадений нет")
    page.goto(base + "/ontology?kind=individual&q=disease:influenza")
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator(".ontology-entity > summary").click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=str(SHOTS / "04-mobile.png"))
    assert context.request.get(base + "/api/encounters/" + encounter_id + "/result").json() == saved
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.goto(base + "/diagnosis?encounter=" + encounter_id)
    expect(page.locator("#app")).to_have_attribute("aria-busy", "false")
    expect(page.locator(".hypothesis").first).to_be_visible()
    return ["Онтология: поиск, 119 экземпляров, 14 классов, свойства и inverse, источники, пустой поиск, мобильный экран; сохранённый результат не изменён"]


if __name__ == "__main__":
    run(verify_result=verify_ontology, screenshots=SHOTS)
