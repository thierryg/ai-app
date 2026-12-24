#!/usr/bin/env python3
"""Contrôles du dépôt.

    python3 scripts/verifier.py          tous les contrôles hors réseau
    python3 scripts/verifier.py liens    vérifie les adresses web citées
"""
import concurrent.futures
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import conteneur  # noqa: E402

RACINE = conteneur.RACINE
DUREES = {"cours": "cours", "demonstration": "demonstration", "pratique": "pratique", "evaluation": "evaluation"}
GABARITS = {"cours.md": "docs/chapters/{n}/cours.md", "enonce.md": "examples/{n}/enonce.md",
            "solution.md": "examples/{n}/solution/README.md", "verification.md": "docs/chapters/{n}/verification.md",
            "verification-corrige.md": "docs/chapters/{n}/verification-corrige.md",
            "demo.md": "docs/chapters/{n}/demo.md"}
FACULTATIVES = {"Coûts et performance"}
MINIMUM = {"exemples-cours": 6, "mini-labs": 3, "workflows": 1, "incident": 1}
EXCEPTIONS = {"24", "33"}  # Chapitres à format propre, voir PROMPT.md, section 5.
SECRETS = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:sk-(?:ant-|proj-)?[A-Za-z0-9_-]{24,}|gh[pousr]_[A-Za-z0-9]{30,}"
                     r"|AKIA[0-9A-Z]{16}|hf_[A-Za-z0-9]{30,}|xox[abp]-[A-Za-z0-9-]{20,})")


def lire_yaml(chemin):
    import yaml
    return yaml.safe_load((RACINE / chemin).read_text())


def sans_code(texte):
    return re.sub(r"^(```+|~~~+).*?^\1", "", texte, flags=re.S | re.M)


def rediges():
    """Numéros des chapitres dont la rédaction a commencé, hors démonstration."""
    return sorted({d.name for d in (RACINE / "docs/chapters").glob("[0-9][0-9]")} - {"00"})


def syllabus():
    chapitres = lire_yaml("docs/syllabus/programme.yaml")["chapitres"]
    tableau = {}
    for ligne in (RACINE / "PROMPT.md").read_text().splitlines():
        cases = [c.strip() for c in ligne.strip("|").split("|")]
        if len(cases) == 9 and re.fullmatch(r"\d\d", cases[0]):
            tableau[int(cases[0])] = (cases[1], [int(c) for c in cases[3:8]])
    if [c["numero"] for c in chapitres] != sorted(tableau):
        yield "programme.yaml et PROMPT.md ne listent pas les mêmes chapitres"
    for c in chapitres:
        nom = f"chapitre {c['numero']:02d}"
        if (c["titre"], list(c["heures"].values())) != tableau.get(c["numero"]):
            yield f"{nom} : titre ou heures différents de PROMPT.md"
        for activite, cle in DUREES.items():
            total = sum(s["duree"] for s in c["seances"][activite])
            if total != c["heures"][cle] * 60:
                yield f"{nom} : {activite} totalise {total} min au lieu de {c['heures'][cle] * 60}"
        for seances in c["seances"].values():
            for s in seances:
                if not 15 <= s["duree"] <= 45:
                    yield f"{nom} : séquence de {s['duree']} min hors de l'intervalle 15 à 45"
        if any(n >= c["numero"] for n in c["chapitres_requis"]):
            yield f"{nom} : un chapitre requis est postérieur"
        if [o["niveau"] for o in c["objectifs"]] != ["connaître", "expliquer", "développer", "diagnostiquer", "concevoir"]:
            yield f"{nom} : les cinq niveaux d'objectifs ne sont pas couverts"
    encadre = sum(sum(c["heures"].values()) - c["heures"]["personnel"] for c in chapitres)
    pratique = sum(c["heures"]["pratique"] + c["heures"]["demonstration"] for c in chapitres)
    if pratique < 0.6 * encadre:
        yield f"pratique à {pratique / encadre:.0%} des heures encadrées, minimum 60 %"


