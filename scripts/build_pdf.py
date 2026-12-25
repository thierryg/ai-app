#!/usr/bin/env python3
"""Construit les PDF du cursus à partir des sources Markdown.

    python3 scripts/build_pdf.py --chapitre 01 --type slides
    python3 scripts/build_pdf.py --tout
    python3 scripts/build_pdf.py --tout --public etudiant
    python3 scripts/build_pdf.py --complet      un seul PDF : tous les documents des chapitres

Le poste n'a besoin que de Docker et de Python 3 : le script se relance lui-même dans
l'image documentaire. Seuls les documents modifiés sont reconstruits (--forcer pour tout).
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import threading
import unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import conteneur  # noqa: E402

RACINE = conteneur.RACINE
CHAPITRE, EXEMPLE = "docs/chapters/{n}/", "examples/{n}/"
# type : (source, PDF, intitulé, réservé au formateur)
TYPES = {
    "cours": (CHAPITRE + "cours.md", "cours/{n}-cours.pdf", "Cours", False),
    "slides": (CHAPITRE + "slides.md", "slides/{n}-slides.pdf", "Slides", False),
    "verification": (CHAPITRE + "verification.md", "verification/{n}-verification.pdf",
                     "Vérification des acquis", False),
    "atelier": (EXEMPLE + "enonce.md", "ateliers/{n}-atelier.pdf", "Atelier", False),
    "notes": (CHAPITRE + "slides.md", "formateur/{n}-slides-notes.pdf", "Notes du formateur", True),
    "demo": (CHAPITRE + "demo.md", "formateur/{n}-demo.pdf", "Script de démonstration", True),
    "corrige": (CHAPITRE + "verification-corrige.md", "formateur/{n}-verification-corrige.pdf",
                "Corrigé de la vérification", True),
    "solution": (EXEMPLE + "solution/README.md", "formateur/{n}-solution.pdf", "Solution de l'atelier", True),
}
SYLLABUS = {"programme": "Programme", "planning": "Planning détaillé", "competences": "Matrice de compétences"}
DIAGRAMMES = (".puml", ".mmd", ".dot")
VERROU_DIAGRAMMES = threading.Lock()  # Un même diagramme sert au cours et aux slides.
TRAVAUX = min(6, os.cpu_count() or 1)


class Echec(Exception):
    """Erreur attendue, affichée sans trace Python."""


def lancer(commande, contexte, **options):
    retour = subprocess.run(commande, capture_output=True, text=True, **options)
    if retour.returncode:
        detail = (retour.stderr + retour.stdout).strip().splitlines()
        utiles = [] if commande[0] == "pandoc" else [ligne for ligne in detail if re.search(r"^!|^l\.\d+|[Ee]rror|introuvable|absent", ligne)]
        raise Echec(f"{contexte}\n    " + "\n    ".join((utiles or detail)[-12:]))
    return retour


def empreinte(*elements):
    total = hashlib.sha256()
    for element in elements:
        total.update(element.read_bytes() if isinstance(element, pathlib.Path) else str(element).encode())
        total.update(b"\0")
    return total.hexdigest()


def rendre_diagramme(source, cible):
    """Produit un PDF vectoriel à partir d'une source PlantUML, Mermaid ou Graphviz."""
    cible.parent.mkdir(parents=True, exist_ok=True)
    marque = cible.with_suffix(".empreinte")
    charte = {".puml": "templates/diagrammes/charte.puml", ".mmd": "templates/diagrammes/mermaid.json"}
    fichiers = [source] + ([RACINE / charte[source.suffix]] if source.suffix in charte else [])
    valeur = empreinte(*fichiers)
    if cible.exists() and marque.exists() and marque.read_text() == valeur:
        return
    contexte = f"Diagramme en erreur : {source.relative_to(RACINE)}"
    if source.suffix == ".dot":
        lancer(["dot", "-Tpdf", "-Nfontname=Inter", "-Efontname=Inter", "-Gfontname=Inter",
                str(source), "-o", str(cible)], contexte)
    elif source.suffix == ".mmd":
        lancer(["mmdc", "-q", "-p", "/etc/puppeteer.json", "-c", str(RACINE / charte[".mmd"]),
                "-i", str(source), "-o", str(cible)], contexte)
    else:
        svg = lancer(["sh", "-c", 'plantuml -headless -failfast2 -charset UTF-8 -config "$1" -tsvg -pipe < "$2"',
                      "sh", str(RACINE / charte[".puml"]), str(source)], contexte).stdout
        lancer(["rsvg-convert", "-f", "pdf", "-o", str(cible)], contexte, input=svg)
    marque.write_text(valeur)


