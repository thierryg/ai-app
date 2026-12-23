#!/usr/bin/env python3
"""Génère programme.md, planning.md, competences.md et couverture.md depuis les fichiers YAML.

    python3 scripts/generer_syllabus.py             écrit les fichiers
    python3 scripts/generer_syllabus.py --verifier  échoue si un fichier n'est plus à jour
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import conteneur  # noqa: E402

RACINE = conteneur.RACINE
SYLLABUS = RACINE / "docs/syllabus"
SEMAINES = 28
ACTIVITES = {"cours": "Cours", "demonstration": "Démonstration", "pratique": "Pratique", "evaluation": "Vérification"}
SUPPORTS = {"cours": "slides et cours", "demonstration": "script de démonstration", "mini-lab": "examples/{n}/mini-labs",
            "atelier": "examples/{n}/enonce.md", "incident": "examples/{n}/incident", "evaluation": "verification.md"}
AVIS = "<!-- Fichier généré par scripts/generer_syllabus.py : ne pas modifier à la main. -->\n\n"


def encadrees(chapitre):
    return sum(v for cle, v in chapitre["heures"].items() if cle != "personnel")


def duree(minutes):
    heures, reste = divmod(minutes, 60)
    return f"{heures} h {reste:02d}" if heures and reste else f"{heures} h" if heures else f"{reste} min"


def parties(chapitres):
    groupes = {}
    for chapitre in chapitres:
        groupes.setdefault(chapitre["partie"], []).append(chapitre)
    return groupes


def seances(chapitre):
    """Toutes les séquences encadrées : (activité, type, durée, titre)."""
    for activite, liste in chapitre["seances"].items():
        for seance in liste:
            yield activite, seance.get("type", activite), seance["duree"], seance["titre"]


def programme(donnees, _):
    chapitres = donnees["chapitres"]
    total = {cle: sum(c["heures"][cle] for c in chapitres) for cle in chapitres[0]["heures"]}
    ensemble = sum(total.values())
    cadre = ensemble - total["personnel"]
    pratique = total["demonstration"] + total["pratique"]
    sortie = [f"{len(chapitres)} chapitres, **{ensemble} h**, dont **{cadre} h encadrées** et "
              f"{total['personnel']} h de travail personnel. La pratique (démonstrations et TP) représente "
              f"{pratique} h, soit {pratique * 100 / cadre:.0f} % des heures encadrées.\n"]
    for partie, groupe in parties(chapitres).items():
        sortie.append(f"# {partie} ({sum(sum(c['heures'].values()) for c in groupe)} h)\n")
        for c in groupe:
            requis = ", ".join(f"{n:02d}" for n in c["chapitres_requis"]) or "aucun"
            h = c["heures"]
            sortie.append(f"## Chapitre {c['numero']:02d}. {c['titre']}\n")
            sortie.append(f"**Niveau** : {c['niveau']}. **Durée** : {sum(h.values())} h (cours {h['cours']}, "
                          f"démonstration {h['demonstration']}, pratique {h['pratique']}, personnel {h['personnel']}, "
                          f"vérification {h['evaluation']}). **Chapitres requis** : {requis}. "
                          f"**Prérequis** : {c['prerequis']}.\n")
            sortie += [f"- {s['titre']}" for s in c["seances"]["cours"]]
            if c.get("etude_de_cas"):
                sortie.append(f"\n**Étude de cas** : {c['etude_de_cas']}")
            sortie.append("")
    return "\n".join(sortie)


def repartition(chapitres):
    """Répartit les heures encadrées sur les semaines, à charge égale, dans l'ordre du programme."""
    capacite = sum(encadrees(c) for c in chapitres) / SEMAINES
    semaines, cumul = [{} for _ in range(SEMAINES)], 0.0
    for c in chapitres:
        reste = encadrees(c)
        while reste > 1e-9:
            indice = min(int(cumul / capacite + 1e-9), SEMAINES - 1)
            place = reste if indice == SEMAINES - 1 else min(reste, (indice + 1) * capacite - cumul)
            semaines[indice][c["numero"]] = semaines[indice].get(c["numero"], 0) + place
            cumul += place
            reste -= place
    return capacite, semaines