def inventaire():
    technologies = lire_yaml("docs/inventaire/technologies.yaml")
    noms = [t["nom"] for t in technologies]
    for nom in {n for n in noms if noms.count(n) > 1}:
        yield f"technologie en double : {nom}"
    for t in technologies:
        for champ in ("categorie", "description", "langages", "licence", "chapitre", "traitement", "verifie_le"):
            if not t.get(champ):
                yield f"{t['nom']} : champ « {champ} » absent"
        if t["traitement"] == "pratiqué":
            if t["maintenance"]["etat"] not in ("actif", "norme", "service ou source hors GitHub"):
                yield f"{t['nom']} : pratiquée mais {t['maintenance']['etat']}"
            for champ in ("architecture", "cas_usage", "documentation"):
                if not t.get(champ) and not (champ == "documentation" and t.get("depot")):
                    yield f"{t['nom']} : pratiquée sans « {champ} »"
    pratiquees = sum(t["traitement"] == "pratiqué" for t in technologies)
    if pratiquees > 50:
        yield f"{pratiquees} technologies pratiquées, maximum 50"


def trame():
    for numero in rediges():
        for gabarit, cible in GABARITS.items():
            fichier = RACINE / cible.format(n=numero)
            if numero in EXCEPTIONS and gabarit != "cours.md":
                continue
            if not fichier.exists():
                yield f"chapitre {numero} : {cible.format(n=numero)} absent"
                continue
            attendus = re.findall(r"^# (.+)$", (RACINE / "templates/markdown" / gabarit).read_text(), re.M)
            trouves = re.findall(r"^# (.+)$", sans_code(fichier.read_text()), re.M)
            obligatoires = [t for t in attendus if t not in FACULTATIVES]
            if [t for t in trouves if t in obligatoires] != obligatoires:
                manque = [t for t in obligatoires if t not in trouves]
                yield f"{cible.format(n=numero)} : " + (f"sections absentes {manque}" if manque else "sections dans le désordre")
        if numero not in EXCEPTIONS:
            for dossier, minimum in MINIMUM.items():
                chemin = RACINE / "examples" / numero / dossier
                nombre = len([f for f in chemin.iterdir() if not f.name.startswith(".")]) if chemin.exists() else 0
                if nombre < minimum:
                    yield f"examples/{numero}/{dossier} : {nombre} élément(s), minimum {minimum}"
            diagrammes = len(list((RACINE / "docs/chapters" / numero / "diagrams").glob("*.*")))
            if diagrammes < 5:
                yield f"chapitre {numero} : {diagrammes} diagramme(s), minimum 5"


def slides():
    for fichier in sorted((RACINE / "docs/chapters").glob("*/slides.md")):
        nom = fichier.relative_to(RACINE)
        for bloc in re.split(r"^## ", fichier.read_text(), flags=re.M)[1:]:
            titre = bloc.splitlines()[0]
            corps = re.split(r"^::: *\{?\.?notes", bloc, flags=re.M)
            if len(corps) < 2:
                yield f"{nom} : « {titre} » sans notes de formateur"
            if len(re.findall(r"^- ", sans_code(corps[0]), re.M)) > 5:
                yield f"{nom} : « {titre} » a plus de cinq puces"
            for debut, fin in re.findall(r'lignes="(\d+)-(\d+)"', corps[0]):
                if int(fin) - int(debut) >= 15:
                    yield f"{nom} : « {titre} » montre plus de 15 lignes de code"
            for code in re.findall(r"^```[^\n]*\n(.*?)^```", corps[0], re.S | re.M):
                if code.count("\n") > 15:
                    yield f"{nom} : « {titre} » montre plus de 15 lignes de code"


def references():
    connues = set(re.findall(r"^@\w+\{([^,]+),", (RACINE / "docs/bibliography/references.bib").read_text(), re.M))
    for fichier in [*(RACINE / "docs/chapters").glob("*/*.md"), *(RACINE / "examples").glob("*/**/*.md")]:
        nom, texte = fichier.relative_to(RACINE), fichier.read_text()
        for chemin in re.findall(r'include="([^"]+)"', texte):
            if not (RACINE / chemin).exists():
                yield f"{nom} : code inclus introuvable « {chemin} »"
        corps = re.sub(r"`[^`\n]*`", "", sans_code(texte))
        for image in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", corps):
            if not (fichier.parent / image).exists():
                yield f"{nom} : image introuvable « {image} »"
        ancres = set(re.findall(r"\{#((?:fig|tbl):[\w-]+)", corps))
        for cible in re.findall(r"\[\]\(#((?:fig|tbl):[^)]+)\)", corps):
            if cible not in ancres:
                yield f"{nom} : renvoi sans cible « {cible} »"
        for cle in re.findall(r"(?<![\w.])@([A-Za-z][\w:-]*\d{4}[\w-]*)", corps):
            if cle not in connues:
                yield f"{nom} : référence bibliographique inconnue « {cle} »"


