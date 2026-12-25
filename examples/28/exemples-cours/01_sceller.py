"""Le nom d'une version vient de son contenu. Une espace en trop, et c'est une autre version."""
import hashlib

sha = lambda t: hashlib.sha256(t.encode()).hexdigest()
nom = lambda pieces: sha("".join(f"{p}\n{sha(t)}\n" for p, t in sorted(pieces.items())))[:12]

base = {"prompt": "Répondez en une phrase.", "modele": "petit-1", "parametres": '{"temperature": 0}', "index": "[a] Le port est 443."}
essais = {"départ": base, "la même, refaite demain": dict(base), "une espace en trop": base | {"prompt": "Répondez en une phrase. "},
          "un passage corrigé": base | {"index": "[a] Le port est 8443."}, "retour au départ": base | {"prompt": base["prompt"]}}
for titre, pieces in essais.items():
    change = [p for p in base if pieces[p] != base[p]]
    print(f"{titre:26} {nom(pieces)}   {'change : ' + ', '.join(change) if change else ''}")
