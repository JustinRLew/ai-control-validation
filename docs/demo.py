"""Record the synthetic demo in a clean browser. Run from the repository root."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

dest = Path("docs").resolve()
reason = "Check activity during the two extra days for A102, assign an independent reviewer for A103 and request the missing A104 record."


def cli(*args):
    subprocess.run([sys.executable, "agent.py", *args], check=True)


def capture(page, path, tmp):
    page.goto(path.as_uri())
    cards = page.locator("article")
    box = cards.nth(1).bounding_box()
    page.screenshot(path=dest / "overview.png", clip=dict(
        x=0, y=0, width=1030, height=int(box["y"] + box["height"] + 24)))
    for i in range(3):
        cards.nth(i).screenshot(path=tmp / f"account{i}.png")
    page.locator("header").screenshot(path=tmp / "head.png")
    page.locator("section").screenshot(path=tmp / "counts.png")


def record(page, tmp):
    scenes = [
        ("Population check", "Five accounts. Only four reviews.",
         "Checking only completed reviews would hide the missing record. Start with the full account list.",
         '<pre><span>demo.json  /  account reconciliation</span>\n\nACCOUNTS     REVIEWED BY\n────────     ───────────\nA101         R12\nA102         R18\nA103         A103\n<em>A104         No record</em>\nA105         R12</pre>'),
        ("Assessment", "Two accounts meet the checks.",
         "The policy has all four required fields. Three accounts still need follow-up. The report separates those two questions.",
         '<img src="head.png"><img src="counts.png">'),
        ("Timing", "Removal missed the deadline by two days.",
         "The March 15 decision gave the team until March 20. Ticket IAM-42 closed March 22. Check for activity during the gap.",
         '<img class="card" src="account0.png">'),
        ("Independence", "A103 reviewed its own access.",
         "The reviewer ID matches the account ID. The next step is to request a review from someone authorized and independent.",
         '<img class="card" src="account1.png">'),
        ("Evidence gap", "A104 has no review record.",
         "The account is in scope. Ask for the missing evidence before concluding that the review never happened.",
         '<img class="card" src="account2.png">'),
        ("Human decision", "Return the review for follow-up.",
         "The reviewer records a reason. The local history links that decision to this exact report. Optional model assistance stayed off throughout this run.",
         '<img src="decision.png">')
    ]
    page.set_viewport_size(dict(width=1280, height=720))
    for i, (label, title, detail, visual) in enumerate(scenes):
        slide = tmp / "scene.html"
        slide.write_text(f"""<!doctype html><meta charset="utf-8"><style>
        *{{box-sizing:border-box}}body{{margin:0;background:#0d2d3d;color:white;font-family:Arial,sans-serif}}
        header,footer{{position:absolute;left:56px;right:56px;display:flex;justify-content:space-between;
        color:#9ae6cf;font:bold 17px Arial;letter-spacing:2px}}header{{top:46px}}footer{{bottom:42px}}
        main{{height:720px;display:grid;grid-template-columns:455px 665px;gap:48px;padding:0 56px;align-items:center}}
        h1{{font-size:48px;line-height:1.08;letter-spacing:-1px;margin:22px 0}}
        p{{font-size:24px;line-height:1.43;color:#d8e6eb;margin:0}}b{{color:#81e5c4;font-size:22px}}
        aside{{background:#f2f5f7;padding:22px;border-radius:18px;display:grid;gap:15px;justify-items:center}}
        img{{width:100%;display:block}}img.card{{width:94%}}pre{{background:white;color:#143447;padding:30px;
        width:100%;margin:0;font:23px/1.55 monospace}}span{{color:#116958}}em{{color:#a03d14;font-weight:bold}}
        </style><header>QUARTERLY ACCESS REVIEW<span style="color:white">HARBOR PAYMENTS &nbsp; / &nbsp; Q1 2026</span></header>
        <main><div><b>{label}</b><h1>{title}</h1><p>{detail}</p></div><aside>{visual}</aside></main>
        <footer>SYNTHETIC DEMO<span style="color:white">0{i+1} / 06</span></footer>""", encoding="utf8")
        page.goto(slide.as_uri())
        page.screenshot(path=tmp / f"{i}.png")
    subprocess.run([os.environ.get("FFMPEG", "ffmpeg"), "-loglevel", "error", "-y",
                    "-framerate", "1/6", "-i", str(tmp / "%d.png"), "-vf",
                    "fps=24",
                    "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(dest / "walkthrough.mp4")], check=True)


with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    temp = Path(folder)
    report = temp / "review.json"
    cli("assess", "demo.json", "--out", report)
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME") or shutil.which("google-chrome"))
    tab = browser.new_page(viewport=dict(width=1030, height=2000), device_scale_factor=1.5)
    capture(tab, report.with_suffix(".html"), temp)
    cli("decide", report, "return", "--reviewer", "R22", "--reason", reason, "--db", temp / "demo.sqlite")
    tab.reload()
    top = tab.get_by_role("heading", name="Review history").bounding_box()["y"] - 12
    end = tab.locator("body > footer").bounding_box()["y"]
    tab.screenshot(path=dest / "decision.png", clip=dict(x=35, y=top, width=960, height=int(end-top)))
    shutil.copy(dest / "decision.png", temp)
    record(browser.new_page(), temp)
    browser.close()
