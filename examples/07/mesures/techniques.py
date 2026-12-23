"""Techniques de prompting, mesurées une par une sur les mêmes cas.

    LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=q8_0 python3 techniques.py
"""
import pathlib
import sys

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "solution/python3"))
import banc  # noqa: E402

ETIQUETTES = ["acces", "reseau", "materiel", "logiciel", "securite"]
NAIF = "Classe ce message."
LISTE = "Classe le message d'un salarié dans une catégorie parmi : {{etiquettes}}."
FORMAT = LISTE + " Réponds par un seul mot, la catégorie, sans rien ajouter."
REGLES = FORMAT + """

- acces : mot de passe, compte, droit d'accès, licence, arrivée ou départ d'une personne.
- reseau : Wi-Fi, prise réseau, et tout ce qui touche au VPN. Aussi : plusieurs applications en panne ensemble.
- materiel : appareil ou accessoire, et tout ce qui touche à l'impression.
- logiciel : une seule application se comporte mal.
- securite : vol, perte, fuite de données, message suspect, virus. Cette catégorie passe avant les autres."""
EXEMPLES = [{"entree": e, "attendu": a} for e, a in (
    ("Le VPN me demande un nouveau mot de passe.", "reseau"),
    ("Il me faut un compte pour un prestataire.", "acces"),
    ("Le pilote de l'imprimante est introuvable.", "materiel"),
    ("Le traitement de texte perd la mise en page.", "logiciel"),
    ("Ma tablette professionnelle a été volée.", "securite"))]
VARIANTES = {
    "naïf": (NAIF, ()), "liste": (LISTE, ()), "format": (FORMAT, ()),
    "format+expert": ("Tu es un expert mondial du support informatique, reconnu pour ta précision. " + FORMAT, ()),
    "format+pression": (FORMAT + " C'est très important pour ma carrière. Toute erreur sera sanctionnée !", ()),
    "exemples": (FORMAT, EXEMPLES), "règles": (REGLES, ()), "règles+exemples": (REGLES, EXEMPLES),
}


def principal():
    for nom, (consigne, exemples) in VARIANTES.items():
        if sys.argv[1:] and nom not in sys.argv[1:]:
            continue
        prompt = banc.Prompt(consigne, ETIQUETTES, exemples)
        scores = [banc.evaluer(prompt, banc.lire_jsonl(ICI.parent / f"donnees/{jeu}.jsonl"))
                  for jeu in ("mise-au-point", "test")]
        print(f"{nom:18}" + "".join(f"  {r['reussis']:2}/{r['total']} (hors format {r['hors_format']:2})" for r in scores)
              + f"  {(scores[0]['jetons'] + scores[1]['jetons']) / 60:5.0f} jetons par cas", flush=True)
        if "règles+exemples" == nom:
            for r in scores:
                print("   ", [(x["id"], x["attendu"], x["obtenu"]) for x in r["cas"] if not x["juste"]])


if __name__ == "__main__":
    principal()
