"""Real hybrid UI on saved snapshots, illustrative real cases and stages 8–12 regressions."""
import json
from playwright.sync_api import expect
from ui_stage8 import ROOT, run
import ui_stage12

SHOTS = ROOT / "docs/screenshots/stage13"


def verify_hybrid(page, context, base, encounter_id, saved):
    ui_stage12.SHOTS = SHOTS / "regression-stage12"
    ui_stage12.SHOTS.mkdir(parents=True, exist_ok=True)
    checks = ui_stage12.verify_ml(page, context, base, encounter_id, saved)
    page.get_by_role("link", name="Сопоставить с ML", exact=True).click()
    expect(page.locator("#hybrid-app")).to_have_attribute("aria-busy", "false", timeout=45000)
    expect(page.locator("#hybrid-safety")).to_contain_text("Требуется неотложная оценка")
    expect(page.locator("#hybrid-context")).to_contain_text("Исторический результат не изменён")
    expect(page.locator("#hybrid-ml")).to_contain_text("Низкое качество")
    expect(page.locator("#hybrid-ml")).to_contain_text("0.1833")
    assert page.locator(".hybrid-table tbody tr").count() == 15
    page.screenshot(path=str(SHOTS / "01-saved-safety.png"))
    assert context.request.get(base + "/api/encounters/" + encounter_id + "/result").json() == saved
    examples = json.loads((ROOT / "docs/hybrid-stage13-results/examples.json").read_text(encoding="utf-8"))

    def submit(data):
        page.locator("#hybrid-input").fill(json.dumps(data, ensure_ascii=False))
        page.get_by_role("button", name="Сопоставить Prolog и ML", exact=True).click()
        expect(page.locator("#hybrid-app")).to_have_attribute("aria-busy", "false", timeout=45000)
        expect(page.locator("#hybrid-error")).to_be_hidden()

    submit(examples["agreement"]["input"])
    expect(page.locator("#hybrid-app")).to_contain_text("Совпадение с лидирующей гипотезой")
    page.screenshot(path=str(SHOTS / "02-agreement.png"))
    submit(examples["disagreement"]["input"])
    expect(page.locator("#hybrid-app")).to_contain_text("Расхождение")
    page.locator("#hybrid-comparison").screenshot(path=str(SHOTS / "03-disagreement.png"))
    submit({"observations": [{"symptom_id": "cough", "state": "present"}, {"symptom_id": "cough", "state": "absent"}]})
    expect(page.locator("#hybrid-ml")).to_contain_text("Ввод нельзя однозначно представить в ML")
    submit({})
    expect(page.locator("#hybrid-prolog")).to_contain_text("Недостаточно данных")
    expect(page.locator("#hybrid-ml")).to_contain_text("Недостаточно данных")
    page.set_viewport_size({"width": 390, "height": 844})
    page.evaluate("window.scrollTo(0,0)")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=str(SHOTS / "04-mobile.png"))
    page.route("**/api/hybrid/diagnose", lambda route: route.abort())
    page.get_by_role("button", name="Сопоставить Prolog и ML", exact=True).click()
    expect(page.locator("#hybrid-error")).to_be_visible()
    page.unroute("**/api/hybrid/diagnose")
    submit({})
    assert context.request.get(base + "/api/encounters/" + encounter_id + "/result").json() == saved
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.goto(base + "/diagnosis?encounter=" + encounter_id)
    expect(page.locator("#app")).to_have_attribute("aria-busy", "false")
    return checks + ["Гибрид: исходная безопасность, 15 строк Prolog, низкое качество ML, реальные совпадение и расхождение, противоречивый и пустой ввод, мобильный экран, сбой запроса и повтор; история не изменена"]


if __name__ == "__main__":
    run(verify_result=verify_hybrid, screenshots=SHOTS, context_setup=ui_stage12.offline_routes)