def alphabetique(terme):
    """« Étape » se range à E, pas après Z."""
    return unicodedata.normalize("NFD", terme.lower()).encode("ascii", "ignore")


def glossaire(dossier):
    import yaml
    fichier = dossier / "glossaire.yaml"
    if not fichier.exists():
        raise Echec(f"Glossaire absent : {fichier.relative_to(RACINE)}")
    entrees = yaml.safe_load(fichier.read_text())
    return "\n".join(f"**{e['terme']}**" + (f" (*{e['anglais']}*)" if e.get("anglais") else "")
                     + f"\n:   {e['definition']}\n" for e in sorted(entrees, key=lambda e: alphabetique(e["terme"])))


def acteurs(familles, legende):
    """Tableau des acteurs d'une ou plusieurs familles, tiré de l'inventaire."""
    import yaml
    familles = familles.split(",")
    fiches = [t for t in yaml.safe_load((RACINE / "docs/inventaire/technologies.yaml").read_text())
              if t["famille"] in familles]
    if not fiches:
        raise Echec(f"Aucun acteur dans l'inventaire pour : {', '.join(familles)}")
    lignes = ["| Acteur | Rôle | État |", "|--------|------------------|------|"]
    for t in sorted(fiches, key=lambda t: t["nom"].lower()):
        note, etat = t.get("note") or "", t["maintenance"]["etat"]
        etat = "service" if etat.startswith("service") else f"**{etat}**" if etat != "actif" else etat
        if "403" in note:
            etat, note = "service, non relu", "" if note.startswith("Page officielle") else note
        editeur = t.get("editeur")
        nom = f"[{t['nom']}]({t['source']})" if t.get("source") else t["nom"]
        lignes.append(f"| {nom}" + (f" ({editeur})" if editeur and editeur.lower() not in t["nom"].lower() else "")
                      + f" | {t['description']}" + (f". *{note}*" if note else "") + f" | {etat} |")
    return "\n".join(lignes) + f"\n\n: {legende} {{#tbl:acteurs-{familles[0]}}}"


def references(texte):
    """Les entrées de bibliographie citées par ce texte : ajouter une source ailleurs n'oblige pas à le recompiler."""
    entrees = re.split(r"^(?=@)", (RACINE / "docs/bibliography/references.bib").read_text(), flags=re.M)
    citees = set(re.findall(r"@([\w:.-]+)", texte))
    return [e for e in entrees if (m := re.match(r"@\w+\{([^,\s]+),", e)) and m[1] in citees]


def controler_pdf(pdf, formation, chapitre, premiere=None):
    """Chaque page doit porter son numéro (seul dans le PDF complet, « page / total » ailleurs), le nom de la formation et celui du chapitre."""
    pages = lancer(["pdftotext", "-layout", str(pdf), "-"], f"Lecture impossible : {pdf}").stdout.split("\f")[:-1]
    def normaliser(texte):
        return re.sub(r"\s+", " ", texte.replace("’", "'")).lower()
    for numero, page in enumerate(pages, 1):
        texte = normaliser(page)
        manque = [nom for nom, present in [
            ("le numéro de page", re.search(r"\d+ ?/ ?\d+" if premiere is None else rf"(?<!\d){premiere + numero}(?!\d)", texte)),
            ("le nom de la formation", normaliser(formation) in texte),
            ("le nom du chapitre", normaliser(chapitre) in texte)] if not present]
        if manque:
            raise Echec(f"{pdf.name}, page {numero} : il manque {', '.join(manque)}")
    return len(pages)


