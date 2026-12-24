"""Alice déménage. Une mémoire qui écrase, une mémoire qui date."""
MESSAGES = [("2026-01-10", "ville", "Lyon"), ("2026-05-02", "ville", "Nantes"), ("2026-09-20", "ville", "Brest")]

ecrasee = {}
datee = []
for jour, sujet, valeur in MESSAGES:
    ecrasee[sujet] = valeur
    for fait in datee:
        if fait["sujet"] == sujet and fait["fin"] is None:
            fait["fin"] = jour                                   # On ferme l'ancien. On ne le détruit pas.
    datee.append({"sujet": sujet, "valeur": valeur, "debut": jour, "fin": None})


def le(jour):
    return next((f["valeur"] for f in datee if f["debut"] <= jour and (f["fin"] is None or jour < f["fin"])), "inconnu")


print("mémoire qui écrase :", ecrasee)
for fait in datee:
    print("mémoire qui date   :", fait["valeur"], "du", fait["debut"], "au", fait["fin"] or "…")
for jour in ("2025-12-01", "2026-03-15", "2026-05-02", "2026-12-24"):
    print(f"où habitait-elle le {jour} ? {le(jour)}")
