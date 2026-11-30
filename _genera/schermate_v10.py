r"""Schermate e testi della v10 (pagine più leggere), adattate da schermate_v9.py.

Metodo: apre un piccolo server locale sulla cartella del sito (i dati si leggono con fetch), poi con Playwright
- fotografa a pagina intera le pagine dell'elenco PAGINE (larghezza 1440 e 390);
- salva il testo e i link di ogni pagina (l'HTML di #contenuto) in _schermate/v10/<cartella>/testi/<nome>.json, anche dopo
  le prove di uso (ricerca, lettera, filtri, «Altre risate»), per confrontare prima e dopo parola per parola;
- con --storie salva anche il solo testo di tutte le storie del sito.
Segnala errori JavaScript e scorrimenti orizzontali. Le immagini vanno in _schermate/v10/<cartella>/ (fuori dal repository):
la cartella è «prima» o «dopo».
USO   python -I _genera/schermate_v10.py prima                 (tutte le pagine dell'elenco)
      python -I _genera/schermate_v10.py dopo risate           (solo le pagine il cui nome contiene «risate»)
      python -I _genera/schermate_v10.py prima --storie        (in più: il testo di tutte le storie)
      python -I _genera/schermate_v10.py prima --head          («prima» ricostruito dal repository: i file cambiati si leggono
                                                                 dall'ultimo commit e quelli nuovi non si vedono; serve se il «prima»
                                                                 non è stato salvato prima delle modifiche)
"""
import functools
import http.server
import json
import os
import socketserver
import subprocess
import sys
import threading

from playwright.sync_api import sync_playwright

SITO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
# (pagina, larghezza, nome)
PAGINE = [
    ("parole.html", 1440, "parole"),
    ("parole.html", 390, "parole_390"),
    ("parole.html?l=c", 1440, "parole_c"),
    ("storia.html?id=tangentopoli-entra-in-aula", 1440, "storia_tangentopoli"),
    ("storia.html?id=tangentopoli-entra-in-aula", 390, "storia_tangentopoli_390"),
    ("storia.html?id=fine-delle-ideologie", 1440, "storia_ideologie"),
    ("storia.html?id=fine-delle-ideologie", 390, "storia_ideologie_390"),
    ("risate.html", 1440, "risate"),
    ("risate.html", 390, "risate_390"),
    ("primevolte.html", 1440, "primevolte"),
    ("primevolte.html", 390, "primevolte_390"),
    ("persone.html", 1440, "persone"),
    ("persona.html?id=camera:p17650", 1440, "persona"),
    ("persona.html?id=camera:p17650", 390, "persona_390"),
    ("percorsi.html", 1440, "percorsi"),
    ("percorso.html?id=prima-repubblica", 1440, "percorso"),
    ("capitolo.html?n=2", 1440, "capitolo2"),
    ("capitolo.html?n=5", 1440, "capitolo5"),
    ("capitolo.html?n=3", 1440, "capitolo3"),
    ("index.html", 1440, "home"),
]


MODIFICATI, NUOVI = set(), set()  # solo con --head


def git(*arg):
    return subprocess.run(["git"] + list(arg), cwd=SITO, capture_output=True).stdout


class Muto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        rel = self.path.split("?")[0].lstrip("/")
        if rel in MODIFICATI:
            dati = git("show", "HEAD:" + rel)
            self.send_response(200)
            self.send_header("Content-Type", self.guess_type(rel))
            self.send_header("Content-Length", str(len(dati)))
            self.end_headers()
            self.wfile.write(dati)
        elif rel in NUOVI:
            self.send_error(404)
        else:
            super().do_GET()


def contenuto(pg):
    return pg.evaluate("document.getElementById('contenuto') ? document.getElementById('contenuto').innerHTML : ''")


