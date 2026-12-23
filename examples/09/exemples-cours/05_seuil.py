"""Local ou distant ? Le seuil de rentabilité, avec des hypothèses écrites noir sur blanc."""

HYPOTHESES = {
    "machine": 0.89,            # $ par heure : RTX 4090 à la demande, RunPod, 24 décembre 2026.
    "heures": 730,              # Une machine louée tourne aussi la nuit.
    "exploitation": 400.0,      # $ par mois : mises à jour, astreinte. SUPPOSÉ, à remplacer par votre chiffre.
    "requetes_heure": 4501,     # Mesuré sur une RTX A500, 8 clients. Une 4090 fera mieux : à mesurer.
    "entree": 408, "sortie": 200,
}


def seuil(prix_entree, prix_sortie, h=HYPOTHESES):
    """Requêtes par mois à partir desquelles le local coûte moins cher, et taux d'occupation correspondant."""
    fixe = h["machine"] * h["heures"] + h["exploitation"]
    distant = (h["entree"] * prix_entree + h["sortie"] * prix_sortie) / 1e6
    return fixe, distant, fixe / distant, fixe / distant / (h["requetes_heure"] * h["heures"])


if __name__ == "__main__":
    for nom, entree, sortie in (("petit modèle distant", 0.10, 0.50), ("modèle moyen distant", 2.0, 10.0), ("grand modèle distant", 4.0, 20.0)):
        fixe, distant, requetes, occupation = seuil(entree, sortie)
        verdict = "impossible avec cette machine" if occupation > 1 else f"occupée à {occupation:.0%}"
        print(f"{nom:21} {distant * 1000:5.2f} $ les 1 000   seuil {requetes:10,.0f} requêtes par mois   {verdict}".replace(",", " "))
    print(f"coût fixe du local : {fixe:.0f} $ par mois")
