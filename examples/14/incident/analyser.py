"""Incident du chapitre 14 : même programme, même modèle, quatre versions de CrewAI. Relevé réel, produit par sonde.py."""
import json
import pathlib


def lire():
    texte = (pathlib.Path(__file__).parent / "releve.jsonl").read_text(encoding="utf-8")
    return [json.loads(ligne) for ligne in texte.splitlines()]


def envoi(essai):
    """Ce que le framework envoie vraiment, au premier appel."""
    requete = essai["requetes"][0]
    consigne = " ".join(m["content"] or "" for m in requete["messages"])
    return {"outils": "champ tools" if requete.get("tools") else "texte de la consigne", "format": "Action Input" in consigne,
            "caracteres": len(consigne), "cles": sorted(requete)}


if __name__ == "__main__":
    print(f"{'version':<9} {'modèle':<6} {'outils décrits dans':<21} {'appels':>6}  {'outils exécutés':<34} état final")
    for essai in lire():
        print(f"{essai['version']:<9} {essai['mode']:<6} {envoi(essai)['outils']:<21} {len(essai['requetes']):>6}  "
              f"{', '.join(essai['outils_executes']) or 'aucun':<34} {essai['monde']}")
    print("\nRésultat rendu quand le modèle écrit ses actions en texte :")
    for essai in lire():
        if essai["mode"] == "texte":
            print(f"   {essai['version']:<9} {essai['resultat']!r}")
