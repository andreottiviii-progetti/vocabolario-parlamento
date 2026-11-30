r"""g4b - L'elenco delle parole per lettera e le tre classifiche della pagina «Parole» (parole.html).

PERCHE   La pagina «Parole» apriva un unico file con tutte le 23.842 parole (738 KB, 272 KB compressi) per mostrarne una
         lettera e tre classifiche di quindici righe. Ora scarica solo le classifiche e la lettera scelta.
FONTE    I pezzi delle curve dati/parole/c (scritti da g4_parole.py; da li' si rimette insieme l'elenco con
         indice_parole() di comune.py) e dati/prime/senso.json (la lettura delle prime comparse, per escludere dalle
         «arrivate dopo il 1990» i nomi propri e le parole che c'erano gia').
METODO   Le regole sono quelle che la pagina applicava da sola nel browser, scritte qui una volta:
         - «le piu' dette»: senza le parole vuote (articoli, preposizioni, ausiliari...) e con piu' di tre lettere;
         - «arrivate dopo il 1990»: parole con l'anno di partenza della curva dal 1990 in poi, senza i nomi propri e senza
           quelle che la lettura delle prime comparse dice «non nuova» o «incerta»;
         - «scomparse prima del 1946»: parole con l'anno di punta prima del 1900, piu' di tre lettere, senza parole vuote.
         Ogni classifica ha 15 righe, per volte in tutto dalla piu' alta; a parita' resta l'ordine alfabetico.
USCITA   dati/parole/classifiche.json  {n: numero di parole, top, nuove, vecchie}, righe [parola, forma (0 se uguale), totale, anno di punta, anno di partenza]
         dati/parole/lettere/<a-z>.json  le parole che cominciano con la lettera, in ordine alfabetico: [parola, forma (0 se uguale), totale]
USO      python -I _genera/g4b_elenco_parole.py     (dopo g4_parole.py e g9b_prime_senso.py)
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import *  # noqa

PAROLE_VUOTE = set("che non per con una del della dei delle degli nel nella sono stato anche come questo questa piu essere alla dal dalla sia gli governo legge presidente".split())
LETTERE = "abcdefghijklmnopqrstuvwxyz"
QUANTE = 15


def main():
    ix = indice_parole()
    ps = {}
    p_senso = os.path.join(DATI, "prime", "senso.json")
    if os.path.exists(p_senso):
        with open(p_senso, encoding="utf-8") as f:
            ps = json.load(f)

    def e_nuova(r):
        s = ps.get(r[0])
        return not (s and (s.get("np") or re.search(r"non nuova|incerta", s.get("stato") or "")))

    top = sorted((r for r in ix if r[0] not in PAROLE_VUOTE and len(r[0]) > 3), key=lambda r: -r[2])[:QUANTE]
    nuove = sorted((r for r in ix if r[4] >= 1990 and e_nuova(r)), key=lambda r: -r[2])[:QUANTE]
    vecchie = sorted((r for r in ix if r[3] < 1900 and len(r[0]) > 3 and r[0] not in PAROLE_VUOTE), key=lambda r: -r[2])[:QUANTE]
    n = scrivi_json("parole/classifiche.json", {"n": len(ix), "top": top, "nuove": nuove, "vecchie": vecchie})
    mx = 0
    for l in LETTERE:
        b = scrivi_json("parole/lettere/%s.json" % l, [[r[0], r[1], r[2]] for r in ix if r[0][0] == l])
        n += b
        mx = max(mx, b)
    print("elenco parole: %d parole, %d byte in 27 file, il piu' grande delle lettere %d byte" % (len(ix), n, mx), flush=True)
    fine()


if __name__ == "__main__":
    main()
