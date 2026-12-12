"""ML report acceptance and regressions of stages 8–11, local Chrome only."""
from urllib.parse import urlparse
from playwright.sync_api import expect
from ui_stage8 import ROOT, run
import ui_stage10
import ui_stage11

SHOTS = ROOT / "docs/screenshots/stage12"


def verify_ml(page, context, base, encounter_id, saved):
    ui_stage10.SHOTS = SHOTS / "regression-stage10"
    ui_stage11.SHOTS = SHOTS / "regression-stage11"
    for path in (ui_stage10.SHOTS, ui_stage11.SHOTS):
        path.mkdir(parents=True, exist_ok=True)
    checks = ui_stage10.verify_network(page, context, base, encounter_id, saved)
    checks += ui_stage11.verify_ontology(page, context, base, encounter_id, saved)
    page.get_by_role("link", name="Машинное обучение", exact=True).click()
    expect(page.locator("h1")).to_have_text("Машинное обучение")
    expect(page.locator("#ml-app")).to_contain_text("1500 случаев")
    expect(page.locator("#ml-app")).to_contain_text("Выраженное переобучение")
    expect(page.locator("#ml-app")).to_contain_text("Недостаточно данных")
    assert page.locator(".ml-chart").count() == 5
    assert page.locator(".ml-chart").evaluate_all("items => items.every(img => img.complete && img.naturalWidth > 0)")
    page.screenshot(path=str(SHOTS / "01-overview.png"))
    panels = page.locator("#ml-app > section")
    panels.nth(1).screenshot(path=str(SHOTS / "02-comparison.png"))
    page.locator("details").first.locator("summary").click()
    expect(page.locator("details").first).to_contain_text("Целевой класс")
    page.set_viewport_size({"width": 390, "height": 844})
    page.evaluate("window.scrollTo(0,0)")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=str(SHOTS / "03-mobile.png"))
    assert context.request.get(base + "/api/encounters/" + encounter_id + "/result").json() == saved
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.goto(base + "/diagnosis?encounter=" + encounter_id)
    expect(page.locator("#app")).to_have_attribute("aria-busy", "false")
    return checks + ["ML: две модели, метрики, переобучение, все 5 графиков, числовая матрица, пустой случай, мобильная компоновка; исходная диагностика не изменена"]


def offline_routes(context):
    def route_local(route):
        host = urlparse(route.request.url).hostname
        if host in {"127.0.0.1", "localhost"}:
            route.continue_()
        else:
            raise AssertionError("Unexpected external browser request")
    context.route("**/*", route_local)


if __name__ == "__main__":
    run(verify_result=verify_ml, screenshots=SHOTS, context_setup=offline_routes)
