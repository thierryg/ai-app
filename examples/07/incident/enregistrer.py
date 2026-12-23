"""Enregistre les réponses du vrai modèle pour les 8 combinaisons de trois retouches. Déjà exécuté : voir rapports/."""
import itertools
import json
import pathlib
import sys

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "mesures"))
import banc_commun as commun  # noqa: E402
from techniques import ETIQUETTES, EXEMPLES, REGLES, banc  # noqa: E402

FORMAT = " Réponds par un seul mot, la catégorie, sans rien ajouter."
RETOUCHES = ("titres", "deplacer", "exemples")


def version(titres, deplacer, exemples):
    """« titres » : mise en forme Markdown. « deplacer » : la phrase de format passe à la fin. « exemples » : retirés."""
    consigne = REGLES.replace(FORMAT, "") + "\n\n" + FORMAT.strip() if deplacer else REGLES
    if titres:
        consigne = "# Rôle\n\n" + consigne.replace("\n\n- acces", "\n\n# Catégories\n\n- acces")
    return banc.Prompt(consigne, ETIQUETTES, () if exemples else EXEMPLES)


if __name__ == "__main__":
    cas = commun.cas("mise-au-point") + commun.cas("test")
    for choix in itertools.product((False, True), repeat=3):
        nom = "+".join(r for r, actif in zip(RETOUCHES, choix) if actif) or "reference"
        rapport = banc.evaluer(version(*choix), cas) | {"version": nom}
        (ICI / "rapports" / f"{nom}.json").write_text(json.dumps(rapport, ensure_ascii=False, indent=1) + "\n")
        print(f"{nom:28} {rapport['reussis']}/60  hors format {rapport['hors_format']:2}  {rapport['jetons'] / 60:4.0f} jetons")
