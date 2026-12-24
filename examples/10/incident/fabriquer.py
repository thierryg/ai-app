"""Fabrique les fragments de l'incident. Le corpus est fictif, mais le défaut est réel : la version 8 exécute vraiment ce code."""
import json
import pathlib
import random
import re

ICI = pathlib.Path(__file__).parent


def nettoyer_v7(texte):
    return re.sub(r" +", " ", texte)


def nettoyer_v8(texte):
    return re.sub(r" +", " ", texte.encode("utf-8").decode("cp1252", errors="replace"))


def abimer_ocr(texte, hasard):
    """Les erreurs ordinaires d'une page numérisée, présentes depuis toujours."""
    return "".join({"l": "1", "O": "0"}.get(c, c) if hasard.random() < 0.02 else c for c in texte)


def fabriquer():
    hasard = random.Random(8)
    phrases = [p for f in sorted((ICI.parent / "donnees/propres").iterdir())
               for p in re.findall(r"[A-ZÀÉ][^.|`#\n]{50,}\.", f.read_text("utf-8")) if re.search("[éèàêçÉ]", p)]
    fragments = []
    for numero in range(60):
        extracteur = hasard.choice(["texte", "texte", "pdf", "pdf", "ocr"])
        reingere = numero % 3 == 0                       # Un document sur trois a été modifié depuis le 14 décembre.
        jour = f"2026-12-{hasard.randint(14, 18) if reingere else hasard.randint(1, 13):02}"
        for rang in range(hasard.randint(3, 6)):
            texte = hasard.choice(phrases)
            if extracteur == "ocr":
                texte = abimer_ocr(texte, hasard)
            fragments.append({"source": f"doc-{numero:02}.{ {'texte': 'md', 'pdf': 'pdf', 'ocr': 'pdf'}[extracteur]}", "rang": rang,
                              "extracteur": extracteur, "chaine": "8" if reingere else "7",
                              "ingere_le": jour,
                              "texte": (nettoyer_v8 if reingere else nettoyer_v7)(texte)})
    return fragments


if __name__ == "__main__":
    (ICI / "fragments.jsonl").write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in fabriquer()), "utf-8")