def construire(genre, source, pdf, titre, numero, cursus, forcer, etat, complet=None):
    """Construit un PDF. Renvoie le nombre de pages, ou None s'il est déjà à jour.

    « complet » = nombre de pages précédentes : le document est numéroté comme une partie du PDF complet.
    """
    dossier = source.parent
    texte = source.read_text()
    intitule = TYPES[genre][2] if genre in TYPES else SYLLABUS.get(genre, "Sommaire")
    slides = genre in ("slides", "notes")
    if "<!-- glossaire -->" in texte:
        texte = texte.replace("<!-- glossaire -->", glossaire(dossier))
    texte = re.sub(r"<!-- acteurs ([\w,-]+) : (.+?) -->", lambda m: acteurs(m[1], m[2]), texte)
    sans_code = re.sub(r"^(```+|~~~+).*?^\1", "", texte, flags=re.S | re.M)
    dependances = [RACINE / chemin for chemin in re.findall(r'include="([^"]+)"', texte)]
    diagrammes = []
    for lien in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", sans_code):
        image = dossier / lien
        if not image.exists():
            raise Echec(f"{source.relative_to(RACINE)} : image introuvable « {lien} »")
        dependances.append(image)
        if image.suffix in DIAGRAMMES:
            diagrammes.append(image)
    for fichier in dependances:
        if not fichier.exists():
            raise Echec(f"{source.relative_to(RACINE)} : fichier introuvable « {fichier.relative_to(RACINE)} »")
    communs = [*sorted((RACINE / "templates/latex").iterdir()), RACINE / "templates/pandoc/filtre.lua",
               *sorted((RACINE / "templates/diagrammes").iterdir()),
               pathlib.Path(__file__)]
    valeur = empreinte(texte, titre, complet, json.dumps(cursus, default=str), *references(texte), *dependances, *communs)
    cle = str(pdf.relative_to(RACINE))
    if not forcer and etat.get(cle) == valeur:
        return None
    nom_dossier = str(dossier.relative_to(RACINE)).replace("/", "-")
    with VERROU_DIAGRAMMES:
        for diagramme in diagrammes:
            rendre_diagramme(diagramme, RACINE / "build/diagrammes" / nom_dossier / (diagramme.name + ".pdf"))

    def tex(chaine):
        return re.sub(r"([&%$#_{}])", r"\\\1", str(chaine))
    travail = RACINE / "build/sources" / pdf.stem
    travail.mkdir(parents=True, exist_ok=True)
    entete = travail / "entete.tex"
    commandes = {"nomformation": cursus["formation"], "nomchapitre": titre, "typedocument": intitule,
                 "versioncursus": cursus["version"], "courrielauteur": cursus["courriel"], "datecursus": date_francaise(cursus["date"])}
    entete.write_text("".join(f"\\newcommand{{\\{nom}}}{{{tex(valeur_)}}}\n" for nom, valeur_ in commandes.items())
                      + f"\\input{{templates/latex/{'slides' if slides else 'document'}.tex}}\n"
                      + ("\\setbeameroption{show notes}\n" if genre == "notes" else "")
                      + ("" if slides or numero is None else
                         f"\\renewcommand{{\\thesection}}{{{numero}.\\arabic{{section}}}}\n")
                      + (pagination(slides, pdf.stem, complet) if complet is not None else ""))
    markdown = travail / "document.md"
    markdown.write_text(texte)
    commande = ["pandoc", str(markdown), "--from=markdown+lists_without_preceding_blankline",
                "--standalone", "--lua-filter=templates/pandoc/filtre.lua", "--citeproc",
                "--bibliography=docs/bibliography/references.bib", f"--include-in-header={entete}",
                f"--resource-path={dossier}:.", "--highlight-style=tango",
                "-M", "lang=fr", "-M", f"title={titre}",
                "-M", f"author={cursus['auteur']}", "-M", f"subject={cursus['formation']}",
                "-V", "colorlinks=true", "-V", "linkcolor=primaire", "-V", "urlcolor=primaire",
                "-V", "citecolor=primaire", "-M", "link-citations=true", "-M", "reference-section-title=Bibliographie"]
    if slides:
        commande += ["--to=beamer", "--slide-level=2", "-V", "aspectratio=169", "-V", "fontsize=11pt"]
    else:
        commande += ["--to=latex", "--number-sections", "-V", "documentclass=scrartcl", "-V", "papersize=a4",
                     "-V", "fontsize=11pt", "-V", "geometry=margin=22mm,headheight=16pt"]
        if genre in ("cours", "solution") or genre in SYLLABUS:
            commande += ["--toc", "--toc-depth=2"]
        if genre == "cours":
            commande += ["-V", "lof=true"]
    contexte = f"Échec de {pdf.name} (source : {source.relative_to(RACINE)})"
    latex = travail / f"{pdf.stem}.tex"
    lancer([*commande, "-o", str(latex)], contexte, cwd=RACINE,
           env={**os.environ, "DOSSIER_DIAGRAMMES": f"build/diagrammes/{nom_dossier}/",
                "DOSSIER_SOURCE": f"{dossier.relative_to(RACINE)}/"})
    environnement = {**os.environ, "FORCE_SOURCE_DATE": "1", "openout_any": "a",
                     "SOURCE_DATE_EPOCH": str(epoque(cursus["date"]))}
    for _ in range(3):
        lancer(["lualatex", "-interaction=nonstopmode", "-halt-on-error", "-file-line-error",
                f"-output-directory={travail}", str(latex)], contexte, cwd=RACINE, env=environnement)
    journal = latex.with_suffix(".log").read_text(errors="replace")
    absents = re.findall(r"Reference `([^']+)' on page \S+ undefined|Citation '([^']+)'", journal)
    if absents:
        raise Echec(f"{contexte}\n    renvois inconnus : {sorted({a or b for a, b in absents})}")
    glyphes = sorted(set(re.findall(r"Missing character: There is no (\S+)", journal)))
    if glyphes:
        raise Echec(f"{contexte}\n    caractères absents des polices : {' '.join(glyphes)}")
    debords = [float(x) for x in re.findall(r"Overfull \\[hv]box \(([\d.]+)pt too (?:wide|high)", journal)]
    if max(debords, default=0) > 12:
        print(f"  attention, {pdf.name} : débordement de {max(debords):.0f} pt, à vérifier à l'œil", file=sys.stderr)
    pages = controler_pdf(latex.with_suffix(".pdf"), cursus["formation"], titre, complet)
    pdf.parent.mkdir(parents=True, exist_ok=True)
    pdf.write_bytes(latex.with_suffix(".pdf").read_bytes())
    etat[cle] = valeur
    return pages


