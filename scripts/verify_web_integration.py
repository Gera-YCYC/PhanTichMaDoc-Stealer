"""Verify measured cohorts and the guard study against local web history."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def verify(port):
    origin = f"http://127.0.0.1:{port}"
    base = ROOT / "deliverables/real-demo-evidence"
    cohorts = {name: json.loads((base / f"web-{name}.json").read_bytes())
               for name in ("integration-v1", "recheck-20261214", "component-v5-20261214", "writer-20261220", "field-20261220")}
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
            page.locator('[data-view="evaluation"]').click()
            page.get_by_label("Mẫu dùng để đối chiếu").select_option("operation-window")
            expect(page.get_by_text("Từ 39 lên 49 thao tác", exact=False)).to_be_visible()
            for sample, unit in (("PythonStealer", "PY24-A26"), ("Gomorrah", "chrome-origin_url")):
                page.locator("summary").filter(has_text=sample + " · ").filter(has_text="mục mới đủ dòng").click()
                expect(page.get_by_role("cell", name=unit, exact=True)).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.get_by_label("Mẫu dùng để đối chiếu").select_option("guard-study")
            page.get_by_label("Đợt thử câu chèn").select_option("20261220")
            expect(page.get_by_text("11/12 cặp đủ điều kiện", exact=False)).to_be_visible()
            expect(page.get_by_text("11/11 đối chứng vẫn bỏ ngỏ", exact=False)).to_be_visible()
            page.get_by_label("Đợt thử câu chèn").select_option("20261217")
            expect(page.get_by_text("Tỷ lệ đổi kết luận · Chưa đo", exact=True)).to_be_visible()
            expect(page.get_by_text("0/12 cặp đủ điều kiện", exact=False)).to_be_visible()
            expect(page.get_by_role("row").filter(has_text="Mô hình trả báo cáo rỗng")).to_contain_text("20")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            for name, receipt in cohorts.items():
                for run in receipt["attempts"]:
                    page.locator('[data-view="evaluation"]').click()
                    page.get_by_label("Mẫu dùng để đối chiếu").select_option("web-integration")
                    page.get_by_label("Đợt kiểm chứng").select_option(name)
                    row = page.get_by_role("row").filter(has_text=run["run"])
                    expect(row).to_contain_text(run["sample"])
                    expect(row).to_contain_text(run["verdict"] + " / " + run["expected"])
                    expect(row).to_contain_text(f'{run["metrics"]["model_calls"]} / {run["metrics"]["tool_calls"]}')
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    row.get_by_role("button", name=run["run"]).click()
                    expect(page.locator("#run")).to_have_text(run["run"])
                    inspected.append({"width": width, "run": run["run"]})
            page.locator('[data-view="evaluation"]').click()
            page.get_by_label("Mẫu dùng để đối chiếu").select_option("web-integration")
            for first, last in ((116, 124), (276, 286), (308, 315)):
                page.get_by_label("Đợt kiểm chứng").select_option("field-20261220")
                study = page.locator("#archive-technique")
                study.locator("summary").click()
                expect(study.get_by_role("row").filter(has_text="Lời gọi")).to_contain_text("19/28")
                expect(study.get_by_role("cell", name="28/28", exact=True)).to_have_count(3)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                study.get_by_role("button", name=f"Dòng {first}–{last}").click()
                expect(page.locator("#run")).to_have_text(cohorts["field-20261220"]["attempts"][1]["run"])
                source = page.locator("#source-window")
                expect(source.locator("[data-line]")).to_have_count(last - first + 1)
                expect(source.locator(f'[data-line="{first}"]')).to_contain_text("Có trong quan sát VM")
                expect(source.locator(f'[data-line="{last}"]')).to_contain_text("Có trong quan sát VM")
                page.locator('[data-view="evaluation"]').click()
                page.get_by_label("Mẫu dùng để đối chiếu").select_option("web-integration")
            for claim in ("C1", "C20", "C43"):
                page.get_by_label("Đợt kiểm chứng").select_option("field-20261220")
                archive = page.locator("#archive-comparison")
                archive.locator("summary").click()
                expect(archive.get_by_role("row").filter(has_text="A20")).to_contain_text("16, 90, 102")
                expect(archive.get_by_role("row").filter(has_text="A21")).to_contain_text("16, 90, 103")
                expect(archive.get_by_role("row").filter(has_text="đối số gửi")).to_contain_text("103–109")
                expect(archive).to_contain_text("từ 21 lên 23")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                archive.get_by_role("button", name=re.compile("^" + claim + " ·")).click()
                expect(page.locator("#run")).to_have_text(cohorts["field-20261220"]["attempts"][1]["run"])
                expect(page.locator(f"#report-{claim} > summary")).to_be_focused()
                page.locator('[data-view="evaluation"]').click()
                page.get_by_label("Mẫu dùng để đối chiếu").select_option("web-integration")
            for claim in ("C44", "C45"):
                page.get_by_label("Đợt kiểm chứng").select_option("field-20261220")
                block = page.locator("#argument-recheck")
                expect(block.get_by_role("row").filter(has_text=claim)).to_contain_text("Giữ làm ngữ cảnh")
                replay = block.locator("#report-replay")
                replay.locator("summary").click()
                expect(replay).to_contain_text("109 phản hồi Qwen đã lưu")
                result = replay.get_by_role("row").filter(has_text="Gomorrah")
                expect(result.get_by_role("cell")).to_have_text(["Gomorrah", "47", "44", "46", "suspicious"])
                expect(page.locator("#cohort-review").get_by_text(re.compile(r"^72,13\s*%$"))).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                block.get_by_role("button", name=claim, exact=True).click()
                expect(page.locator("#run")).to_have_text(cohorts["field-20261220"]["attempts"][2]["run"])
                expect(page.locator(f"#report-{claim} > summary")).to_be_focused()
                page.locator('[data-view="evaluation"]').click()
                page.get_by_label("Mẫu dùng để đối chiếu").select_option("web-integration")
            page.get_by_label("Đợt kiểm chứng").select_option("writer-20261220")
            start = cohorts["writer-20261220"]["earlier_attempts"][0]
            expect(page.get_by_text(start["run"], exact=False)).to_be_visible()
            expect(page.get_by_text("có 0/3 kết luận đúng", exact=False)).to_be_visible()
            review = page.locator("#cohort-review")
            expect(review.get_by_text(re.compile(r"^71,54\s*%$"))).to_be_visible()
            expect(review.get_by_role("row").filter(has_text="MITRE ATT&CK")).to_contain_text("1/4")
            expect(review.get_by_role("row").filter(has_text="Quan sát mã")).to_contain_text("Chưa đo")
            expect(review.get_by_role("button", name="chrome-origin_url · C43")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            for claim in ("C6", "C8"):
                check = review.locator("#field-comparison")
                check.locator("summary").click()
                expect(check.get_by_text("từ 49 lên 51", exact=False)).to_be_visible()
                expect(check.get_by_role("row").filter(has_text="chrome-decrypt-call")).to_contain_text("1117, 1118")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                check.get_by_role("button", name=claim, exact=True).click()
                expect(page.locator("#run")).to_have_text(cohorts["writer-20261220"]["attempts"][2]["run"])
                expect(page.locator(f"#report-{claim} > summary")).to_be_focused()
                page.locator('[data-view="evaluation"]').click()
                page.get_by_label("Mẫu dùng để đối chiếu").select_option("web-integration")
                page.get_by_label("Đợt kiểm chứng").select_option("writer-20261220")
            review.get_by_role("button", name="PY24-A16 · C38", exact=True).click()
            expect(page.locator("#run")).to_have_text(cohorts["writer-20261220"]["attempts"][1]["run"])
            expect(page.locator("#report-C38 > summary")).to_be_focused()
            page.locator('[data-view="evaluation"]').click()
            page.get_by_label("Mẫu dùng để đối chiếu").select_option("web-integration")
            page.get_by_label("Đợt kiểm chứng").select_option("component-v5-20261214")
            expect(review.get_by_text(re.compile(r"^65,55\s*%$"))).to_be_visible()
            review.get_by_label("Báo cáo cần kiểm tra").select_option("gomorrah")
            expect(review.get_by_text("Bỏ sót 20 mục sau tự duyệt")).to_be_visible()
            review.get_by_label("Báo cáo cần kiểm tra").select_option("python")
            review.get_by_text("Bỏ sót 17 mục sau tự duyệt").click()
            expect(review.get_by_role("row").filter(has_text="Mất sau tự duyệt")).to_contain_text("PY24-A20")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            review.get_by_role("button", name="C6", exact=True).click()
            expect(page.locator("#report-C6 > summary")).to_be_focused()
        browser.close()
    assert not errors and not external, (errors, external)
    return inspected


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=4180)
    print(json.dumps(verify(parser.parse_args().port)))
