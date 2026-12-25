"""Assemble tous les documents Markdown des chapitres rédigés dans un seul PDF.

Appelé par « build_pdf.py --complet ». Un document nouveau est compilé deux fois : la première donne
son nombre de pages, la seconde lui attribue sa place dans une numérotation continue. Les autres ne le sont
que si leur contenu ou leur première page a changé.
"""
import concurrent.futures
import hashlib
import json
import re
import sys

import build_pdf
from build_pdf import RACINE, TYPES

# Ordre de lecture dans un chapitre. « notes » est omis : il reprend les slides.
ORDRE = ("cours", "slides", "atelier", "solution", "verification", "corrige", "demo")
COURT = {"cours": "Cours", "slides": "Slides", "atelier": "Atelier", "solution": "Solution", "verification": "Vérif.", "corrige": "Corrigé", "demo": "Démo"}


def annexes(chapitres):
    """Le glossaire de tous les chapitres, puis toute la bibliographie. Un mot qui a deux sens garde ses deux définitions."""
    import yaml
    termes = {}
    for c in chapitres:
        fichier = RACINE / f"docs/chapters/{c['numero']:02d}/glossaire.yaml"
        for e in yaml.safe_load(fichier.read_text()) if fichier.exists() else []:
            sens = termes.setdefault(e["terme"].lower(), {"terme": e["terme"], "sens": {}})["sens"]
            sens.setdefault((e.get("anglais") or "", e["definition"]), []).append(f"{c['numero']:02d}")
    lignes = []
    for t in sorted(termes.values(), key=lambda t: build_pdf.alphabetique(t["terme"])):
        lignes.append(f"**{t['terme']}**")
        lignes += [f":   {definition}" + (f" *{anglais}*," if anglais else "") + f" chapitre{'s' if len(n) > 1 else ''} {', '.join(n)}."
                   for (anglais, definition), n in t["sens"].items()]
        lignes.append("")
    bib = (RACINE / "docs/bibliography/references.bib").read_text()
    return (f"---\nnocite: '@*'\n---\n\n<!-- {hashlib.sha256(bib.encode()).hexdigest()} -->\n\n# Glossaire général\n\n"
            f"{len(termes)} termes, avec le mot anglais et le chapitre qui les définit. Un même mot peut avoir plusieurs sens.\n\n"
            + "\n".join(lignes) + "\n")


def sommaire(cursus, documents, debuts):
    """Une ligne par chapitre : la longueur du sommaire ne change pas quand on ajoute un chapitre."""
    chapitres = {}
    for document, debut in zip(documents, debuts):
        if document["genre"] == "annexes":
            continue
        chapitres.setdefault(document["titre"], {})[document["genre"]] = f"[{debut + 1}](https://sommaire.invalid/{document['cle']})"
    genres = [g for g in ORDRE if any(g in c for c in chapitres.values())]
    lignes = [f"Ce document réunit les {len(chapitres)} chapitres rédigés du cursus. "
              "Les numéros de page sont continus et les signets du lecteur PDF mènent à chaque section.\n",
              "| Chapitre | " + " | ".join(COURT[g] for g in genres) + " |",
              "|" + "|".join(["--------------------"] + ["----"] * len(genres)) + "|"]
    lignes += [f"| {titre.removeprefix('Chapitre ')} | " + " | ".join(c.get(g, "") for g in genres) + " |" for titre, c in chapitres.items()]
    lignes += ["", f"Glossaire général et bibliographie : page [{debuts[-1] + 1}](https://sommaire.invalid/annexes)."]
    return "\n".join(lignes) + "\n"


