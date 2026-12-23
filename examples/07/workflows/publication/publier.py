"""Publier un prompt comme du code : contrôles, mesure, décision, trace, retour arrière.

    python3 publier.py candidat examples/07/prompts/triage/v4 [--approuver "raison"]
    python3 publier.py retour
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import shutil
import sys

ICI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ICI.parents[1] / "solution/python3"), str(ICI.parents[1] / "mini-labs/1-exemples")]
import banc  # noqa: E402
import corrige  # noqa: E402

DONNEES = ICI.parents[1] / "donnees"
TAILLE_MAXIMALE = 6000      # En caractères : un prompt qui grossit sans fin finit par coûter cher.


class Arret(Exception):
    """Un nœud refuse de continuer. Rien n'a changé en production."""


def ecrire(chemin, contenu):
    """Écrit à côté, puis renomme : personne ne lit jamais un fichier à moitié écrit."""
    provisoire = chemin.with_suffix(".tmp")
    provisoire.write_text(json.dumps(contenu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    provisoire.replace(chemin)


class Registre:
    def __init__(self, dossier):
        self.dossier, self.pointeur = dossier, dossier / "production.json"
        (dossier / "versions").mkdir(parents=True, exist_ok=True)

    def production(self):
        return json.loads(self.pointeur.read_text(encoding="utf-8")) if self.pointeur.exists() else None

    def noter(self, **faits):
        faits = {"date": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")} | faits
        with open(self.dossier / "journal.jsonl", "a", encoding="utf-8") as journal:
            journal.write(json.dumps(faits, ensure_ascii=False) + "\n")

    def activer(self, prompt, dossier, mesures):
        copie = self.dossier / "versions" / prompt.empreinte     # La copie ne changera plus jamais.
        if not copie.exists():
            shutil.copytree(dossier, copie)
        ancienne = self.production()
        ecrire(self.pointeur, {"version": prompt.empreinte, "mesures": mesures,
                               "precedente": ancienne["version"] if ancienne else None})


def controler(prompt, cas):
    """Nœud 2 : ce qui se vérifie sans appeler le modèle."""
    if etrangers := {e["attendu"] for e in prompt.exemples} - set(prompt.etiquettes):
        raise Arret(f"exemples avec une étiquette inconnue : {sorted(etrangers)}")
    if fuites := corrige.fuites(prompt.exemples, cas):
        raise Arret(f"des cas de notation figurent dans les exemples : {fuites}")
    taille = sum(len(m["content"]) for m in prompt.messages(""))
    if taille > TAILLE_MAXIMALE:
        raise Arret(f"prompt trop long : {taille} caractères, {TAILLE_MAXIMALE} au plus")


def mesurer(prompt, jeu):
    """Nœuds 3 et 6. Le rapport retient aussi quel jeu et quel modèle : sans cela, il ne se compare à rien."""
    fichier = DONNEES / f"{jeu}.jsonl"
    conditions = {"jeu": hashlib.sha256(fichier.read_bytes()).hexdigest()[:12],
                  "modele": os.environ.get("LLM_MODEL") or "faux-llm-1"}
    return banc.evaluer(prompt, banc.lire_jsonl(fichier)) | conditions


def reference(registre, conditions):
    """Nœud 4 : le rapport de la production, refait si le jeu ou le modèle a changé."""
    actuelle = registre.production()
    if not actuelle:
        return None
    rapport = actuelle["mesures"]
    if all(rapport[c] == conditions[c] for c in ("jeu", "modele")):
        return rapport
    return mesurer(banc.Prompt.charger(registre.dossier / "versions" / actuelle["version"]), "mise-au-point")


def publier(registre, dossier, approbation=None):
    prompt = banc.Prompt.charger(dossier)                                                          # Nœud 1
    actuelle = registre.production()
    if actuelle and actuelle["version"] == prompt.empreinte:
        raise Arret("cette version est déjà en production")
    try:
        controler(prompt, [c for jeu in ("mise-au-point", "test") for c in banc.lire_jsonl(DONNEES / f"{jeu}.jsonl")])
        rapport = mesurer(prompt, "mise-au-point")
        avant = reference(registre, rapport)
        if avant:
            bilan = banc.comparer(avant, rapport)                                                  # Nœud 5
            if bilan["decision"] == "refuser":
                raise Arret(f"régression : {len(bilan['perdus'])} cas perdus, {len(bilan['gagnes'])} gagnés")
            if bilan["decision"] == "indecis" and not approbation:
                raise Arret(f"gain non prouvé (p = {bilan['p']}) : ajoutez des cas, ou approuvez avec une raison")
    except Arret as refus:
        registre.noter(evenement="refus", version=prompt.empreinte, motif=str(refus))
        raise
    final = mesurer(prompt, "test")                                                                # Nœud 6
    registre.activer(prompt, dossier, rapport)                                                     # Nœud 7
    registre.noter(evenement="publication", version=prompt.empreinte, approbation=approbation,
                   mise_au_point=f"{rapport['reussis']}/{rapport['total']}", test=f"{final['reussis']}/{final['total']}")
    return prompt.empreinte, rapport, final


def retour(registre):
    """Nœud 8 : le retour n'appelle aucun modèle. Il doit marcher un dimanche soir."""
    actuelle = registre.production()
    if not actuelle or not actuelle["precedente"]:
        raise Arret("aucune version précédente")
    versions = registre.dossier / "versions" / actuelle["precedente"]
    if banc.Prompt.charger(versions).empreinte != actuelle["precedente"]:
        raise Arret("la copie de la version précédente a été modifiée")
    ecrire(registre.pointeur, {"version": actuelle["precedente"], "precedente": None,
                               "mesures": {"jeu": None, "modele": None}})   # À refaire à la prochaine publication.
    registre.noter(evenement="retour", version=actuelle["precedente"], depuis=actuelle["version"])
    return actuelle["precedente"]


def principal():
    analyseur = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    analyseur.add_argument("--registre", type=pathlib.Path, default=ICI / "registre")
    commandes = analyseur.add_subparsers(dest="commande", required=True)
    candidat = commandes.add_parser("candidat")
    candidat.add_argument("dossier", type=pathlib.Path)
    candidat.add_argument("--approuver", metavar="RAISON")
    commandes.add_parser("retour")
    o = analyseur.parse_args()
    registre = Registre(o.registre)
    try:
        if o.commande == "retour":
            print("retour à la version", retour(registre))
        else:
            version, rapport, final = publier(registre, o.dossier, o.approuver)
            print(f"publié {version} : mise au point {rapport['reussis']}/{rapport['total']}, "
                  f"test {final['reussis']}/{final['total']}")
    except (Arret, banc.Usage) as refus:
        sys.exit(f"arrêt : {refus}")


if __name__ == "__main__":
    principal()
