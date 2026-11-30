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
    scope = json.loads((ROOT / "deliverables/real-demo-evidence/gomorrah-scope-study.json").read_bytes())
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
            inspected = []
            for case in scope["cases"]:
                for site in case["sites"]:
                    page.locator('[data-view="evaluation"]').click()
                    page.locator(".evaluation-sample").select_option("gomorrah")
                    block = page.locator("#scope-study")
                    block.evaluate("(node) => node.open = true")
                    run = case["live"]["run"]
                    claim = next(c for c in site["claims"] if c["kept"] and "scope" in c["text"].lower())
                    row = block.get_by_role("row").filter(has_text=run).filter(has_text=claim["text"])
                    expect(row).to_contain_text(claim["text"])
                    expect(block).to_contain_text("Chấm toàn báo cáo trên 40 mục")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    row.get_by_role("button", name=claim["id"], exact=True).click()
                    expect(page.locator("#run")).to_have_text(run)
                    card = page.locator("#report-" + claim["id"])
                    expect(card).to_be_visible()
                    expect(card).to_contain_text("Nội dung câu xuất hiện trong phản hồi Qwen")
                    excerpt = card.locator(".ref").filter(has_text="(DataProtectionScope)0").first
                    excerpt.get_by_text("Xem đoạn mã đã dẫn", exact=True).click()
                    expect(excerpt.locator("details small")).to_contain_text(case["output_sha256"])
                    expect(excerpt.locator("details pre")).to_contain_text("(DataProtectionScope)0")
                    inspected.append({"run": run, "claim": claim["id"], "line": site["line"]})
            for cid, label in (("C20", "Qwen đối chiếu kỹ thuật ATT&CK"), ("C21", "Bộ phân tích trích thao tác"),
                               ("C39", "Câu về đường truyền đã có trong yêu cầu")):
                claim_card = page.locator("#report-" + cid)
                claim_card.locator("summary").first.click()
                expect(claim_card.get_by_text(label, exact=False)).to_be_visible()
            result["screens"].append({"width": width, "opened": opened, "enum_sites": inspected})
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