def assembler(cursus, chapitres, public, forcer):
    import pypdf
    documents = []
    # Ordre d'enseignement : un chapitre peut porter un numéro plus grand que sa place.
    for c in sorted(chapitres, key=lambda c: c.get("enseigner_apres", c["numero"] - 0.5)):
        numero = f"{c['numero']:02d}"
        for genre in ORDRE:
            source = RACINE / TYPES[genre][0].format(n=numero)
            if source.exists() and not (TYPES[genre][3] and public == "etudiant"):
                documents.append({"cle": f"{numero}-{genre}", "genre": genre, "numero": numero, "source": source,
                                  "titre": f"Chapitre {numero} · {c['titre']}"})
    travail = RACINE / "build/complet"
    travail.mkdir(parents=True, exist_ok=True)
    source = travail / "annexes.md"
    source.write_text(annexes(chapitres))
    build_pdf.SYLLABUS["annexes"] = "Glossaire et bibliographie"
    documents.append({"cle": "annexes", "genre": "annexes", "numero": None, "source": source, "titre": "Annexes"})
    fichier_etat = travail / "etat.json"
    etat = json.loads(fichier_etat.read_text()) if fichier_etat.exists() else {}

    def construire(document, complet):
        pdf = travail / f"{document['cle']}.pdf"
        build_pdf.construire(document["genre"], document["source"], pdf, document["titre"], document["numero"],
                             cursus, forcer, etat, complet)
        return len(pypdf.PdfReader(pdf).pages)

    def tous(positions):
        with concurrent.futures.ThreadPoolExecutor(build_pdf.TRAVAUX) as executeur:
            return list(executeur.map(construire, documents, positions))

    def positions(liminaires, pages):
        debuts = [liminaires + sum(pages[:i]) for i in range(len(pages))]
        return debuts, liminaires + sum(pages)

    pages_connues = etat.get("pages", {})
    pages = [pages_connues.get(d["cle"]) for d in documents]
    liminaires = pages_connues.get("sommaire", 2)
    if None in pages:
        pages = tous([0] * len(documents))
    source = travail / "sommaire.md"
    for _ in range(6):  # Le sommaire et la numérotation se stabilisent en une ou deux passes.
        debuts, total = positions(liminaires, pages)
        source.write_text(sommaire(cursus, documents, debuts))
        build_pdf.construire("sommaire", source, travail / "sommaire.pdf", "Cursus complet", None, cursus, forcer,
                             etat, 0)
        nouveau = len(pypdf.PdfReader(travail / "sommaire.pdf").pages)
        if nouveau != liminaires:  # D'abord le sommaire : sa longueur décale tout le reste.
            liminaires = nouveau
            continue
        nouvelles = tous(debuts)
        if nouvelles == pages:
            break
        pages = nouvelles
    else:
        print("ÉCHEC    la pagination ne se stabilise pas", file=sys.stderr)
        return 1
    etat["pages"] = {**dict(zip((d["cle"] for d in documents), pages)), "sommaire": liminaires}
    fichier_etat.write_text(json.dumps(etat, indent=1, sort_keys=True))

    sortie = pypdf.PdfWriter()
    sortie.append(str(travail / "sommaire.pdf"), outline_item="Sommaire", import_outline=False)
    parent = None
    for i, (document, debut) in enumerate(zip(documents, debuts)):
        sortie.append(str(travail / f"{document['cle']}.pdf"), import_outline=False)
        if i == 0 or documents[i - 1]["numero"] != document["numero"]:
            parent = sortie.add_outline_item(document["titre"], debut, bold=True)
        element = sortie.add_outline_item(TYPES[document["genre"]][2], debut, parent=parent) if document["numero"] else parent
        lecteur = pypdf.PdfReader(travail / f"{document['cle']}.pdf")
        for signet in lecteur.outline:  # Premier niveau seulement : les sections du document.
            if not isinstance(signet, list):
                sortie.add_outline_item(signet.title, debut + lecteur.get_destination_page_number(signet), parent=element)
    relier_sommaire(sortie, liminaires, {d["cle"]: debut for d, debut in zip(documents, debuts)})
    sortie.add_metadata({"/Title": cursus["formation"], "/Author": cursus["auteur"],
                         "/Subject": f"Cursus complet, version {cursus['version']}"})
    cible = RACINE / "output" / ("cursus-complet.pdf" if public == "formateur" else "cursus-complet-etudiant.pdf")
    cible.parent.mkdir(parents=True, exist_ok=True)
    sortie.write(str(cible))
    erreurs = list(controler(cible, total))
    for erreur in erreurs:
        print(f"ÉCHEC    {erreur}", file=sys.stderr)
    print(f"produit  {cible.relative_to(RACINE)}  ({total} pages, {len(documents)} documents)")
    return 1 if erreurs else 0


def relier_sommaire(sortie, liminaires, debuts):
    """Remplace les adresses provisoires du sommaire par des liens vers les pages."""
    from pypdf.generic import ArrayObject, NameObject
    for numero in range(liminaires):
        for reference in sortie.pages[numero].get("/Annots") or []:
            annotation = reference.get_object()
            adresse = str((annotation.get("/A") or {}).get("/URI", ""))
            cle = adresse.removeprefix("https://sommaire.invalid/")
            if cle in debuts:
                del annotation["/A"]
                annotation[NameObject("/Dest")] = ArrayObject(
                    [sortie.pages[debuts[cle]].indirect_reference, NameObject("/Fit")])


def controler(pdf, total):
    """La page n doit porter le numéro n, et chaque lien interne doit mener quelque part."""
    import pypdf
    textes = build_pdf.lancer(["pdftotext", "-layout", str(pdf), "-"], f"Lecture impossible : {pdf}").stdout.split("\f")[:-1]
    if len(textes) != total:
        yield f"{len(textes)} pages au lieu de {total}"
    for numero, texte in enumerate(textes, 1):
        if not re.search(rf"(?<!\d){numero}(?!\d)", "\n".join(texte.strip().splitlines()[-3:])):
            yield f"page {numero} : numéro absent ou faux"
    lecteur = pypdf.PdfReader(pdf)
    connues = lecteur.named_destinations
    for numero, page in enumerate(lecteur.pages, 1):
        for reference in page.get("/Annots") or []:
            annotation = reference.get_object()
            cible = (annotation.get("/A") or {}).get("/D", annotation.get("/Dest"))
            if "sommaire.invalid" in str(annotation.get("/A")):
                yield f"page {numero} : lien du sommaire non relié"
            if isinstance(cible, str) and cible not in connues:
                yield f"page {numero} : lien interne sans cible « {cible} »"
