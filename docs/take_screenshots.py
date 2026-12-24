"""Screenshots of the running app. Needs `pip install playwright` and Microsoft Edge; start `python app.py 8611 --no-browser` first."""
from datetime import date, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT, URL = Path(__file__).parents[1], "http://127.0.0.1:8611/"
OUT = ROOT / "docs" / "screenshots"
OUT.mkdir(exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")

    def page(w, h, lang, tab, scheme="light"):
        pg = b.new_context(viewport={"width": w, "height": h}, locale=lang, color_scheme=scheme, device_scale_factor=2).new_page()
        pg.goto(URL + "#" + tab)
        pg.wait_for_selector("main h1")
        pg.wait_for_timeout(400)
        return pg

    pg = page(1280, 1340, "en-US", "plan")
    pg.screenshot(path=OUT / "1_limit.png")
    pg.locator("#notice").evaluate("e => e.remove()")
    pg.wait_for_timeout(100)
    pg.screenshot(path=ROOT / "reports" / "app_plan.png", clip={"x": 30, "y": 72, "width": 1220, "height": 1125})
    pg = page(1280, 1000, "en-US", "nights")
    base = int(pg.inner_text(".lead").split()[-1].strip("."))
    for i, x in enumerate([-0.04, 0.02, -0.01, -0.35, -0.3, -0.22, 0, 0.05, 0.03, -0.4, -0.45, -0.38]):  # example entries
        pg.locator(".tonight input, .weeks input").nth(i).fill(str(round(base * (1 + x))))
    pg.screenshot(path=OUT / "2_nights.png")
    page(1280, 1330, "en-US", "proof").screenshot(path=OUT / "3_proof.png")
    pg = page(1280, 900, "tr-TR", "proof")
    pg.click("text=Resort otelde MILP kuraldan daha iyi mi?")
    pg.wait_for_selector(".reply", timeout=120000)
    pg.locator(".reply summary").click()
    pg.locator(".reply").scroll_into_view_if_needed()
    pg.screenshot(path=OUT / "4_question_tr.png")
    page(390, 844, "tr-TR", "plan", "dark").screenshot(path=OUT / "5_phone_tr_dark.png")
    pg = page(1280, 860, "tr-TR", "plan")
    pg.click("#notice .btn")
    for k, v in dict(rooms=40, price=2500, show=80, walk=4000).items():
        pg.fill("#s_" + k, str(v))
    pg.screenshot(path=OUT / "6_setup_tr.png")
    b.close()
