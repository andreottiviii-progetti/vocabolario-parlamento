r"""g3c - Le schede delle persone in piccoli pezzi scelti dall'id (persona.html).

PERCHE   La pagina di una persona apriva l'elenco di tutte le persone (508 KB, 156 KB compressi) solo per sapere in quale dei 22
         pezzi da 400 persone stava la scheda, e poi il pezzo intero (circa 100 KB compressi). Ora ogni persona sta in un
         pezzo piccolo (circa 15 persone) scelto dal suo id con la stessa funzione delle parole (chiave_pezzo() in comune.py,
         G.chiavePezzo in js/comune.js), e la pagina apre solo quello.
FONTE    I pezzi da 400 persone che scrive g3_sito.py in _genera/cache/persone_pezzi/ (se mancano, quelli vecchi in dati/persone/NNN.json).
METODO   Nessun dato cambia: ogni scheda e' copiata com'e'. PEZZI_PERSONE (512) deve restare uguale a G.PEZZI_PERSONE in js/comune.js.
USCITA   dati/persone/p/NNNN.json, 512 file (anche i vuoti, cosi' il sito non vede mai un 404)
USO      python -I _genera/g3c_persone_pezzi.py     (dopo g3_sito.py)
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import *  # noqa


def main():
    sorgenti = os.path.join(CACHE, "persone_pezzi")
    if not os.path.isdir(sorgenti):
        sorgenti = os.path.join(DATI, "persone")
    voci = {}
    for nome in sorted(os.listdir(sorgenti)):
        if re.fullmatch(r"\d{3}\.json", nome):
            with open(os.path.join(sorgenti, nome), encoding="utf-8") as f:
                voci.update(json.load(f))
    if not all(k.isascii() for k in voci):
        raise SystemExit("un id di persona non e' in ASCII: G.chiavePezzo (js/comune.js) leggerebbe un altro pezzo")
    tot, mx, pieni = scrivi_pezzi("persone/p", voci, PEZZI_PERSONE)
    print("persone: %d schede in %d pezzi (%d non vuoti), %d byte, il piu' grande %d byte" % (len(voci), PEZZI_PERSONE, pieni, tot, mx), flush=True)
    fine()


if __name__ == "__main__":
    main()
