r"""g3d - Esperimenti aggiunti all'elenco del sito, che non stanno ancora nell'elenco del progetto.

FONTE E METODO
  - _progetto/ESPERIMENTI_AGGIUNTI.md (testi della redazione): una sezione «## filone» e una tabella con le stesse colonne
    dell'elenco del progetto (Codice, Titolo, Cosa ci aspettavamo, Esito, Numero chiave). Nasce il 29/12/2026 per H120-H124
    («Le IA in Parlamento»), che hanno una storia sul sito ma non sono ancora in risultati/ELENCO_ESPERIMENTI.md.
  - dati/esperimenti.json come l'ha scritto g3_sito.py (o come l'ha lasciato l'ultimo giro di questo programma).
  - Un codice che c'e' gia' nell'elenco del progetto vince sempre: la voce di qui si salta. Le voci aggiunte da un giro
    precedente si tolgono e si rimettono, cosi' il programma si puo' rilanciare quante volte si vuole.
  - Conti: la riga del filone si fa dagli esiti delle voci; «Totale» e' la somma delle righe; ipotesi = codici H con lo
    stesso numero contati una volta (come g3). Gli stessi due numeri vanno in dati/base.json (conti del piede e della home).
USCITA  dati/esperimenti.json, dati/base.json (solo conti.esperimenti e conti.ipotesi), dati/home.json (solo esperimenti.conti)
USO     python -I _genera/g3d_esperimenti_aggiunti.py   (dopo g3_sito.py; in rifai_tutto anche con --storie)
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import SITO, DATI, RIS, scrivi_json, fine  # noqa

AGGIUNTI = os.path.join(SITO, "_progetto", "ESPERIMENTI_AGGIUNTI.md")
COLONNA = {"regge": 1, "in parte": 2, "smentita": 3, "misura non valida": 4, "non valida": 4, "descrittiva": 5, "non misurata": 6}


def leggi_aggiunti():
    voci, filone = [], None
    for riga in open(AGGIUNTI, encoding="utf-8").read().splitlines():
        if riga.startswith("## "):
            filone = riga[3:].strip()
            continue
        if not riga.startswith("|") or set(riga) <= set("|-: ") or filone is None:
            continue
        c = [x.strip() for x in riga.strip().strip("|").split("|")]
        if c[0] == "Codice" or len(c) < 5:
            continue
        voci.append({"filone": filone, "cod": c[0], "titolo": c[1], "attesa": c[2], "esito": c[3], "numero": c[4]})
    return voci


def main():
    if not os.path.exists(AGGIUNTI):
        print("nessun esperimento aggiunto (manca %s)" % AGGIUNTI)
        fine()
    voci = leggi_aggiunti()
    elenco_progetto = open(os.path.join(RIS, "ELENCO_ESPERIMENTI.md"), encoding="utf-8").read()
    nel_progetto = set(re.findall(r"^\|\s*(H\w+)\s*\|", elenco_progetto, re.M))
    filoni_progetto = set(x.strip() for x in re.findall(r"^## (.+)$", elenco_progetto, re.M))
    nuove = [v for v in voci if v["cod"] not in nel_progetto]
    saltate = [v["cod"] for v in voci if v["cod"] in nel_progetto]
    for v in nuove:
        if v["esito"] not in COLONNA:
            raise SystemExit("esito non riconosciuto per %s: %s" % (v["cod"], v["esito"]))

    p = os.path.join(DATI, "esperimenti.json")
    E = json.load(open(p, encoding="utf-8"))
    miei_cod = {v["cod"] for v in voci} - nel_progetto
    miei_filoni = {v["filone"] for v in voci} - filoni_progetto
    # via quello che un giro precedente aveva aggiunto
    E["elenco"] = [e for e in E["elenco"] if e["cod"] not in miei_cod]
    E["conti"] = [c for c in E["conti"] if c[0] not in miei_filoni and c[0] != "Totale"]
    E["filoni"] = [f for f in E["filoni"] if f not in miei_filoni]
    doppi = {e["cod"] for e in E["elenco"]} & {v["cod"] for v in nuove}
    if doppi:
        raise SystemExit("codici gia' nell'elenco del sito ma non nel progetto: %s" % sorted(doppi))
    # le voci nuove, filone per filone, nell'ordine del file
    for f in [x for i, x in enumerate([v["filone"] for v in nuove]) if x not in [v["filone"] for v in nuove][:i]]:
        qui = [v for v in nuove if v["filone"] == f]
        E["elenco"].extend(qui)
        riga = next((c for c in E["conti"] if c[0] == f), None)
        if riga is None:
            riga = [f, 0, 0, 0, 0, 0, 0, 0]
            E["conti"].append(riga)
            E["filoni"].append(f)
        for v in qui:
            riga[COLONNA[v["esito"]]] += 1
            riga[7] += 1
    E["conti"].append(["Totale"] + [sum(c[i] for c in E["conti"]) for i in range(1, 8)])
    E["n_ipotesi"] = len(set(re.match(r"H\d+", e["cod"]).group(0) for e in E["elenco"] if re.match(r"H\d+", e["cod"])))
    scrivi_json("esperimenti.json", E)

    pb = os.path.join(DATI, "base.json")
    B = json.load(open(pb, encoding="utf-8"))
    B["conti"]["esperimenti"] = len(E["elenco"])
    B["conti"]["ipotesi"] = E["n_ipotesi"]
    scrivi_json("base.json", B)

    # la home disegna il grafico dei verdetti da home.json: stessi conti dell'elenco, cosi' non restano indietro
    ph = os.path.join(DATI, "home.json")
    if os.path.exists(ph):
        H = json.load(open(ph, encoding="utf-8"))
        if "esperimenti" in H:
            H["esperimenti"]["conti"] = E["conti"]
            scrivi_json("home.json", H)
    print("esperimenti aggiunti: %d %s; gia' nel progetto (saltati): %s; ora %d esperimenti su %d ipotesi"
          % (len(nuove), [v["cod"] for v in nuove], saltate or "nessuno", len(E["elenco"]), E["n_ipotesi"]), flush=True)
    fine()


if __name__ == "__main__":
    main()
