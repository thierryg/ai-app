"""Lire le journal de la garde : la chaîne est-elle intacte, et que s'est-il passé ?

python3 lire_journal.py journal.jsonl             docker compose exec garde cat /journal/journal.jsonl | python3 lire_journal.py -
"""
import hashlib
import json
import sys


def verifier(lignes):
    """Rend (événements, numéro de la première ligne fausse ou None)."""
    evenements, precedent = [], "0" * 64
    for n, brute in enumerate(lignes, 1):
        try:
            ligne = json.loads(brute)
            if ligne["precedent"] != precedent or hashlib.sha256((precedent + ligne["evenement"]).encode()).hexdigest() != ligne["empreinte"]:
                return evenements, n
            evenements.append(json.loads(ligne["evenement"]))
            precedent = ligne["empreinte"]
        except (ValueError, KeyError, TypeError):
            return evenements, n
    return evenements, None


if __name__ == "__main__":
    flux = sys.stdin if sys.argv[1] == "-" else open(sys.argv[1], encoding="utf-8")
    evenements, faute = verifier(flux.read().splitlines())
    for e in evenements:
        print(f"{e['date'][11:23]} {e['session'][:6]} {e['utilisateur']:7} {e['decision']:8} {e.get('regle') or '-':13} "
              f"{'lu' if e.get('teinte') else '  '} {e.get('outil', '')} {json.dumps(e.get('arguments', {}), ensure_ascii=False)}")
    dernier = f"Notez ailleurs le nombre de lignes : {len(evenements)}. Une fin coupée ne se voit pas dans la chaîne."
    print(f"\nLigne {faute} : la chaîne est rompue. Tout ce qui suit est suspect." if faute else f"\nChaîne intacte. {dernier}")
