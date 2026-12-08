r"""g6e - L'immagine di anteprima di ogni storia (og/storie/<id>.png, 1200x630) per i link condivisi su WhatsApp, Facebook, LinkedIn e X.

STILE   «B Grafico» (lo stile approvato): in alto una fascia nera con la riga piccola «vocabolàrio del Parlaménto · <occhiello della storia>» e
        il titolo del primo grafico della storia in bianco e grassetto (al massimo due righe: il corpo si riduce finche' sta tutto);
        sotto, su bianco, la foto di quel grafico; in fondo un filo rosso. Caratteri e colori sono quelli del sito
        (Alegreya Sans da css/caratteri.css; inchiostro #15181C, rosso #D2281F).
        Se una storia non ha grafici disegnabili (o la foto non riesce) l'immagine non resta vuota: nella fascia c'e' il titolo della
        storia e sul bianco, in grande, il sottotitolo.
FONTE E METODO
  - Il programma avvia da solo un piccolo server locale sulla cartella del sito (python -I -m http.server, solo 127.0.0.1) e lo spegne alla fine.
  - Con Playwright (Chromium) apre storia/<id>/ a 1200 px di larghezza, aspetta che i grafici siano disegnati e fotografa il primo
    elemento «figure svg» (scala 2, per il testo nitido). Poi compone l'immagine con HTML e CSS, la fotografa a scala 2 e la riduce
    a 1200x630 con Pillow; infine riduce i colori a una tavolozza (senza perdere leggibilita') per stare sotto 200 KB.
  - Nessun testo e' inventato: il titolo e' quello del grafico (o della storia), preso da dati/storie/<id>.json e dalla pagina stessa.
  - Riprende da dove si e' fermato: salta le immagini che ci sono gia' e la cui storia (occhiello, titolo, sottotitolo, grafici) non e'
    cambiata dall'ultima volta (l'impronta di ogni storia sta in _genera/cache/immagini_storie.json, fuori dal sito). --tutte le rifa' tutte.
USO     python -I _genera/g6e_immagini_storie.py                 le immagini che mancano
        python -I _genera/g6e_immagini_storie.py --tutte         rifa' tutte le immagini
        python -I _genera/g6e_immagini_storie.py --solo id1,id2  solo queste storie (le rifa' comunque)
        (serve Playwright con Chromium e Pillow; va lanciato dopo g6d e g5)
"""
import asyncio
import hashlib
import io
import json
import os
import re
import socket
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import *  # noqa

USCITA = os.path.join(SITO, "og", "storie")
IMPRONTE = os.path.join(CACHE, "immagini_storie.json")
STILE = "B1"  # da cambiare se cambia l'aspetto dell'immagine: tutte le immagini si rifanno
INCHIOSTRO, ROSSO = "#15181C", "#D2281F"
OBIETTIVO = 190_000  # byte: sotto i 200 KB
PARALLELE = 4

# la pagina che si fotografa: fascia nera in alto (170 px), area bianca (450 px), filo rosso (10 px)
CSS = """<link rel="stylesheet" href="css/caratteri.css"><style>
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1200px;height:630px;overflow:hidden;background:#fff;font-family:"Alegreya Sans",sans-serif;color:%(i)s}
.fascia{background:%(i)s;color:#fff;padding:0 48px;height:170px;display:flex;flex-direction:column;justify-content:center}
.fascia .m{font-size:22px;font-weight:400;opacity:.85;margin-bottom:8px;white-space:nowrap;overflow:hidden}
.fascia h1{font-size:44px;line-height:1.08;font-weight:800;text-wrap:balance}
.g{height:460px;display:flex;align-items:center;justify-content:center;padding:14px 40px 24px;border-bottom:10px solid %(r)s}
.g img{max-width:100%%;max-height:100%%}
.s{font-size:54px;line-height:1.16;font-weight:400;max-width:1104px;text-wrap:balance}
</style>""" % {"i": INCHIOSTRO, "r": ROSSO}

