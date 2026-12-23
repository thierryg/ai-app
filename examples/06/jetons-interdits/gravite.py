"""Les jetons interdits à une étape, dans un vrai modèle (SmolLM2, 135 millions de paramètres)."""
import pathlib
import sys

import torch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "04/modele-reel"))
from commun import charger  # noqa: E402

VALEURS = ['low"', 'medium"', 'high"']
DEMANDE = '''Message: The printer is a bit pale. Severity: "low"
Message: The website is slow today. Severity: "medium"
Message: The database is down and nobody can work. Severity: "'''


@torch.inference_mode()
def principal():
    tokeniseur, modele = charger()
    vocabulaire = [tokeniseur.decode(i) for i in range(len(tokeniseur))]
    jetons, texte = tokeniseur(DEMANDE, return_tensors="pt").input_ids, ""
    while texte not in VALEURS:
        notes = modele(jetons).logits[0, -1, :len(vocabulaire)]
        libre = notes.softmax(-1)
        permis = torch.tensor([bool(j) and any(v.startswith(texte + j) for v in VALEURS) for j in vocabulaire])
        contraint = notes.masked_fill(~permis, -torch.inf).softmax(-1)
        print(f"\ndéjà écrit : {texte!r}. Jetons permis : {int(permis.sum())} sur {len(vocabulaire)}")
        for i in libre.topk(6).indices.tolist():
            print(f"  {vocabulaire[i]!r:12} {libre[i]:6.1%}  " + (f"→ {contraint[i]:6.1%}" if permis[i] else "interdit"))
        choisi = int(contraint.argmax())
        print(f"  choisi : {vocabulaire[choisi]!r}")
        texte += vocabulaire[choisi]
        jetons = torch.cat([jetons, torch.tensor([[choisi]])], dim=1)
    print("\nrésultat :", texte)
    return texte


if __name__ == "__main__":
    principal()
