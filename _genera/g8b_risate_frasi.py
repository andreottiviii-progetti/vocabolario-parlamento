r"""g8b - Separa le frasi delle risate dal resto di sezioni/risate.json, per alleggerire le pagine che lo aprono.

PERCHE   sezioni/risate.json (863 KB, 4.507 frasi) lo aprono la pagina delle risate, due capitoli e la pagina dei percorsi, ma le
         frasi servono solo alla pagina delle risate, e solo in piccola parte: all'inizio ne mostra 30, e le altre quando
         si preme «Altre risate».
FONTE    dati/sezioni/risate.json come lo scrive g8_sezioni.py (con la chiave «frasi»); se le frasi sono gia' state separate, si
         rileggono da dati/sezioni/risate_frasi.json (cosi' il programma si puo' rilanciare quante volte si vuole).
METODO   La pagina sceglieva le frasi da mostrare cosi': prende quelle dell'epoca scelta (Regno fino al 1922, Fascismo fino
         al 1943, Repubblica dopo; oppure tutte), poi una ogni `passo`, con passo = parte intera di (frasi dell'epoca / quante),
         e ne tiene `quante` (30 all'inizio, 60 di piu' a ogni «Altre risate»). Qui si fa la stessa scelta, per i 30 dell'inizio, per
         ognuna delle quattro scelte. Nessuna frase e nessun conto cambia.
USCITA   dati/sezioni/risate.json senza «frasi», con in piu' «n_frasi» (frasi per epoca) e «frasi_vista» (le 30 dell'inizio per epoca);
         dati/sezioni/risate_frasi.json (tutte le frasi, in ordine di data)
USO      python -I _genera/g8b_risate_frasi.py     (dopo g8_sezioni.py)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import *  # noqa

QUANTE = 30  # le frasi mostrate all'inizio (deve restare uguale a `quante` in js/risate.js)


def epoca(data):
    a = int(data[:4])
    return "Regno" if a < 1923 else "Fascismo" if a < 1944 else "Repubblica"


def main():
    with open(os.path.join(DATI, "sezioni", "risate.json"), encoding="utf-8") as f:
        R = json.load(f)
    if "frasi" in R:
        frasi = R.pop("frasi")
    else:
        with open(os.path.join(DATI, "sezioni", "risate_frasi.json"), encoding="utf-8") as f:
            frasi = json.load(f)
    n_frasi, vista = {}, {}
    for ep in ("", "Regno", "Fascismo", "Repubblica"):
        v = [x for x in frasi if not ep or epoca(x[0]) == ep]
        passo = max(1, len(v) // QUANTE)
        n_frasi[ep] = len(v)
        vista[ep] = [x for i, x in enumerate(v) if i % passo == 0][:QUANTE]
    R["n_frasi"] = n_frasi
    R["frasi_vista"] = vista
    a = scrivi_json("sezioni/risate.json", R)
    b = scrivi_json("sezioni/risate_frasi.json", frasi)
    print("risate: %d frasi, risate.json %d byte, risate_frasi.json %d byte" % (len(frasi), a, b), flush=True)
    fine()


if __name__ == "__main__":
    main()