JS_ADATTA = """async (modo) => {
  await Promise.all([document.fonts.load('800 40px "Alegreya Sans"'), document.fonts.load('400 22px "Alegreya Sans"')]);
  await document.fonts.ready;
  const adatta = (el, max, min, righe, alto) => {
    let s = max;
    for (; s >= min; s--) {
      el.style.fontSize = s + "px";
      const lh = parseFloat(getComputedStyle(el).lineHeight);
      const ok = righe ? el.getBoundingClientRect().height <= lh * righe + 1 : el.getBoundingClientRect().height <= alto;
      if (ok && el.scrollWidth <= el.clientWidth + 1) return [s, true];
    }
    return [min, false];
  };
  const h = document.querySelector("h1");
  let r = adatta(h, 46, 30, 2);
  // ancora troppo lungo a 30 px: si toglie qualche parola in fondo e si mettono i puntini (da registrare nel rapporto)
  let tagliato = false;
  if (!r[1]) {
    const parole = h.textContent.split(" ");
    while (parole.length > 3 && !r[1]) { parole.pop(); h.textContent = parole.join(" ").replace(/[,;:.\\s]+$/, "") + "…"; r = adatta(h, 30, 30, 2); }
    tagliato = true;
  }
  let sott = null;
  const s = document.querySelector(".s");
  if (s) sott = adatta(s, 60, 26, 0, 410);
  const m = document.querySelector(".m");
  return { corpo: r[0], entra: r[1], tagliato, sott, riga: m.scrollWidth <= m.clientWidth + 1 };
}"""