def credits_images():
    for dossier in (RACINE / "docs/chapters").glob("*/images"):
        images = [f.name for f in dossier.iterdir() if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".svg")]
        fichier = dossier / "CREDITS.md"
        credits = fichier.read_text() if fichier.exists() else ""
        for image in images:
            ligne = next((ligne for ligne in credits.splitlines() if image in ligne), "")
            if len([c for c in ligne.strip("| ").split("|") if c.strip()]) < 4:
                yield f"{dossier.relative_to(RACINE)}/{image} : auteur, licence ou source absents de CREDITS.md"


def secrets():
    for fichier in RACINE.rglob("*"):
        relatif = fichier.relative_to(RACINE)
        if fichier.is_file() and not {"build", "output"} & set(relatif.parts) and fichier.stat().st_size < 2_000_000:
            if SECRETS.search(fichier.read_text(errors="ignore")):
                yield f"{relatif} : secret probable"


def adresse_valide(url):
    entetes = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) verification-de-liens"}
    motif = ""
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=entetes), timeout=15):
                return None
        except urllib.error.HTTPError as erreur:
            if erreur.code in (401, 403, 405, 406, 429):
                return f"non vérifiable (HTTP {erreur.code}) : {url}", False
            motif = f"HTTP {erreur.code}"
            if erreur.code in (404, 410):
                break
        except (OSError, ValueError) as erreur:
            motif = type(erreur).__name__
            time.sleep(3)                                       # Trente-deux demandes à la fois : un serveur de noms peut en perdre.
    return f"lien mort ({motif}) : {url}", True


def liens():
    adresses = {}
    fichiers = [RACINE / "PROMPT.md", *(RACINE / "docs").rglob("*.md"), *(RACINE / "docs").rglob("*.bib"),
                *(RACINE / "docs").rglob("*.yaml"), *(RACINE / "examples").rglob("*.md")]
    for fichier in fichiers:
        for url in re.findall(r"https?://(?:[^\s<>()\"'{}`|,]|,(?=[\w-]))+", sans_code(fichier.read_text())):
            if not re.match(r"https?://(?:127\.|[^/.]+(?:[:/]|$)|[^/]+\.exemple(?:[:/]|$))", url):    # Ni poste local, ni nom inventé.
                adresses.setdefault(url.rstrip(".;:*]"), str(fichier.relative_to(RACINE)))
    with concurrent.futures.ThreadPoolExecutor(32) as executeur:
        for (url, origine), resultat in zip(adresses.items(), executeur.map(adresse_valide, adresses)):
            if resultat:
                message, grave = resultat
                if grave:
                    yield f"{message} ({origine})"
                else:
                    print(f"  avertissement, {message}")


def langages():
    """Six langages par atelier. Ce qui reste à porter est déclaré dans docs/langages.yaml, et n'y reste pas une fois fait."""
    regle = lire_yaml(RACINE / "docs/langages.yaml")
    exceptions, a_porter = regle["exceptions"], regle["a_porter"] or {}
    for solution in sorted(RACINE.glob("examples/*/solution")):
        chapitre = solution.parent.name
        if chapitre == "00" or chapitre in exceptions:
            continue
        absents = {nom for nom in regle["obligatoires"] if not (solution / nom / "Makefile").exists()}
        declares = set(a_porter.get(chapitre, []))
        for nom in sorted(absents - declares):
            yield f"examples/{chapitre}/solution : version {nom} absente"
        for nom in sorted(declares - absents):
            yield f"docs/langages.yaml : {chapitre} {nom} est fait, retirez la ligne"
    reste = sum(map(len, a_porter.values()))
    if reste:
        print(f"  avertissement, {reste} versions encore à porter (docs/langages.yaml)")


CONTROLES = {"syllabus": syllabus, "inventaire": inventaire, "trame": trame, "slides": slides,
             "references": references, "credits": credits_images, "langages": langages, "secrets": secrets, "liens": liens}


def principal():
    choix = sys.argv[1:] or [nom for nom in CONTROLES if nom != "liens"]
    if set(choix) - set(CONTROLES):
        sys.exit(f"Contrôles possibles : {', '.join(CONTROLES)}")
    if not conteneur.dans_conteneur("documentation"):
        sys.exit(conteneur.executer("documentation", ["python3", "scripts/verifier.py", *choix], reseau="liens" in choix))
    echecs = 0
    for nom in choix:
        erreurs = list(CONTROLES[nom]())
        echecs += len(erreurs)
        print(f"{'ÉCHEC ' if erreurs else 'réussi'}  {nom}")
        for erreur in erreurs:
            print(f"    {erreur}")
    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    principal()
