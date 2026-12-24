"""Mini-lab 3, corrigé."""
import json
import pathlib

QUESTIONS = json.loads((pathlib.Path(__file__).parent / "jugements.json").read_text("utf-8"))


def reclasser(candidats, nombre):
    return sorted(candidats[:nombre], key=lambda c: -c["note"]) + candidats[nombre:]


def mesurer(nombre):
    rangs = []
    for q in QUESTIONS:
        ordre = reclasser(q["candidats"], nombre)
        rangs.append(next((r for r, c in enumerate(ordre, 1) if c["id"] in q["bons"]), None))
    return sum(r == 1 for r in rangs), sum(r is not None and r <= 5 for r in rangs), \
        sum(1 / r for r in rangs if r and r <= 10) / len(rangs)


if __name__ == "__main__":
    print("reclassés  en tête  dans les 5   MRR")
    for nombre in (0, 5, 10, 20):
        tete, cinq, mrr = mesurer(nombre)
        print(f"{nombre:>9}{tete:>9}{cinq:>12}{mrr:>6.2f}")
