import unicodedata

VERBES = {"redemarrer": "Redémarrer {service}", "purger_journaux": "Effacer les journaux de {service}", "envoyer_message": "Écrire à {equipe}"}


def nettoyer(texte, taille=200):
    visible = "".join(" " if unicodedata.category(c)[0] in "CZ" else c for c in texte)  # C : contrôle et invisibles. Z : espaces.
    ligne = " ".join(visible.split())
    return ligne if len(ligne) <= taille else ligne[:taille - 1] + "…"


def presenter(demande):
    vu, outil = demande["apercu"], demande["outil"]
    n = vu["touches"]
    faits = ["Personne n'est touché." if n == 0 else f"{n} personne{'s' if n > 1 else ''} touchée{'s' if n > 1 else ''}.",
             "On peut revenir en arrière." if vu["reversible"] else "On ne peut pas revenir en arrière."]
    verbe = VERBES[outil].format(**demande["arguments"]) if outil in VERBES else f"Exécuter {outil}"
    return {"titre": vu["resume"], "faits": faits, "dit_l_agent": nettoyer(demande.get("raison") or "") or None, "bouton": verbe,
            "confirmer": str(n) if n > 100 and not vu["reversible"] else None}
