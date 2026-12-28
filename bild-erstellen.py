# Öffnet kurs-anzeige.html in einem unsichtbaren Browser und speichert sie als kurse.png
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ordner = Path(__file__).resolve().parent
key = re.sub(r"[^A-Za-z0-9]", "", os.environ.get("ALPHA_VANTAGE_KEY", ""))
if not key:
    sys.exit("Es fehlt das Secret ALPHA_VANTAGE_KEY (Settings > Secrets and variables > Actions).")

html = (ordner / "kurs-anzeige.html").read_text(encoding="utf-8")
if 'const ETF_KEY = "";' not in html:
    sys.exit("Bitte kurs-anzeige.html OHNE eingetragenen Key hochladen.")
seite = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "anzeige.html"
seite.write_text(html.replace('const ETF_KEY = "";', f'const ETF_KEY = "{key}";', 1), encoding="utf-8")

with sync_playwright() as p:
    # Das Programm läuft nicht auf einer Webseite, deshalb darf es alle Kursquellen direkt abfragen
    browser = p.chromium.launch(channel=os.environ.get("BROWSER_KANAL", "chrome"), args=["--disable-web-security"])
    tab = browser.new_page(viewport={"width": 800, "height": 480})
    for versuch in range(3):
        tab.goto(seite.as_uri())
        tab.wait_for_function("laeuft === false", timeout=90_000)
        krypto = tab.evaluate("[...woche, ...jahr].filter(Array.isArray).length")
        etfs = tab.evaluate("etf.filter(Array.isArray).length")
        print(f"Versuch {versuch + 1}: {krypto} von 6 Krypto-Reihen, {etfs} von 3 ETFs")
        if krypto == 6 and etfs == 3:
            break
        if versuch < 2:
            tab.wait_for_timeout(int(os.environ.get("PAUSE_MS", "20000")))
    if krypto == 0:
        sys.exit("Keine Kurse erhalten, das alte Bild bleibt stehen.")
    tab.screenshot(path=str(ordner / "kurse.png"))
    browser.close()
print("kurse.png gespeichert")
