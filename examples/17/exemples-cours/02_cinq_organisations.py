"""Cinq façons de faire travailler les mêmes trois spécialistes sur la même panne. On compte les messages."""
SAVOIR = {"api": "attend la base depuis 02:25", "base": "disque plein depuis 02:24", "paie": "certificat expiré depuis 03:05"}
messages = []


def dire(de, a, texte):
    messages.append((de, a))
    print(f"    {de} → {a} : {texte}")
    return texte


def superviseur():
    """Un chef répartit, puis rassemble. Les spécialistes ne se parlent pas."""
    for s in SAVOIR:
        dire("chef", s, "que voyez-vous ?")
    recus = [dire(s, "chef", constat) for s, constat in SAVOIR.items()]
    return min(recus, key=lambda r: r[-5:])


def passage_de_relais():
    """Un seul parle à la fois. Il garde la demande, ou la passe entière à un autre."""
    qui, constat = "api", SAVOIR["api"]
    while "attend la base" in constat:
        dire(qui, "base", f"à vous ; je sais : {constat}")
        qui, constat = "base", SAVOIR["base"]
    return dire(qui, "utilisateur", constat)


def debat():
    """Deux avis opposés, puis un juge."""
    a = dire("avocat", "juge", SAVOIR["api"])
    b = dire("contradicteur", "juge", SAVOIR["base"])
    dire("juge", "avocat", "le contradicteur a une heure plus ancienne : qu'en dites-vous ?")
    dire("avocat", "juge", "je me range à son avis")
    return min(a, b, key=lambda r: r[-5:])


def tableau_noir():
    """Personne ne se parle : chacun lit et écrit au même endroit."""
    tableau = {}
    for s, constat in SAVOIR.items():
        dire(s, "tableau", constat)
        tableau[s] = constat
    return min(tableau.values(), key=lambda r: r[-5:])


def essaim():
    """Pas de chef : chacun raconte à ses voisins, jusqu'à ce que plus rien ne change."""
    connus = {s: {constat} for s, constat in SAVOIR.items()}
    while any(c != set(SAVOIR.values()) for c in connus.values()):
        for a in SAVOIR:
            for b in SAVOIR:
                if a != b and connus[a] - connus[b]:
                    dire(a, b, f"{len(connus[a] - connus[b])} nouvelle(s)")
                    connus[b] |= connus[a]
    return min(connus["api"], key=lambda r: r[-5:])


for organisation in (superviseur, passage_de_relais, debat, tableau_noir, essaim):
    messages.clear()
    print(organisation.__name__)
    reponse = organisation()
    print(f"  {len(messages)} messages, réponse : {reponse}\n")
