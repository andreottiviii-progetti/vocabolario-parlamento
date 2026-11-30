r"""Confronta il testo delle pagine prima e dopo (v10): stessi testi, stessi link, stesse prove di uso.
Uso: python -I _genera/confronto_v10.py [cartella1 cartella2]    (di solito confronta _schermate/v10/prima/testi con _schermate/v10/dopo/testi)
Stampa, per ogni pagina, «uguale» oppure la prima differenza (con un po' di contorno)."""
import json
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_schermate", "v10")


def diff(a, b):
    n = min(len(a), len(b))
    i = next((k for k in range(n) if a[k] != b[k]), n)
    return "alla posizione %d (prima %d caratteri, dopo %d): prima «%s» / dopo «%s»" % (i, len(a), len(b), a[max(0, i - 60):i + 120], b[max(0, i - 60):i + 120])


def main():
    c1, c2 = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("prima", "dopo")
    d1, d2 = os.path.join(BASE, c1, "testi"), os.path.join(BASE, c2, "testi")
    ok = True
    for f in sorted(os.listdir(d1)):
        if not os.path.exists(os.path.join(d2, f)):
            print("%-34s manca nel dopo" % f)
            ok = False
            continue
        A = json.load(open(os.path.join(d1, f), encoding="utf-8"))
        B = json.load(open(os.path.join(d2, f), encoding="utf-8"))
        if f == "tutte_le_storie.json":
            A, B = {**A["storie"], "__errori": json.dumps(A["errori"])}, {**B["storie"], "__errori": json.dumps(B["errori"])}
        chiavi = list(A) + [k for k in B if k not in A]
        diversi = [k for k in chiavi if A.get(k) != B.get(k)]
        if diversi:
            ok = False
            print("%-34s DIVERSA in %d voci su %d (%s)" % (f, len(diversi), len(chiavi), ", ".join(diversi[:6])))
            k = diversi[0]
            print("      " + diff(str(A.get(k)), str(B.get(k))))
        else:
            print("%-34s uguale (%d voci)" % (f, len(chiavi)))
    print("TUTTO UGUALE" if ok else "CI SONO DIFFERENZE")


if __name__ == "__main__":
    main()
