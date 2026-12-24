"""Qu'est-ce qui s'applique, à une date donnée ? Dates du règlement (UE) 2024/1689, modifié par le règlement (UE) 2026/1744."""
import datetime
import sys

DATES = [
    ("2025-02-02", "pratiques interdites, article 5", "tous"),
    ("2025-02-02", "aider le personnel à comprendre l'IA, article 4", "tous"),
    ("2025-08-02", "modèles à usage général, chapitre V", "fournisseurs de modèles"),
    ("2026-08-02", "transparence, article 50", "fournisseurs et déployeurs"),
    ("2026-12-02", "interdiction des images intimes sans accord, article 5(1)(ba)", "tous"),
    ("2026-12-02", "marquage du contenu produit, systèmes déjà vendus avant août 2026", "fournisseurs"),
    ("2027-12-02", "haut risque, annexe III", "fournisseurs et déployeurs"),
    ("2028-08-02", "haut risque dans un produit réglementé, annexe I", "fournisseurs et déployeurs"),
]

if __name__ == "__main__":
    jour = datetime.date.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else "2026-12-25")
    for date, quoi, qui in DATES:
        reste = (datetime.date.fromisoformat(date) - jour).days
        print(f"{date}  {'EN VIGUEUR' if reste <= 0 else f'dans {reste} j':11} {quoi} ({qui})")