def pagination(slides, prefixe, precedentes):
    """Numérotation continue et noms de liens uniques, pour assembler les documents sans conflit.

    Le total n'est pas imprimé : un chapitre de plus obligerait à recompiler tous les autres.
    """
    lignes = [f"\\AddToHook{{begindocument/before}}{{\\renewcommand*{{\\HyperDestNameFilter}}[1]{{{prefixe}.#1}}}}"]
    if slides:
        lignes.append("\\setbeamertemplate{footline}{\\piedformation{\\textbf{"
                      f"\\number\\numexpr\\value{{page}}+{precedentes}\\relax}}}}}}")
    else:
        lignes += [f"\\AtBeginDocument{{\\setcounter{{page}}{{{precedentes + 1}}}}}",
                   "\\ofoot*{\\thepage}"]
    return "\n".join(lignes) + "\n"


def date_francaise(date):
    annee, mois, jour = str(date).split("-")
    noms = ("janvier février mars avril mai juin juillet août septembre octobre novembre décembre").split()
    return f"{'1er' if jour == '01' else int(jour)} {noms[int(mois) - 1]} {annee}"


def epoque(date):
    import datetime
    jour = datetime.date.fromisoformat(str(date))
    return int(datetime.datetime(jour.year, jour.month, jour.day, tzinfo=datetime.timezone.utc).timestamp())


