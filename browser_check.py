"""Run with Playwright installed and FINORA_BROWSER set to Chromium or Edge."""
import contextlib
import io
import os
import tempfile
import threading
from pathlib import Path
from time import perf_counter

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import create_app

def main():
    with tempfile.TemporaryDirectory() as tmp:
        output=io.StringIO()
        with contextlib.redirect_stdout(output):
            app=create_app(Path(tmp)/"work.sqlite")
        passwords=dict(line.split() for line in output.getvalue().splitlines())
        server=make_server("127.0.0.1",0,app)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.getenv("FINORA_BROWSER"),args=["--disable-gpu"])
                p=browser.new_page(viewport={"width":1440,"height":1024})
                errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
                out=Path("outputs/screenshots");out.mkdir(parents=True,exist_ok=True)
                p.goto(f"http://127.0.0.1:{server.server_port}")
                now=perf_counter()
                p.get_by_role("button",name="Explore as executive viewer").click()
                p.get_by_text("Trading performance").wait_for()
                print(f"Executive sign-in to rendered chart {(perf_counter()-now)*1000:.1f} ms")
                p.locator(".month-hit").last.click()
                p.get_by_role("heading",name="Revenue bridge").wait_for()
                assert p.locator("#start").input_value()=="2025-12"
                p.locator("#start").select_option("2025-01")
                p.get_by_role("heading",name="Revenue bridge").wait_for()
                views={"Executive overview":"Trading performance","Financial statements":"Income statement",
                       "Profitability":"Segment profitability","Working capital":"Cash conversion",
                       "Budget workbench":"Budget register","Variance review":"Revenue bridge",
                       "Rolling forecast":"Twelve-month outlook","Scenario studio":"Modeled outcomes",
                       "Consolidation":"Consolidation bridge","Journal explorer":"Journal lines"}
                for name,heading in views.items():
                    p.locator("nav").get_by_role("button",name=name,exact=True).click()
                    p.get_by_role("heading",name=heading,exact=True).wait_for()
                    if name=="Scenario studio":
                        p.get_by_label("Starting case").select_option("Conservative")
                        p.get_by_text("-$343,204",exact=True).first.wait_for()
                        p.get_by_label("Starting case").select_option("Baseline")
                        p.get_by_text("-$343,204",exact=True).first.wait_for(state="hidden")
                    p.screenshot(path=out/(name.lower().replace(" ","-")+".png"),full_page=True)
                p.get_by_role("button",name="Sign out").click()
                def login(user):
                    p.locator("#user").select_option(user)
                    p.locator("#password").fill(passwords[user])
                    p.get_by_role("button",name="Sign in",exact=True).click()
                    p.get_by_role("heading",name="Trading performance").wait_for()
                login("owner")
                p.get_by_role("button",name="Budget workbench").click()
                p.locator("#planmonth").fill("2025-12")
                p.get_by_role("button",name="Create draft").click()
                p.get_by_role("button",name="Submit for review").click()
                p.get_by_role("heading",name="Version 1 · Submitted").wait_for()
                p.get_by_role("button",name="Sign out").click()
                login("controller")
                p.get_by_role("button",name="Budget workbench").click()
                p.get_by_role("button",name="Open",exact=True).click()
                p.get_by_label("Controller comment").fill("Reviewed December drivers")
                p.get_by_role("button",name="Approve",exact=True).click()
                p.get_by_role("heading",name="Version 1 · Approved").wait_for()
                p.screenshot(path=out/"budget-workbench.png",full_page=True)
                p.get_by_role("button",name="Variance review").click()
                p.get_by_role("heading",name="Actual versus approved revisions").wait_for()
                p.get_by_role("table").last.get_by_text("2025-12",exact=True).wait_for()
                p.get_by_role("button",name="Audit history").click()
                p.get_by_text("Approve",exact=True).wait_for()
                p.screenshot(path=out/"audit-history.png",full_page=True)
                p.set_viewport_size({"width":390,"height":844})
                p.get_by_role("button",name="Executive overview").click()
                p.get_by_text("Trading performance").wait_for()
                assert p.evaluate("document.documentElement.scrollWidth === window.innerWidth")
                p.screenshot(path=out/"executive-mobile.png",full_page=True)
                assert not errors,errors
                browser.close()
        finally:
            server.shutdown();thread.join()

if __name__=="__main__":main()
