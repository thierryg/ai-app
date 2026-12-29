#!/usr/bin/env python3
"""Génère README.md, programme.md, planning.md, competences.md et couverture.md depuis les fichiers YAML.

    python3 scripts/generer_syllabus.py             écrit les fichiers
    python3 scripts/generer_syllabus.py --verifier  échoue si un fichier n'est plus à jour
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import conteneur  # noqa: E402

RACINE = conteneur.RACINE
SYLLABUS = RACINE / "docs/syllabus"
SEMAINES = 28
CATALOGUE = "examples/34/donnees/catalogue.json"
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
    """Répartit les heures encadrées sur les semaines, à charge égale, dans l'ordre d'enseignement."""
    capacite = sum(encadrees(c) for c in chapitres) / SEMAINES
    semaines, cumul = [{} for _ in range(SEMAINES)], 0.0
    for c in sorted(chapitres, key=lambda c: c.get("enseigner_apres", c["numero"] - 0.5)):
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


COUCHES = {"framework-agent": "plateforme", "no-code": "plateforme", "agent-code": "agent", "navigateur": "agent",
           "runtime-local": "infrastructure", "serving": "infrastructure", "gateway": "infrastructure"}


def catalogue(_, technologies):
    """Extrait de l'inventaire utilisé par le chapitre 34 : une fiche JSON par acteur, plateforme ou agent."""
    fiches = []
    for t in technologies:
        couche = t.get("couche") or COUCHES.get(t["famille"])
        if couche:
            fiches.append({"nom": t["nom"], "editeur": t.get("editeur"), "couche": couche, "famille": t["famille"],
                           "description": t["description"], "etat": t["maintenance"]["etat"],
                           "type_licence": t["type_licence"], "depot": t["depot"], "source": t["source"],
                           "chapitre": t["chapitre"], "note": t.get("note"), "verifie_le": str(t["verifie_le"])})
    lignes = ",\n".join("  " + json.dumps(f, ensure_ascii=False) for f in sorted(fiches, key=lambda f: f["nom"].lower()))
    return "[\n" + lignes + "\n]"


def lien(texte, chemin):
    """Lien si le fichier existe déjà, texte simple sinon : le README ne contient jamais de lien mort."""
    return f"[{texte}]({chemin})" if (RACINE / chemin).exists() else texte