def principal():
    analyseur = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    analyseur.add_argument("--chapitre", help="numéro du chapitre, par exemple 01")
    analyseur.add_argument("--type", choices=[*TYPES, "syllabus"], help="un seul type de document")
    analyseur.add_argument("--tout", action="store_true", help="tous les documents existants")
    analyseur.add_argument("--complet", action="store_true", help="un seul PDF avec tous les documents des chapitres")
    analyseur.add_argument("--public", choices=["etudiant", "formateur"], default="formateur",
                           help="« etudiant » exclut corrigés, solutions et notes")
    analyseur.add_argument("--forcer", action="store_true", help="reconstruit même sans modification")
    options = analyseur.parse_args()
    if not (options.tout or options.complet or options.chapitre) and options.type != "syllabus":
        analyseur.error("précisez --chapitre NN, --type syllabus ou --tout")
    if options.chapitre and not re.fullmatch(r"\d{1,2}", options.chapitre):
        analyseur.error("--chapitre attend un numéro, par exemple 01")
    if not conteneur.dans_conteneur("documentation"):
        etat = RACINE / "build/etat.json"
        # Un PDF supprimé à la main doit être reconstruit.
        if etat.exists():
            connus = json.loads(etat.read_text())
            etat.write_text(json.dumps({c: v for c, v in connus.items() if (RACINE / c).exists()}))
        sys.exit(conteneur.executer("documentation", ["python3", "scripts/build_pdf.py", *sys.argv[1:]],
                                    resultats=("build", "output")))
    import yaml
    cursus = yaml.safe_load((RACINE / "docs/cursus.yaml").read_text())
    annexes = cursus.pop("annexes", {})
    programme = yaml.safe_load((RACINE / "docs/syllabus/programme.yaml").read_text())
    titres = {f"{c['numero']:02d}": f"Chapitre {c['numero']:02d} · {c['titre']}" for c in programme["chapitres"]}
    titres |= {f"{numero:02d}": titre for numero, titre in annexes.items()}

    if options.complet:
        import pdf_complet
        sys.exit(pdf_complet.assembler(cursus, programme["chapitres"], options.public, options.forcer))

    taches = []
    if options.type != "syllabus":
        numeros = [options.chapitre.zfill(2)] if options.chapitre else sorted(titres)
        for numero in numeros:
            if numero not in titres:
                sys.exit(f"Chapitre inconnu : {numero}")
            for genre, (source, pdf, _, reserve) in TYPES.items():
                if (options.type and genre != options.type) or (reserve and options.public == "etudiant"):
                    continue
                chemin = RACINE / source.format(n=numero)
                if chemin.exists():
                    taches.append((genre, chemin, RACINE / "output" / pdf.format(n=numero), titres[numero], numero))
                elif options.chapitre and options.type:
                    sys.exit(f"Source absente : {source.format(n=numero)}")
    if options.type == "syllabus" or (options.tout and not options.type):
        for genre, intitule in SYLLABUS.items():
            taches.append((genre, RACINE / f"docs/syllabus/{genre}.md",
                           RACINE / f"output/syllabus/{genre}.pdf", intitule, None))
    if not taches:
        sys.exit("Aucune source trouvée pour cette demande.")
    fichier_etat = RACINE / "build/etat.json"
    fichier_etat.parent.mkdir(exist_ok=True)
    etat = json.loads(fichier_etat.read_text()) if fichier_etat.exists() else {}
    echecs = 0
    with concurrent.futures.ThreadPoolExecutor(TRAVAUX) as executeur:
        futurs = [(pdf, executeur.submit(construire, genre, source, pdf, titre, numero, cursus, options.forcer, etat))
                  for genre, source, pdf, titre, numero in taches]
    for pdf, futur in futurs:
        try:
            pages = futur.result()
            print(f"{'à jour ' if pages is None else 'produit'}  {pdf.relative_to(RACINE)}"
                  + (f"  ({pages} pages)" if pages else ""))
        except Echec as erreur:
            echecs += 1
            print(f"ÉCHEC    {erreur}", file=sys.stderr)
    fichier_etat.write_text(json.dumps(etat, indent=1, sort_keys=True))
    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    principal()
