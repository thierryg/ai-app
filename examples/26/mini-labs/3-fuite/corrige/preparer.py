"""Les trois fuites réparées."""
HORIZON = 7


def preparer(lignes):
    jours = sorted({l["jour"] for l in lignes})
    debut_test = jours[len(jours) * 8 // 10]
    # 1. Le passé d'un côté, le futur de l'autre, et un trou : l'étiquette du jour J regarde jusqu'à J+7.
    entrainement = [l for l in lignes if l["jour"] + HORIZON < debut_test]
    test = [l for l in lignes if l["jour"] >= debut_test]
    # 2. La moyenne se calcule sur l'entraînement seul. Le test se contente de la recevoir.
    moyenne = sum(l["utilise"] for l in entrainement) / len(entrainement)

    def exemple(l):
        # 3. Pas de « tickets » : on ne les connaît qu'après.
        return {"jour": l["jour"], "disque": l["disque"], "sature": l["sature"], "x": {"utilise": l["utilise"] - moyenne, "ecrit": l["ecrit"]}}
    return [exemple(l) for l in entrainement], [exemple(l) for l in test]
