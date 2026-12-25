"""Construit les pièces de départ, à partir de la base documentaire du chapitre 12. À lancer une fois ; le résultat est dans Git."""
import json
import pathlib

ICI = pathlib.Path(__file__).resolve().parent
BASE = ICI.parents[2] / "12/donnees"
lire = lambda nom: [json.loads(l) for l in (BASE / nom).read_text(encoding="utf-8").splitlines()]


def main():
    rang, index = {}, []
    for f in lire("structure.jsonl"):
        nom = f["source"].rsplit(".", 1)[0]
        rang[nom] = rang.get(nom, 0) + 1
        index.append({"id": f"{nom}-{rang[nom]}", "texte": f"{f['titre']}. " + " ".join(f["texte"].split())})
    questions = [q | {"preuves": q["preuves"][:1]} for q in lire("questions.jsonl") + lire("reserve.jsonl") if q["genre"] == "simple"]
    absentes = [q for q in lire("questions.jsonl") if q["genre"] == "absente"][:8]
    jeu = [{"id": f"q{i:02}", "question": q["question"], "attendu": q["attendus"][0] if q["attendus"] else None} for i, q in enumerate(questions + absentes, 1)]
    for nom, lignes in (("index", index), ("jeu", jeu)):
        (ICI / "application" / f"{nom}.jsonl").write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in lignes), encoding="utf-8")
    print(len(index), "passages,", len(jeu), "cas")


if __name__ == "__main__":
    main()
