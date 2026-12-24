"""Ingestion documentaire rejouable. La sortie est une fonction de l'entrée : mêmes octets, même résultat.

python3 ingerer.py dossier <sortie> <entrée>...
python3 ingerer.py messages <sortie>             un message JSON par ligne sur l'entrée standard
"""
import base64
import hashlib
import html
import json
import os
import pathlib
import re
import sys
import unicodedata

CHAINE = "1"  # À changer dès qu'une règle change : le lignage indique alors ce qui est à refaire.
MOTS_MAX = int(os.environ.get("MOTS_MAX", "120"))
MOTS_MIN = 20
SEUIL = 0.8
SECRETS = [re.compile(r"(?i)(mot de passe|password|api[_ -]?key|jeton|token)\s*[:=]\s*\S{8,}"),
           re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")]


class Refus(Exception):
    def __init__(self, motif, detail):
        super().__init__(motif)
        self.motif, self.detail = motif, detail


def empreinte(octets):
    return hashlib.sha256(octets).hexdigest()


# --- Des octets au texte propre -------------------------------------------------------------------

def decoder(octets):
    """Renvoie (texte, corrections). UTF-8 d'abord : un texte Windows-1252 accentué n'y est presque jamais valide."""
    try:
        texte = octets.decode("utf-8").removeprefix("\ufeff")
    except UnicodeDecodeError:
        return octets.decode("cp1252", errors="replace"), ["windows-1252"]
    try:  # « Ã© » : du UTF-8 lu une fois de trop en Windows-1252. On refait le chemin à l'envers.
        repare = texte.encode("cp1252").decode("utf-8")
        if repare != texte:
            return repare, ["double-encodage"]
    except UnicodeError:
        pass
    return texte, []


def extraire_html(source):
    """Assez pour des pages simples et connues. Une page quelconque demande un vrai analyseur."""
    metas = {m[1]: html.unescape(m[2]) for m in re.finditer(r'<meta name="(date|equipe)" content="([^"]*)"', source)}
    regles = [(r"(?s)<!--.*?-->", ""),
              (r"(?is)<(script|style|nav|header|footer|aside|form|noscript|template|head)\b.*?</\1\s*>", ""),
              (r"\s+", " "),
              (r"(?i)<h([1-6])\b[^>]*>(.*?)</h\1>", lambda m: "\n\n" + "#" * int(m[1]) + " " + m[2] + "\n\n"),
              (r"(?i)<li\b[^>]*>", "\n- "),
              (r"(?i)<tr\b[^>]*>", "\n|"), (r"(?i)<t[dh]\b[^>]*>", " "), (r"(?i)</t[dh]>", " |"),
              (r"(?i)</?(p|div|ul|ol|table|br|section|main|article|pre)\b[^>]*>", "\n\n"),
              (r"<[^>]+>", "")]
    for motif, remplacement in regles:
        source = re.sub(motif, remplacement, source)
    return html.unescape(source), metas


def normaliser(texte):
    texte = unicodedata.normalize("NFC", texte).replace("\r\n", "\n").replace("\r", "\n")
    texte = re.sub("[\u200b\u200c\u200d\u2060\ufeff\u00ad]", "", texte)
    texte = re.sub("[\u00a0\u202f\u2009]", " ", texte)
    texte = "\n".join(ligne.rstrip(" \t") for ligne in texte.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", texte).strip("\n")


def entete(texte):
    """Sépare les métadonnées placées entre deux lignes « --- »."""
    lignes = texte.split("\n")
    if lignes[0] != "---" or "---" not in lignes[1:]:
        return texte, {}
    fin = lignes.index("---", 1)
    metas = dict(re.split(r":\s*", ligne, maxsplit=1) for ligne in lignes[1:fin] if ":" in ligne)
    return "\n".join(lignes[fin + 1:]).strip("\n"), metas


def controler(texte):
    if "\ufffd" in texte:
        raise Refus("illisible", f"{texte.count(chr(0xfffd))} caractères perdus")
    if len(texte.split()) < MOTS_MIN:
        raise Refus("trop_court", f"{len(texte.split())} mots")
    for motif in SECRETS:
        if trouve := motif.search(texte):  # Le détail donne la ligne, jamais la valeur.
            raise Refus("secret", f"ligne {texte.count(chr(10), 0, trouve.start()) + 1}")


def preparer(source, octets):
    if not octets.strip():
        raise Refus("vide", "0 octet utile")
    extension = pathlib.PurePath(source).suffix.lower()
    if extension not in (".md", ".txt", ".html"):
        raise Refus("format", f"{extension or 'sans extension'} : extraction nécessaire")
    texte, corrections = decoder(octets)
    metas = {}
    if extension == ".html":
        texte, metas = extraire_html(texte)
        texte = "\n".join(re.sub(" {2,}", " ", ligne).strip() for ligne in texte.split("\n"))
    texte, autres = entete(normaliser(texte))
    controler(texte)
    metas |= autres
    titre = re.search(r"(?m)^# (.+)$", texte)
    return {"source": source, "empreinte": empreinte(octets), "chaine": CHAINE, "corrections": corrections,
            "titre": titre[1] if titre else source, "date": metas.get("date", ""), "equipe": metas.get("equipe", ""),
            "mots": len(texte.split()), "texte": texte}


# --- Doublons -------------------------------------------------------------------------------------

def bardeaux(texte, taille=5):
    mots = re.findall(r"[^\W_]+", texte.lower())
    return {" ".join(mots[i:i + taille]) for i in range(max(1, len(mots) - taille + 1))}


def separer_doublons(documents):
    """Garde le plus récent de chaque groupe ; à date égale, le nom le plus court, puis l'ordre alphabétique."""
    ordre = sorted(documents, key=lambda d: (len(d["source"]), d["source"]))
    ordre.sort(key=lambda d: d["date"], reverse=True)
    gardes, refuses = [], []
    for document in ordre:
        ensemble = bardeaux(document["texte"])
        for autre, reference in gardes:
            ressemblance = len(ensemble & reference) / len(ensemble | reference)
            if ressemblance >= SEUIL:
                motif = "doublon" if document["texte"] == autre["texte"] else "quasi_doublon"
                refuses.append((document, motif, f"{autre['source']} à {int(ressemblance * 100)} %"))
                break
        else:
            gardes.append((document, ensemble))
    return [d for d, _ in gardes], refuses


# --- Découpage ------------------------------------------------------------------------------------

def blocs(lignes):
    """Rend (nature, début, fin) en numéros de ligne à partir de 1. Un tableau ou un bloc de code reste entier."""
    i = 0
    while i < len(lignes):
        if not lignes[i].strip():
            i += 1
            continue
        debut = i
        if re.match(r"#{1,6} ", lignes[i]):
            i += 1
            yield "titre", debut + 1, i
        elif lignes[i].startswith("```"):
            i += 1
            while i < len(lignes) and not lignes[i].startswith("```"):
                i += 1
            i = min(i + 1, len(lignes))
            yield "code", debut + 1, i
        else:
            while i < len(lignes) and lignes[i].strip() and not re.match(r"#{1,6} |```", lignes[i]):
                i += 1
            yield "texte", debut + 1, i


def decouper(document):
    """Un fragment ne traverse jamais un titre, et regroupe des blocs entiers jusqu'à MOTS_MAX mots."""
    lignes = document["texte"].split("\n")
    chemin, fragments, courant, deja_vus = {}, [], None, {}

    def fermer():
        nonlocal courant
        if courant:
            debut, fin, mots = courant
            titre, texte = " > ".join(chemin.values()), "\n".join(lignes[debut - 1:fin])
            rang = deja_vus[titre, texte] = deja_vus.get((titre, texte), 0) + 1
            # Sans numéro de ligne : corriger une section ne change pas l'identité des autres.
            identite = "\n".join((document["source"], titre, str(rang), texte))
            fragments.append({"id": empreinte(identite.encode())[:16], "source": document["source"],
                              "empreinte": document["empreinte"], "chaine": CHAINE, "titre": titre,
                              "debut": debut, "fin": fin, "mots": mots, "date": document["date"],
                              "equipe": document["equipe"], "texte": texte})
        courant = None

    for nature, debut, fin in blocs(lignes):
        if nature == "titre":
            fermer()
            niveau, titre = lignes[debut - 1].split(" ", 1)
            chemin = {n: t for n, t in chemin.items() if n < len(niveau)} | {len(niveau): titre.strip()}
            continue
        mots = len(" ".join(lignes[debut - 1:fin]).split())
        if courant and courant[2] + mots > MOTS_MAX:
            fermer()
        courant = (courant[0], fin, courant[2] + mots) if courant else (debut, fin, mots)
    fermer()
    return fragments


# --- Sorties --------------------------------------------------------------------------------------

def ecrire(chemin, contenu):
    """Un lecteur voit l'ancien fichier ou le nouveau, jamais une moitié."""
    provisoire = chemin.with_name(chemin.name + ".tmp")
    provisoire.write_text(contenu, "utf-8")
    provisoire.replace(chemin)


def ingerer(entrees, sortie):
    """entrees : {source: octets}. Recalcule toute la sortie et renvoie les motifs de refus par source."""
    documents, quarantaine = [], []
    for source, octets in entrees.items():
        try:
            documents.append(preparer(source, octets))
        except Refus as refus:
            quarantaine.append({"source": source, "empreinte": empreinte(octets), "motif": refus.motif, "detail": refus.detail})
    gardes, refuses = separer_doublons(documents)
    quarantaine += [{"source": d["source"], "empreinte": d["empreinte"], "motif": m, "detail": t} for d, m, t in refuses]
    par_source = lambda element: element["source"]
    gardes.sort(key=par_source)
    quarantaine.sort(key=par_source)

    textes = sortie / "textes"
    textes.mkdir(parents=True, exist_ok=True)
    fragments = []
    for document in gardes:
        nouveaux = decouper(document)
        fragments += nouveaux
        ecrire(textes / document["source"], document.pop("texte"))
        document["fragments"] = len(nouveaux)
    for perime in {f.name for f in textes.iterdir()} - {d["source"] for d in gardes}:
        (textes / perime).unlink()
    for nom, elements in (("documents", gardes), ("quarantaine", quarantaine), ("fragments", fragments)):
        ecrire(sortie / f"{nom}.jsonl", "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in elements))
    return {q["source"]: q["motif"] for q in quarantaine}, len(gardes), len(fragments)


# --- Au fil de l'eau ------------------------------------------------------------------------------

def valider(ligne):
    message = json.loads(ligne)
    if not (isinstance(message["id"], str) and type(message["version"]) is int
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", message["source"])
            and message["action"] in ("depot", "suppression")):
        raise ValueError("message invalide")
    contenu = message["contenu"] if message["action"] == "depot" else ""
    return message["id"], message["source"], message["version"], message["action"], \
        base64.b64encode(base64.b64decode(contenu, validate=True)).decode()


def suivre(sortie, flux):
    """Chaque message met à jour le dépôt, puis tout est recalculé. Rejouer un message ne change rien."""
    sortie.mkdir(parents=True, exist_ok=True)
    chemin = sortie / "depot.json"
    depot = json.loads(chemin.read_text("utf-8")) if chemin.exists() else {}

    def recalculer():
        return ingerer({s: base64.b64decode(d["contenu"]) for s, d in depot.items() if d["action"] == "depot"}, sortie)

    recalculer()  # Répare une sortie laissée incomplète par un arrêt brutal.
    for ligne in flux:
        try:
            identifiant, source, version, action, contenu = valider(ligne)
        except (ValueError, KeyError, TypeError):
            print(json.dumps({"id": None, "resultat": "invalide"}), flush=True)
            continue
        connue = depot.get(source, {"version": -1})["version"]
        if version <= connue:
            resultat = "ancien" if version < connue else "deja_vu"
        else:
            # Une suppression laisse une trace : sans elle, un vieux dépôt en retard ferait revivre le document.
            depot[source] = {"version": version, "action": action, "contenu": contenu}
            ecrire(chemin, json.dumps(depot, sort_keys=True))
            refus = recalculer()[0]
            resultat = "supprime" if action == "suppression" else "quarantaine" if source in refus else "ingere"
        print(json.dumps({"id": identifiant, "resultat": resultat}), flush=True)


def principal(arguments):
    if len(arguments) >= 3 and arguments[0] == "dossier":
        fichiers = sorted(f for dossier in arguments[2:] for f in pathlib.Path(dossier).iterdir() if f.is_file())
        refus, documents, fragments = ingerer({f.name: f.read_bytes() for f in fichiers}, pathlib.Path(arguments[1]))
        print(json.dumps({"documents": documents, "fragments": fragments, "quarantaine": len(refus)}))
    elif len(arguments) == 2 and arguments[0] == "messages":
        suivre(pathlib.Path(arguments[1]), sys.stdin)
    else:
        sys.exit("Usage : ingerer dossier <sortie> <entrée>... | ingerer messages <sortie>")


if __name__ == "__main__":
    principal(sys.argv[1:])
