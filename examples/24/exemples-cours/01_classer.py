"""Classer un système selon le règlement européen sur l'IA. Les questions se posent dans cet ordre, et la première réponse gagne."""

SYSTEMES = {
    "détecter l'humeur des salariés": {"pratique_interdite": "émotions au travail, article 5(1)(f)"},
    "trier des candidatures": {"annexe_iii": "emploi, point 4", "profilage": True},
    "noter la solvabilité d'un particulier": {"annexe_iii": "services essentiels, point 5(b)", "profilage": True},
    "ranger des candidatures par date d'arrivée": {"annexe_iii": "emploi, point 4", "tache_etroite": True},
    "répondre aux clients d'une boutique": {"parle_a_des_personnes": True},
    "filtrer les courriels indésirables": {},
}


def classer(s):
    if s.get("pratique_interdite"):
        return "INTERDIT", s["pratique_interdite"]
    if s.get("annexe_iii"):
        if s.get("tache_etroite") and not s.get("profilage"):       # Article 6(3). Un profilage de personnes annule toujours l'exception.
            return "exception", f"{s['annexe_iii']} : écrire l'évaluation, enregistrer"
        return "HAUT RISQUE", s["annexe_iii"]
    if s.get("parle_a_des_personnes") or s.get("fabrique_du_contenu"):
        return "transparence", "article 50"
    return "minimal", "aucune obligation propre, le RGPD reste"


if __name__ == "__main__":
    for nom, s in SYSTEMES.items():
        niveau, raison = classer(s)
        print(f"{nom:43} {niveau:13} {raison}")
