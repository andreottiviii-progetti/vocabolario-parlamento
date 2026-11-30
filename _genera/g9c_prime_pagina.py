r"""g9c - Un solo file per la pagina «Prime volte» (primevolte.html).

PERCHE   La pagina mostra la cronologia di 60 parole ed espressioni (39 parole e 21 espressioni, scelte a mano nell'elenco di
         js/primevolte.js). Per averle apriva 39 piccoli pezzi di dati/prime/d e tutto prime/espressioni.json (336 KB):
         55 richieste e 693 KB. Ora apre un solo file, con soltanto cio' che la pagina mostra.
FONTE    js/primevolte.js (le due liste PAROLE ed ESPR, lette come fa g9b_prime_senso.py), dati/prime/d/*.json (schede delle
         parole), dati/prime/espressioni.json, dati/prime/senso.json (lettura delle prime comparse, per le stesse 60 voci).
METODO   Per ogni voce si copiano, senza cambiare nulla, i campi che la pagina legge: «p» (le prime comparse, con data, ramo,
         oratore, partito, frase), «f» (forma con gli accenti), «t» (volte in tutto) e «g» (comparsa piu' vecchia, se c'e').
         La riga della lettura delle prime comparse (senso.json) si copia per le stesse voci.
USCITA   dati/prime/pagina.json  {schede: {voce: scheda}, senso: {voce: lettura}}
USO      python -I _genera/g9c_prime_pagina.py     (dopo g9 e g9b; di nuovo se si cambiano le liste di js/primevolte.js)
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import *  # noqa

CAMPI = ("p", "f", "t", "g")


def lista(js, nome):
    m = re.search(r"const %s = \[(.*?)\];" % nome, js, re.S)
    return re.findall(r'"([^"]+)"', m.group(1))


def main():
    with open(os.path.join(SITO, "js", "primevolte.js"), encoding="utf-8") as f:
        js = f.read()
    parole, espressioni = lista(js, "PAROLE"), lista(js, "ESPR")
    with open(os.path.join(DATI, "prime", "espressioni.json"), encoding="utf-8") as f:
        E = json.load(f)
    senso_tutto = {}
    p_senso = os.path.join(DATI, "prime", "senso.json")
    if os.path.exists(p_senso):
        with open(p_senso, encoding="utf-8") as f:
            senso_tutto = json.load(f)
    schede, senso = {}, {}
    for w in parole:
        s = leggi_scheda_pezzo("prime/d", w, PEZZI_PRIME)
        if s:
            schede[w] = s
    for e in espressioni:
        if e in E:
            schede[e] = E[e]
    schede = {k: {c: s[c] for c in CAMPI if c in s} for k, s in schede.items()}
    for k in schede:
        if k in senso_tutto:
            senso[k] = senso_tutto[k]
    n = scrivi_json("prime/pagina.json", {"schede": schede, "senso": senso})
    print("prime volte: %d voci su %d, %d letture, %d byte" % (len(schede), len(parole) + len(espressioni), len(senso), n), flush=True)
    fine()


if __name__ == "__main__":
    main()