def prove_di_uso(pg, nome, snap):
    """Cose che l'utente fa sulla pagina, con un'istantanea del testo dopo ognuna."""
    if nome == "parole":
        pg.fill("#cerca", "tang")
        pg.wait_for_timeout(800)
        snap["cerca_tang"] = pg.inner_html("#suggerimenti")
        pg.fill("#cerca", "zz")
        pg.wait_for_timeout(800)
        snap["cerca_zz"] = pg.inner_html("#suggerimenti")
        pg.fill("#cerca", "qqqx")
        pg.wait_for_timeout(800)
        snap["cerca_vuota"] = pg.inner_html("#suggerimenti")
        pg.fill("#cerca", "")
        for l in ("c", "z", "y", "a", "s"):
            pg.click('#lettere a[data-l="%s"]' % l)
            pg.wait_for_timeout(900)
            snap["lettera_" + l] = pg.inner_html("#n-lett") + pg.inner_html("#elenco")
        snap["url_dopo_lettere"] = pg.url.split("/")[-1]
    if nome == "risate":
        for ep in ("Regno", "Fascismo", "Repubblica", ""):
            pg.click('#f-ris button[data-v="%s"]' % ep)
            pg.wait_for_timeout(900)
            snap["frasi_" + (ep or "tutte")] = pg.inner_html("#frasi-ris") + pg.inner_html("#n-ris")
        for k in range(3):
            if pg.is_visible("#altre-ris"):
                pg.click("#altre-ris")
                pg.wait_for_timeout(1200)
            snap["altre_%d" % k] = pg.inner_html("#frasi-ris") + pg.inner_html("#n-ris")
        pg.click('#f-ris button[data-v="Fascismo"]')
        pg.wait_for_timeout(900)
        for k in range(8):
            if pg.is_visible("#altre-ris"):
                pg.click("#altre-ris")
                pg.wait_for_timeout(500)
        snap["fascismo_tutte"] = pg.inner_html("#frasi-ris") + pg.inner_html("#n-ris") + str(pg.is_visible("#altre-ris"))
        # insulti per decennio: senza filtro e con il filtro
        for dec in ("1840", "1930", "1950", "2020", "1990"):
            pg.click('#f-dec button[data-v="%s"]' % dec)
            pg.wait_for_timeout(900)
            snap["insulti_" + dec] = pg.inner_html("#f-dec") + pg.inner_html("#frasi-ins")
        for testo in ("cretino", "zzzz", ""):
            pg.fill("#cerca-ins", testo)
            pg.wait_for_timeout(1200)
            snap["insulti_filtro_" + (testo or "vuoto")] = pg.inner_html("#frasi-ins")


def main():
    arg = [a for a in sys.argv[1:] if not a.startswith("--")]
    cartella = arg[0] if arg else "prima"
    filtri = arg[1:]
    uscita = os.path.join(SITO, "_schermate", "v10", cartella)
    os.makedirs(os.path.join(uscita, "testi"), exist_ok=True)
    lista = [p for p in PAGINE if not filtri or any(f == p[2] or f in p[2] for f in filtri)]
    if "--head" in sys.argv:
        MODIFICATI.update(git("diff", "--name-only", "HEAD").decode("utf-8").split())
        NUOVI.update(git("ls-files", "--others", "--exclude-standard").decode("utf-8").split())
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Muto, directory=SITO))
    porta = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        try:
            br = p.chromium.launch()
        except Exception:
            br = p.chromium.launch(channel="chrome")
        for pagina, w, nome in lista:
            pg = br.new_page(viewport={"width": w, "height": 900 if w > 500 else 844}, device_scale_factor=1)
            errori = []
            pg.on("pageerror", lambda e: errori.append(str(e)))
            pg.on("console", lambda m: errori.append(m.text) if m.type == "error" else None)
            pg.goto("http://127.0.0.1:%d/%s" % (porta, pagina), wait_until="networkidle")
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(1200)
            alt = pg.evaluate("document.documentElement.scrollHeight")
            for yy in range(0, alt, 700):  # scorre a passi: i grafici che entrano e quelli a passi si disegnano
                pg.evaluate("window.scrollTo(0, %d)" % yy)
                pg.wait_for_timeout(60)
            pg.evaluate("window.scrollTo(0, 0)")
            pg.wait_for_timeout(500)
            pg.screenshot(path=os.path.join(uscita, nome + ".png"), full_page=True)
            snap = {"pagina": contenuto(pg), "titolo": pg.title()}
            if w > 500:
                prove_di_uso(pg, nome, snap)
            alt = pg.evaluate("document.documentElement.scrollHeight")
            largo = pg.evaluate("document.documentElement.scrollWidth")
            snap["errori"] = errori
            with open(os.path.join(uscita, "testi", nome + ".json"), "w", encoding="utf-8") as f:
                json.dump(snap, f, ensure_ascii=False)
            print("%-26s %4d  alto %5d  largo %4d%s  %s" % (nome, w, alt, largo, "  SCORRE DI LATO" if largo > w else "",
                  ("ERRORI: " + " | ".join(errori[:4])[:500]) if errori else ""), flush=True)
            pg.close()
        if "--storie" in sys.argv:
            ids = [s["id"] for s in json.load(open(os.path.join(SITO, "dati", "storie", "indice.json"), encoding="utf-8"))["storie"]]
            tutte, errori = {}, {}
            for sid in ids:
                pg = br.new_page(viewport={"width": 1440, "height": 900})
                e = []
                pg.on("pageerror", lambda x: e.append(str(x)))
                pg.on("console", lambda m: e.append(m.text) if m.type == "error" else None)
                pg.goto("http://127.0.0.1:%d/storia.html?id=%s" % (porta, sid), wait_until="networkidle")
                pg.wait_for_timeout(500)
                tutte[sid] = contenuto(pg)
                if e:
                    errori[sid] = e
                pg.close()
            with open(os.path.join(uscita, "testi", "tutte_le_storie.json"), "w", encoding="utf-8") as f:
                json.dump({"storie": tutte, "errori": errori}, f, ensure_ascii=False)
            print("storie salvate:", len(tutte), "con errori:", len(errori), flush=True)
        br.close()
    srv.shutdown()


if __name__ == "__main__":
    main()
