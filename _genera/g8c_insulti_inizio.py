r"""g8c - Le prime 120 citazioni di ogni decennio degli insulti, per la pagina delle risate (risate.html).

PERCHE   La pagina mostra gli insulti di un decennio (all'inizio il 1990) ma ne scrive soltanto i primi 120: gli altri si trovano con
         il filtro. Eppure scaricava tutto il decennio (fino a 440 KB, 111 KB compressi nel 1990). Ora scarica i primi 120 e
         apre il decennio intero solo quando si scrive nel filtro.
FONTE    dati/sezioni/insulti/<decennio>.json come li scrive g8_sezioni.py.
METODO   Si copiano le prime 120 righe di ogni decennio, nello stesso ordine; il numero totale di citazioni del decennio sta gia'
         in dati/sezioni/insulti.json (decenni). MOSTRATE deve restare uguale al 120 di js/risate.js.
USCITA   dati/sezioni/insulti/inizio/<decennio>.json
USO      python -I _genera/g8c_insulti_inizio.py     (dopo g8_sezioni.py)
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import *  # noqa

MOSTRATE = 120


def main():
    n = 0
    for fp in sorted(glob.glob(os.path.join(DATI, "sezioni", "insulti", "*.json"))):
        with open(fp, encoding="utf-8") as f:
            v = json.load(f)
        n += scrivi_json("sezioni/insulti/inizio/%s" % os.path.basename(fp), v[:MOSTRATE])
    print("insulti: prime %d citazioni di ogni decennio, %d byte" % (MOSTRATE, n), flush=True)
    fine()


if __name__ == "__main__":
    main()
