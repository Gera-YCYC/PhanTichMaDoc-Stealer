"""Open the three real case journals from their comparison table on the lab machine."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def verify(port):
    origin = f"http://127.0.0.1:{port}"
    receipt = json.loads((ROOT / "deliverables/real-demo-evidence/web-integration-v1.json").read_bytes())
    errors, external, inspected = [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))

        def local(route):
            url = urlsplit(route.request.url)
            if f"{url.scheme}://{url.netloc}" == origin:
                return route.continue_()
            external.append(url.hostname)
            return route.abort()

        page.route("**/*", local)
        page.goto(origin)
        for width in (1280, 390):
            page.set_viewport_size({"width": width, "height": 844})
            for run in receipt["attempts"]:
                page.locator('[data-view="evaluation"]').click()
                page.locator(".evaluation-sample").select_option("web-integration")
                row = page.get_by_role("row").filter(has_text=run["run"])
                expect(row).to_contain_text(run["sample"])
                expect(row).to_contain_text(run["verdict"] + " / " + run["expected"])
                expect(row).to_contain_text(f'{run["metrics"]["model_calls"]} / {run["metrics"]["tool_calls"]}')
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                row.get_by_role("button", name=run["run"]).click()
                expect(page.locator("#run")).to_have_text(run["run"])
                inspected.append({"width": width, "run": run["run"]})
        browser.close()
    assert not errors and not external, (errors, external)
    return inspected


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=4180)
    print(json.dumps(verify(parser.parse_args().port)))