def planning(donnees, _):
    chapitres = donnees["chapitres"]
    capacite, semaines = repartition(chapitres)
    sortie = ["# Répartition sur deux semestres\n",
              f"Deux semestres de {SEMAINES // 2} semaines, soit environ {f"{capacite:.1f}".replace(".", ",")} h encadrées par semaine. "
              "Un chapitre peut chevaucher deux semaines.\n",
              "| Semestre | Semaine | Chapitres |", "|---|---|----------------|"]
    for indice, contenu in enumerate(semaines):
        sortie.append(f"| {1 + indice // (SEMAINES // 2)} | {indice + 1} | "
                      + ", ".join(f"{n:02d}" for n in contenu) + " |")
    retires = [27, 30, 31, 32]
    gardes = [c for c in chapitres if c["numero"] not in retires]
    approfondissements = sum(s[2] for c in gardes for s in seances(c)
                             if s[1] == "atelier" and s[3].startswith("Approfondissement"))
    court = sum(encadrees(c) for c in gardes) - approfondissements / 60
    sortie += ["", "# Parcours court\n",
               "Si le volume disponible est inférieur, retirer dans cet ordre :\n",
               "1. les options, chapitres 31 et 32 ;",
               "2. les chapitres 27 (fine-tuning) et 30 (AIOps), dont l'essentiel est présenté aux chapitres 03 et 28 ;",
               "3. les séquences « Approfondissement » des ateliers, proposées en travail personnel.\n",
               f"Le parcours passe alors de {sum(encadrees(c) for c in chapitres)} h à **{court:.0f} h encadrées**.\n",
               "# Détail par chapitre\n"]
    for c in chapitres:
        sortie += [f"## Chapitre {c['numero']:02d}. {c['titre']}\n",
                   "| Activité | Durée | Contenu | Support |", "|------|---|----------------|--------|"]
        for activite, genre, minutes, titre in seances(c):
            nom = {"mini-lab": "Mini-lab", "atelier": "Atelier", "incident": "Incident"}.get(genre, ACTIVITES[activite])
            support = SUPPORTS[genre].format(n=f"{c['numero']:02d}")
            sortie.append(f"| {nom} | {duree(minutes)} | {titre} | {support} |")
        sortie.append(f"\nTotal encadré : {encadrees(c)} h. Travail personnel : {c['heures']['personnel']} h.\n")
    return "\n".join(sortie)


def competences(donnees, _):
    sortie = ["Chaque chapitre vise cinq objectifs, du savoir à la conception. Chacun est évalué dans la "
              "vérification du chapitre.\n"]
    for partie, groupe in parties(donnees["chapitres"]).items():
        sortie.append(f"# {partie}\n")
        for c in groupe:
            sortie += [f"## Chapitre {c['numero']:02d}. {c['titre']}\n",
                       "| Niveau | L'étudiant sait… | Critère de réussite |", "|----|------------|------------|"]
            sortie += [f"| {o['niveau'].capitalize()} | {o['enonce']} | {o['critere']} |" for o in c["objectifs"]]
            sortie.append("")
    return "\n".join(sortie)


def couverture(donnees, technologies):
    titres = {c["numero"]: c["titre"] for c in donnees["chapitres"]}
    compte = {d: sum(t["traitement"] == d for t in technologies) for d in ("pratiqué", "comparé", "cité")}
    sortie = [f"{len(technologies)} technologies : {compte['pratiqué']} pratiquées en TP, {compte['comparé']} "
              f"comparées dans le cours, {compte['cité']} citées dans l'inventaire.\n",
              "Un état autre que « actif » est signalé entre parenthèses.\n"]
    for numero, titre in titres.items():
        groupe = [t for t in technologies if t["chapitre"] == numero]
        if not groupe:
            continue
        sortie.append(f"## Chapitre {numero:02d}. {titre}\n")
        for degre in ("pratiqué", "comparé", "cité"):
            noms = [t["nom"] + (f" ({t['maintenance']['etat']})" if t["maintenance"]["etat"] in
                                ("archivé", "arrêté", "peu actif", "introuvable") else "")
                    for t in groupe if t["traitement"] == degre]
            if noms:
                sortie.append(f"- **{degre.capitalize()}** : {', '.join(noms)}.")
        sortie.append("")
    return "\n".join(sortie)


def principal():
    if not conteneur.dans_conteneur("documentation"):
        verifier = "--verifier" in sys.argv
        sys.exit(conteneur.executer("documentation", ["python3", "scripts/generer_syllabus.py", *sys.argv[1:]],
                                    resultats=() if verifier else ("docs/syllabus",)))
    import yaml
    donnees = yaml.safe_load((SYLLABUS / "programme.yaml").read_text())
    technologies = yaml.safe_load((RACINE / "docs/inventaire/technologies.yaml").read_text())
    perimes = []
    for fonction in (programme, planning, competences, couverture):
        fichier = SYLLABUS / f"{fonction.__name__}.md"
        texte = AVIS + fonction(donnees, technologies).rstrip() + "\n"
        if "--verifier" in sys.argv:
            if not fichier.exists() or fichier.read_text() != texte:
                perimes.append(fichier.name)
        else:
            fichier.write_text(texte)
            print(f"écrit  docs/syllabus/{fichier.name}")
    if perimes:
        sys.exit("À régénérer (make syllabus) : " + ", ".join(perimes))


if __name__ == "__main__":
    principal()
