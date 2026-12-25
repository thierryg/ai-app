"""Le modèle est-il près de dire « aucun de ces codes » ? On lit la probabilité, au lieu d'attendre qu'il le dise.

    python3 probabilite.py grand prefere …
"""
import sys

import torch

from commun import APPAREIL, INCONNU, SORTIES, charger, generer, lignes, messages, texte


def du_x(modele, jetons, ligne):
    """Probabilité du jeton « X », une fois écrit le début de la fiche, commun à tous les codes."""
    debut = jetons.apply_chat_template(messages(ligne), add_generation_prompt=True, return_tensors="pt", return_dict=True)["input_ids"][0]
    reponse = jetons(texte(INCONNU), add_special_tokens=False)["input_ids"]
    x = next(i for i, j in enumerate(reponse) if "X" in jetons.decode([j]))
    with torch.no_grad():
        sortie = modele(input_ids=torch.cat([debut, torch.tensor(reponse[:x], dtype=torch.long)])[None].to(APPAREIL)).logits
    return float(sortie[0, -1].softmax(-1)[reponse[x]])


def main():
    print(f"{'':20} lignes étrangères        refusées  probabilité médiane de « X »")
    for nom in sys.argv[1:]:
        modele, jetons = charger(str(SORTIES / nom))
        for quoi, fichier in (("de l'entraînement", "ailleurs.jsonl"), ("neuves", "ailleurs-test.jsonl")):
            l = [e["ligne"] for e in lignes(fichier)[:20]]
            r, _, _ = generer(modele, jetons, [messages(x) for x in l])
            p = sorted(du_x(modele, jetons, x) for x in l)[len(l) // 2]
            print(f"{nom:20} {quoi:24} {sum('X0' in x for x in r):3}/{len(l):2}  {p:.1e}", flush=True)


if __name__ == "__main__":
    main()
