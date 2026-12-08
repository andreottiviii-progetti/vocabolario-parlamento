r"""g6d - Una pagina per ogni storia, con titolo e immagine veri quando il link viene condiviso.

PERCHE'  WhatsApp, Facebook, LinkedIn e X leggono solo l'HTML che il sito consegna, senza eseguire JavaScript. Fino a ieri tutte le
         storie stavano in un solo file (storia.html?id=<id>) con un titolo e un'immagine uguali per tutte: la anteprima era sempre la stessa.
FONTE E METODO
  - Guscio: storia.html, scritto da g5_pagine.py (va lanciato dopo g5). Per ogni storia di dati/storie/indice.json se ne fa una copia in
    storia/<id>/index.html cambiando solo la testa della pagina:
      <base href="/">          cosi' tutti i collegamenti e i file relativi (css, js, dati, altre pagine) funzionano dalla sottocartella;
      <title>                  titolo della storia + " · Il vocabolario del Parlamento";
      description, og:title, og:description   titolo e sottotitolo della storia (sottotitolo tagliato a circa 200 caratteri, a fine parola);
      og:type article, og:url e <link rel="canonical">   https://vocabolariodelparlamento.it/storia/<id>/ ;
      og:image                 https://vocabolariodelparlamento.it/og/storie/<id>.png (1200x630, fatta da g6e_immagini_storie.py);
      <body data-storia="<id>">   e' da qui che js/storia.js legge quale storia mostrare.
    Il corpo della pagina e' quello di sempre: il testo, i grafici e i collegamenti li disegna js/storia.js dai dati.
  - I testi (titolo, sottotitolo) vengono da dati/storie/<id>.json; nessun testo e' riscritto, solo messo al sicuro per l'HTML
    (virgolette, &, < e > diventano entita').
  - Il vecchio indirizzo storia.html?id=<id> resta: js/storia.js lo rimanda subito a storia/<id>/.
  - Riprende da dove si e' fermato: un file gia' uguale non si riscrive. Le cartelle storia/<id>/ di storie che non esistono piu'
    (solo quelle fatte da questo programma) si tolgono.
USCITA   storia/<id>/index.html (una per storia)
USO      python -I _genera/g6d_storie_condivisione.py
"""
import html
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import *  # noqa

DOMINIO = "https://vocabolariodelparlamento.it/"
CODA_TITOLO = " · Il vocabolario del Parlamento"
LUNGHEZZA_DESCRIZIONE = 200


def attr(s):
    """Testo sicuro dentro un attributo HTML tra virgolette."""
    return html.escape(" ".join(str(s).split()), quote=True)


def taglia(s, n=LUNGHEZZA_DESCRIZIONE):
    """Taglia a fine parola, con i puntini, se il testo supera n caratteri."""
    s = " ".join(str(s or "").split())
    if len(s) <= n:
        return s
    return re.sub(r"[\s,;:.\-–]+\S*$", "", s[: n - 1]) + "…"


def una_volta(testo, schema, nuovo, nome):
    """Sostituisce esattamente una volta; se lo schema non c'e' (il guscio di g5 e' cambiato) si ferma."""
    r, n = re.subn(schema, lambda m: nuovo, testo, count=1)
    if n != 1:
        raise SystemExit("g6d: nel guscio storia.html non trovo «%s»: il guscio di g5 e' cambiato?" % nome)
    return r


def pagina(guscio, S):
    sid = S["id"]
    titolo = S["titolo"]
    desc = taglia(S.get("sottotitolo") or S.get("occhiello") or "")
    url = "%sstoria/%s/" % (DOMINIO, sid)
    img = "%sog/storie/%s.png" % (DOMINIO, sid)
    t = guscio
    t = una_volta(t, r'<meta charset="utf-8">', '<meta charset="utf-8">\n<base href="/">', "meta charset")
    t = una_volta(t, r"<title>.*?</title>", "<title>%s</title>" % html.escape(titolo + CODA_TITOLO, quote=False), "title")
    t = una_volta(t, r'<meta name="description" content="[^"]*">', '<meta name="description" content="%s">' % attr(desc), "description")
    t = una_volta(t, r'<meta property="og:type" content="website">', '<meta property="og:type" content="article">', "og:type")
    t = una_volta(t, r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="%s">' % attr(titolo), "og:title")
    t = una_volta(t, r'<meta property="og:description" content="[^"]*">',
                  '<meta property="og:description" content="%s">\n<meta property="og:url" content="%s">\n<link rel="canonical" href="%s">' % (attr(desc), url, url), "og:description")
    t = una_volta(t, r'<meta property="og:image" content="[^"]*">', '<meta property="og:image" content="%s">' % img, "og:image")
    t = una_volta(t, r'<body data-sezione="storie">', '<body data-sezione="storie" data-storia="%s">' % attr(sid), "body")
    return t


def main():
    guscio = open(os.path.join(SITO, "storia.html"), encoding="utf-8").read()
    indice = json.load(open(os.path.join(DATI, "storie", "indice.json"), encoding="utf-8"))["storie"]
    radice = os.path.join(SITO, "storia")
    os.makedirs(radice, exist_ok=True)
    nuove = uguali = 0
    ids = set()
    for voce in indice:
        sid = voce["id"]
        assert re.fullmatch(r"[a-z0-9-]+", sid), sid
        ids.add(sid)
        S = json.load(open(os.path.join(DATI, "storie", sid + ".json"), encoding="utf-8"))
        assert S["id"] == sid and S.get("titolo"), sid
        h = pagina(guscio, S)
        cart = os.path.join(radice, sid)
        p = os.path.join(cart, "index.html")
        if os.path.exists(p) and open(p, encoding="utf-8", newline="").read() == h:
            uguali += 1
            continue
        os.makedirs(cart, exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(h)
        nuove += 1
    tolte = 0
    for nome in os.listdir(radice):
        p = os.path.join(radice, nome, "index.html")
        if nome not in ids and os.path.isfile(p) and "data-storia=" in open(p, encoding="utf-8").read():
            shutil.rmtree(os.path.join(radice, nome))
            tolte += 1
    print("   storie: %d; pagine scritte %d, gia' uguali %d, tolte %d" % (len(ids), nuove, uguali, tolte))


if __name__ == "__main__":
    main()
