"""Un JSON tronqué peut rester lisible, et faux."""
import json

complet = '{"pannes": ["db-3", "web-01", "mq-4"], "port": 5432}'


def reparer(texte):
    """Ce que font les bibliothèques de « réparation » : fermer ce qui est resté ouvert."""
    fermetures, dans_texte = [], False
    for c in texte:
        if c == '"':
            dans_texte = not dans_texte
        elif not dans_texte and c in "[{":
            fermetures.append("]" if c == "[" else "}")
        elif not dans_texte and c in "]}":
            fermetures.pop()
    return (texte + '"' * dans_texte).rstrip(", ") + "".join(reversed(fermetures))


for limite in (len(complet), 50, 25, 17):
    recu = complet[:limite]
    try:
        json.loads(recu)
        direct = "lisible"
    except ValueError:
        direct = "illisible"
    print(f"{direct:9} {recu}\n   réparé {json.loads(reparer(recu))}")
