"""Open the recorded reader witnesses in local Chrome at desktop and phone widths."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def verify(port):
    origin = f"http://127.0.0.1:{port}"
    study = json.loads((ROOT / "deliverables/real-demo-evidence/named-reader-study.json").read_bytes())
    clean, malware = study["web"]
    result = {"run": malware["run"], "journal": malware["journal_sha256"], "screens": []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.set_default_timeout(30000)
        errors, external = [], []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        def local_request(route):
            url = urlsplit(route.request.url)
            if f"{url.scheme}://{url.netloc}" != origin:
                external.append(route.request.resource_type)
                return route.abort()
            return route.continue_()
        page.route("**/*", local_request)
        page.goto(origin)
        for width in (1280, 390):
            page.set_viewport_size({"width": width, "height": 844})
            page.locator('[data-view="evaluation"]').click()
            page.locator(".evaluation-sample").select_option("gomorrah")
            section = page.locator("#named-reader-study")
            section.locator("summary").first.click()
            expect(section).to_contain_text(clean["run"])
            expect(section).to_contain_text(malware["run"])
            expect(section).to_contain_text("1103 → 1104 → 1117")
            section.get_by_role("button", name="C3", exact=True).first.click()
            expect(page.locator("#report-C3")).to_be_visible()
            page.locator("#history-filter").fill(malware["run"])
            page.locator("#history button").filter(has_text=malware["run"]).click()
            expect(page.locator("#run")).to_have_text(malware["run"])
            page.locator('[data-view="claims"]').click()
            page.get_by_text("Vì sao báo cáo đưa ra verdict này?", exact=True).click()
            opened = []
            for check in malware["reader_checks"]:
                region = page.locator(f'[data-role-check="{check["role"]}/{check["claim"]}"]')
                region.locator("summary").first.click()
                refs = region.locator(".ref")
                expect(refs).to_have_count(len(check["witnesses"]))
                for i, witness in enumerate(check["witnesses"]):
                    source = refs.nth(i)
                    source.get_by_text("Xem đoạn mã đã dẫn", exact=True).click()
                    expect(source.locator("details small")).to_contain_text(witness["output_sha256"])
                    expect(source.locator("details pre")).to_contain_text(f'→ {witness["line"]} │')
                    opened.append({"claim": check["claim"], "part": witness["part"], "line": witness["line"]})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            result["screens"].append({"width": width, "opened": opened})
        browser.close()
        assert not errors and not external, (errors, external)
    output = ROOT / "evidence/local/named-reader-browser.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=4180)
    print(json.dumps(verify(parser.parse_args().port)))
