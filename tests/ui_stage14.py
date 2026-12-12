"""Full Chrome regression under loopback-only routing, dead proxy and DNS restrictions."""
import json
import socket
import time
from urllib.parse import urlparse
from playwright.sync_api import Error as BrowserError, expect
from ui_stage8 import ROOT, run
import ui_stage13

SHOTS = ROOT / "docs/screenshots/stage14"
network = {"local_requests": 0, "automatic_external": [], "negative_control_blocked": []}
phase = {"value": "application"}


def setup(context):
    def route_request(route):
        parsed = urlparse(route.request.url)
        if parsed.scheme in {"data", "about", "blob"}:
            route.continue_()
        elif parsed.hostname in {"127.0.0.1", "localhost", "::1"}:
            network["local_requests"] += 1
            route.continue_()
        else:
            key = "negative_control_blocked" if phase["value"] == "probe" else "automatic_external"
            network[key].append({"url": route.request.url, "type": route.request.resource_type})
            route.abort("internetdisconnected")
    context.route("**/*", route_request)


def verify_all(page, context, base, encounter_id, saved):
    ui_stage13.SHOTS = SHOTS / "regression-stage13"
    ui_stage13.SHOTS.mkdir(parents=True, exist_ok=True)
    checks = ui_stage13.verify_hybrid(page, context, base, encounter_id, saved)
    paths = [("patients", "/patients"), ("diagnosis", "/diagnosis?encounter=" + encounter_id),
             ("history", "/history"), ("diseases", "/diseases"), ("disease-card", "/diseases?id=influenza"),
             ("knowledge", "/knowledge"), ("network", "/network"),
             ("ontology", "/ontology?q=disease:influenza"), ("ml", "/ml"),
             ("hybrid", "/hybrid?encounter=" + encounter_id), ("evaluation", "/evaluation")]
    views = []
    for width, height, size in [(1440, 1000, "desktop"), (390, 844, "mobile")]:
        page.set_viewport_size({"width": width, "height": height})
        for index, (name, path) in enumerate(paths):
            start = time.perf_counter()
            response = page.goto(base + path)
            assert response.status == 200
            expect(page.locator("h1")).to_be_visible()
            for selector in ("#app", "#network-app", "#hybrid-app"):
                if page.locator(selector).count():
                    expect(page.locator(selector)).to_have_attribute("aria-busy", "false", timeout=45000)
            if name == "hybrid":
                expect(page.locator("#hybrid-safety")).to_be_visible()
                assert json.loads(page.locator("#hybrid-input").input_value()) == saved["input_snapshot"]
            if name == "ml":
                assert page.locator(".ml-chart").evaluate_all("items=>items.every(img=>img.complete && img.naturalWidth>0)")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (name, size)
            elapsed = (time.perf_counter() - start) * 1000
            page.screenshot(path=str(SHOTS / f"{index+1:02d}-{name}-{size}.png"))
            views.append({"page": name, "viewport": size, "status": response.status, "ready_ms": elapsed})
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.route("**/api/patients?**", lambda route: route.fulfill(status=503, content_type="application/json",
                body=json.dumps({"error": {"code": "storage_unavailable", "message": "Хранилище временно недоступно."}})))
    page.goto(base + "/patients")
    expect(page.locator("#message")).to_contain_text("Хранилище временно недоступно")
    page.screenshot(path=str(SHOTS / "12-storage-error-desktop.png"))
    page.unroute("**/api/patients?**")
    phase["value"] = "probe"
    probe = context.new_page()
    try:
        probe.goto("http://198.51.100.1/stage14-negative-control", timeout=10000)
    except BrowserError:
        pass
    else:
        raise AssertionError("External negative control unexpectedly succeeded")
    finally:
        probe.close()
        phase["value"] = "application"
    assert network["negative_control_blocked"] and not network["automatic_external"]
    assert context.request.get(base + "/api/encounters/" + encounter_id + "/result").json() == saved
    (SHOTS / "page-checks.json").write_text(json.dumps(views, ensure_ascii=False, indent=2), encoding="utf-8")
    page.goto(base + "/diagnosis?encounter=" + encounter_id)
    expect(page.locator("#app")).to_have_attribute("aria-busy", "false")
    return checks + ["Этап 14: все 11 представлений на двух экранах, фактический исторический ввод, обработка ошибки хранилища, блокировка внешней сети и отрицательный контроль"]


if __name__ == "__main__":
    SHOTS.mkdir(parents=True, exist_ok=True)
    with socket.socket() as proxy:
        proxy.bind(("127.0.0.1", 0))
        flags = ["--disable-background-networking", "--disable-component-update", "--disable-sync", "--no-first-run", "--disable-quic",
                 f"--proxy-server=http://127.0.0.1:{proxy.getsockname()[1]}", "--proxy-bypass-list=127.0.0.1;localhost;[::1]",
                 "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1, EXCLUDE [::1]"]
        try:
            run(verify_result=verify_all, screenshots=SHOTS, browser_args=flags, context_setup=setup)
        finally:
            network["chromium_arguments"] = flags
            (SHOTS / "browser-network.json").write_text(json.dumps(network, ensure_ascii=False, indent=2), encoding="utf-8")