def impronta(S):
    t = json.dumps([STILE, S.get("occhiello"), S.get("titolo"), S.get("sottotitolo"), S.get("grafici")], ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(t.encode("utf-8")).hexdigest()[:16]


def porta_libera():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def avvia_server():
    porta = porta_libera()
    srv = subprocess.Popen([sys.executable, "-I", "-m", "http.server", str(porta), "--bind", "127.0.0.1"], cwd=SITO,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", porta), timeout=0.2).close()
            return srv, "http://127.0.0.1:%d/" % porta
        except OSError:
            time.sleep(0.1)
    srv.kill()
    raise SystemExit("g6e: il server locale non parte")


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def html_immagine(occhiello, titolo, foto_b64, sottotitolo):
    riga = '<div class="m">vocabolàrio del Parlaménto · %s</div>' % esc(occhiello)
    if foto_b64:
        giu = '<div class="g"><img alt="" src="data:image/png;base64,%s"></div>' % foto_b64
    else:
        giu = '<div class="g"><p class="s">%s</p></div>' % esc(sottotitolo)
    return CSS + '<div class="fascia">%s<h1>%s</h1></div>%s' % (riga, esc(titolo), giu)


def salva_png(png_grande, percorso):
    """Riduce a 1200x630 e a una tavolozza di colori, finche' il file sta sotto l'obiettivo. Ritorna i byte."""
    from PIL import Image
    im = Image.open(io.BytesIO(png_grande)).convert("RGB").resize((1200, 630), Image.LANCZOS)
    for n in (256, 128, 64, 48, 32):
        q = im.quantize(colors=n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        buf = io.BytesIO()
        q.save(buf, "PNG", optimize=True)
        if buf.tell() <= OBIETTIVO:
            break
    with open(percorso, "wb") as f:
        f.write(buf.getvalue())
    return buf.tell(), n


async def foto_grafico(ctx, base, sid):
    """Titolo e foto (PNG) del primo grafico disegnato della storia, oppure (None, None, motivo)."""
    pg = await ctx.new_page()
    errori = []
    pg.on("pageerror", lambda e: errori.append(str(e)))
    try:
        await pg.goto(base + "storia/%s/" % sid, wait_until="networkidle")
        # i grafici si disegnano solo quando arrivano in vista: si scorre una tavola alla volta e si prende la prima che ha un grafico
        await pg.wait_for_timeout(600)
        tavole = await pg.query_selector_all(".tav-storia")
        for t in tavole:
            await t.scroll_into_view_if_needed()
            await pg.wait_for_timeout(700)
            svgs = await t.query_selector_all("figure svg")
            barre = await t.query_selector("figure table.barre")  # le barre orizzontali sono una tabella HTML, non un disegno SVG
            if not svgs and not barre:
                continue  # tabella di dati o segnaposto: si passa alla tavola dopo
            # piu' grafici piccoli affiancati (piccoli multipli): in un'anteprima si leggono male, si passa alla tavola dopo
            # (scelta del coordinatore dopo aver visto le immagini, 8/12/2026)
            if not barre and len(svgs) > 1:
                continue
            bersaglio = barre if barre else svgs[0]
            riempito = await bersaglio.evaluate("e => e.querySelectorAll('path,rect,circle,line,text,i,td').length")
            box = await bersaglio.bounding_box()
            if not riempito or not box or box["width"] < 200 or box["height"] < 80:
                continue
            # il titolo pulito sta nell'attributo data-titolo dell'area del grafico (il testo del titolo nella pagina porta anche «Tav. I»)
            tit = await t.evaluate("e => { const a = e.querySelector('[data-titolo]'); return a ? a.dataset.titolo.replace(/ +/g, ' ').trim() : ''; }")
            return tit, await bersaglio.screenshot(), None
        return None, None, "nessun grafico disegnato (solo tabelle o segnaposti)"
    except Exception as e:
        return None, None, "errore: %s" % str(e)[:80]
    finally:
        await pg.close()


async def una(sem, br, ctx_foto, base, S, rapporto, impronte):
    import base64
    sid = S["id"]
    async with sem:
        tit, foto, motivo = await foto_grafico(ctx_foto, base, sid)
        titolo = tit or S["titolo"]
        h = html_immagine(S.get("occhiello") or "", titolo, base64.b64encode(foto).decode() if foto else "", S.get("sottotitolo") or "")
        ctx = await br.new_context(viewport={"width": 1200, "height": 630}, device_scale_factor=2)
        pg = await ctx.new_page()
        try:
            await pg.goto(base + "robots.txt")  # stessa origine del sito: serve ai caratteri
            await pg.set_content("<!doctype html><html lang='it'><head><meta charset='utf-8'><base href='%s'></head><body>%s</body></html>" % (base, h))
            esito = await pg.evaluate(JS_ADATTA)
            png = await pg.screenshot(clip={"x": 0, "y": 0, "width": 1200, "height": 630})
        finally:
            await ctx.close()
        byte, colori = salva_png(png, os.path.join(USCITA, sid + ".png"))
        impronte[sid] = impronta(S)
        rapporto.append((sid, "grafico" if foto else "SENZA GRAFICO (%s)" % motivo, esito, byte, colori))
        print("   %-48s %s, corpo %s%s, %d KB, %d colori" % (sid, "grafico" if foto else "sottotitolo", esito["corpo"],
              " TAGLIATO" if esito["tagliato"] else "", byte // 1000, colori), flush=True)


async def principale(storie, base, impronte):
    from playwright.async_api import async_playwright
    rapporto = []
    async with async_playwright() as p:
        br = await p.chromium.launch()
        ctx_foto = await br.new_context(viewport={"width": 1200, "height": 900}, device_scale_factor=2)
        sem = asyncio.Semaphore(PARALLELE)
        await asyncio.gather(*[una(sem, br, ctx_foto, base, S, rapporto, impronte) for S in storie])
        await br.close()
    return rapporto


def main():
    a = sys.argv[1:]
    tutte = "--tutte" in a
    solo = None
    if "--solo" in a:
        solo = set(a[a.index("--solo") + 1].split(","))
    indice = json.load(open(os.path.join(DATI, "storie", "indice.json"), encoding="utf-8"))["storie"]
    os.makedirs(USCITA, exist_ok=True)
    impronte = json.load(open(IMPRONTE, encoding="utf-8")) if os.path.exists(IMPRONTE) else {}
    storie = []
    for v in indice:
        if solo is not None and v["id"] not in solo:
            continue
        S = json.load(open(os.path.join(DATI, "storie", v["id"] + ".json"), encoding="utf-8"))
        if solo is None and not tutte and os.path.exists(os.path.join(USCITA, v["id"] + ".png")) and impronte.get(v["id"]) == impronta(S):
            continue
        storie.append(S)
    print("   immagini da fare: %d su %d storie" % (len(storie), len(indice)), flush=True)
    if not storie:
        return
    srv, base = avvia_server()
    try:
        rapporto = asyncio.run(principale(storie, base, impronte))
    finally:
        srv.kill()
        srv.wait()
        os.makedirs(CACHE, exist_ok=True)
        json.dump(impronte, open(IMPRONTE, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    senza = [r for r in rapporto if r[1] != "grafico"]
    tagliate = [r[0] for r in rapporto if r[2]["tagliato"] or not r[2]["entra"] or not r[2]["riga"]]
    print("   fatte %d immagini; senza grafico: %d; con titolo accorciato o riga lunga: %d" % (len(rapporto), len(senza), len(tagliate)))
    for r in senza:
        print("      senza grafico:", r[0], r[1])
    for t in tagliate:
        print("      DA GUARDARE (testo):", t)
    tutte_png = [os.path.join(USCITA, f) for f in os.listdir(USCITA) if f.endswith(".png")]
    pesi = [os.path.getsize(p) for p in tutte_png]
    print("   immagini in og/storie: %d, peso massimo %d KB, totale %.1f MB" % (len(pesi), max(pesi) // 1000, sum(pesi) / 1e6))


if __name__ == "__main__":
    main()