def readme(donnees, technologies):
    import yaml
    cursus = yaml.safe_load((RACINE / "docs/cursus.yaml").read_text())
    chapitres = donnees["chapitres"]
    redige = {c["numero"]: (RACINE / f"docs/chapters/{c['numero']:02d}/cours.md").exists() for c in chapitres}
    total = sum(sum(c["heures"].values()) for c in chapitres)
    cadre = sum(encadrees(c) for c in chapitres)
    sortie = [f"# {cursus['formation']}\n",
              f"Cursus de Master, par {cursus['auteur']} (<{cursus['courriel']}>). Version {cursus['version']}.\n",
              f"**{len(chapitres)} chapitres, {total} h dont {cadre} h encadrées, {len(technologies)} technologies "
              f"recensées.** Chapitres rédigés : {sum(redige.values())} sur {len(chapitres)}.\n",
              "## Sommaire\n", "- [Démarrage rapide](#démarrage-rapide)", "- [Vue d'ensemble](#vue-densemble)",
              "- [Table des matières détaillée](#table-des-matières-détaillée)"]
    for i, partie in enumerate(parties(chapitres), 1):
        sortie.append(f"  - [{partie}](#partie-{i})")
    sortie += ["- [Organisation du dépôt](#organisation-du-dépôt)", "- [Documents de référence](#documents-de-référence)\n",
               "## Démarrage rapide\n", "Prérequis : Git, Docker, Python 3.11 ou plus récent.\n",
               "```bash", "make images                    # construit les deux images Docker, une seule fois",
               "make chapitre N=01             # produit les PDF du chapitre 01 dans output/",
               "make -j4 check                 # lance tous les contrôles", "```\n",
               "## Vue d'ensemble\n", "| N° | Chapitre | Niveau | Total | Pratique | État |", "|---|---|---|---|---|---|"]
    for c in chapitres:
        n, h = f"{c['numero']:02d}", c["heures"]
        sortie.append(f"| {n} | [{c['titre']}](#chapitre-{n}) | {c['niveau']} | {sum(h.values())} h | "
                      f"{h['pratique'] + h['demonstration']} h | {'rédigé' if redige[c['numero']] else 'à venir'} |")
    sortie.append("\n## Table des matières détaillée\n")
    for i, (partie, groupe) in enumerate(parties(chapitres).items(), 1):
        sortie += [f'<a id="partie-{i}"></a>\n', f"### {partie}\n"]
        for c in groupe:
            n, h = f"{c['numero']:02d}", c["heures"]
            requis = ", ".join(f"[{r:02d}](#chapitre-{r:02d})" for r in c["chapitres_requis"]) or "aucun"
            sortie += [f'<a id="chapitre-{n}"></a>\n', f"#### Chapitre {n}. {c['titre']}\n",
                       f"{c['niveau']} · {sum(h.values())} h (cours {h['cours']}, démonstration {h['demonstration']}, "
                       f"pratique {h['pratique']}, personnel {h['personnel']}, vérification {h['evaluation']}) · "
                       f"Chapitres requis : {requis}\n", f"Prérequis : {c['prerequis']}.\n"]
            for rang, (titre, activite) in enumerate((("Cours", "cours"), ("Démonstrations", "demonstration"),
                                                      ("Pratique", "pratique"), ("Vérification", "evaluation")), 1):
                sortie.append(f"- **{n}.{rang} {titre}**")
                for j, s in enumerate(c["seances"][activite], 1):
                    genre = {"mini-lab": "Mini-lab : ", "incident": "Incident : "}.get(s.get("type"), "")
                    sortie.append(f"  - {n}.{rang}.{j} {genre}{s['titre']} ({duree(s['duree'])})")
            if c.get("etude_de_cas"):
                sortie.append(f"- **Étude de cas** : {c['etude_de_cas']}")
            if redige[c["numero"]]:
                base = f"docs/chapters/{n}"
                sortie.append("- **Documents** : " + ", ".join([
                    lien("cours", f"{base}/cours.md"), lien("slides", f"{base}/slides.md"),
                    lien("atelier", f"examples/{n}/enonce.md"), lien("solution", f"examples/{n}/solution/README.md"),
                    lien("vérification", f"{base}/verification.md"), lien("démonstration", f"{base}/demo.md")]))
            sortie.append("")
    sortie += ["## Organisation du dépôt\n", "| Dossier | Contenu |", "|---|---|",
               "| `docs/chapters/NN` | cours, slides, vérification, diagrammes, glossaire |",
               "| `examples/NN` | exemples, mini-labs, workflows, incident, atelier et solutions |",
               "| `fil-rouge` | plateforme construite de chapitre en chapitre |",
               "| `docs/syllabus`, `docs/inventaire` | programme et technologies |",
               "| `outils`, `scripts`, `docker`, `templates` | faux serveur LLM, génération, images, gabarits |",
               "| `output` | PDF générés ; seul le cours complet, [cursus-complet.pdf](output/cursus-complet.pdf), est versionné |\n",
               "## Documents de référence\n"]
    for nom, chemin in (("Programme", "docs/syllabus/programme.md"), ("Planning", "docs/syllabus/planning.md"),
                        ("Compétences", "docs/syllabus/competences.md"),
                        ("Couverture des technologies", "docs/syllabus/couverture.md"),
                        ("Avancement", "SUIVI.md"), ("Cahier des charges", "PROMPT.md")):
        sortie.append(f"- {lien(nom, chemin)}")
    return "\n".join(sortie)


def principal():
    if not conteneur.dans_conteneur("documentation"):
        verifier = "--verifier" in sys.argv
        sys.exit(conteneur.executer("documentation", ["python3", "scripts/generer_syllabus.py", *sys.argv[1:]],
                                    resultats=() if verifier else ("docs/syllabus", "README.md", CATALOGUE)))
    import yaml
    donnees = yaml.safe_load((SYLLABUS / "programme.yaml").read_text())
    technologies = yaml.safe_load((RACINE / "docs/inventaire/technologies.yaml").read_text())
    perimes = []
    for fonction in (programme, planning, competences, couverture, catalogue, readme):
        fichier = {readme: RACINE / "README.md", catalogue: RACINE / CATALOGUE}.get(
            fonction, SYLLABUS / f"{fonction.__name__}.md")
        avis = "" if fonction is catalogue else AVIS  # JSON n'admet pas de commentaire.
        texte = avis + fonction(donnees, technologies).rstrip() + "\n"
        if "--verifier" in sys.argv:
            if not fichier.exists() or fichier.read_text() != texte:
                perimes.append(fichier.name)
        else:
            fichier.write_text(texte)
            print(f"écrit  {fichier.relative_to(RACINE)}")
    if perimes:
        sys.exit("À régénérer (make syllabus) : " + ", ".join(perimes))


if __name__ == "__main__":
    principal()
