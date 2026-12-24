"""Un graphe HNSW de huit points, construit puis parcouru pas à pas."""
import heapq
import math

POINTS = {"A": (1, 1), "B": (2, 4), "C": (4, 2), "D": (5, 6), "E": (7, 3), "F": (8, 7), "G": (9, 1), "H": (4, 8)}
ETAGES = {"A": 1, "E": 1, "H": 1}       # Tirés au sort en vrai ; fixés ici pour que le calcul se refasse au tableau.
M = 2                                   # Liens créés par point. Le rez-de-chaussée en garde jusqu'à 2 × M.


def explorer(voisins, question, departs, ef, trace=None):
    """Parcours glouton qui garde les « ef » meilleurs points vus et s'arrête quand plus rien ne les améliore."""
    distance = lambda p: math.dist(question, POINTS[p])
    vus = set(departs)
    a_visiter = [(distance(p), p) for p in departs]
    meilleurs = sorted(a_visiter)
    heapq.heapify(a_visiter)
    while a_visiter:
        d, point = heapq.heappop(a_visiter)
        if d > meilleurs[-1][0]:
            break
        for voisin in voisins[point]:
            if voisin not in vus:
                vus.add(voisin)
                heapq.heappush(a_visiter, (distance(voisin), voisin))
                meilleurs = sorted(meilleurs + [(distance(voisin), voisin)])[:ef]
        if trace is not None:
            trace.append(f"visite {point} ({d:.2f}), retient {', '.join(f'{p} {x:.2f}' for x, p in meilleurs)}")
    return [p for _, p in meilleurs], len(vus)


def construire(ef=4):
    graphe, entree = [{}, {}], None     # graphe[étage][point] : ses voisins
    for point, position in POINTS.items():
        haut, departs = ETAGES.get(point, 0), [entree] if entree else []
        for etage in (1, 0):
            voisins = graphe[etage]
            proches = explorer(voisins, position, departs, ef)[0] if departs and departs[0] in voisins else []
            if etage <= haut:
                voisins[point] = proches[:M]
                for autre in proches[:M]:
                    limite = M if etage else 2 * M
                    voisins[autre] = sorted(voisins[autre] + [point], key=lambda p: math.dist(POINTS[autre], POINTS[p]))[:limite]
            departs = proches[:1] or departs
        entree = entree or point
    return graphe, entree


def chercher(graphe, entree, question, ef):
    trace_haute, trace_basse = [], []
    [porte], _ = explorer(graphe[1], question, [entree], 1, trace_haute)
    trouves, vus = explorer(graphe[0], question, [porte], ef, trace_basse)
    return trouves, vus, trace_haute, trace_basse


if __name__ == "__main__":
    graphe, entree = construire()
    for etage in (1, 0):
        print(f"étage {etage} :", "  ".join(f"{p}→{''.join(sorted(v))}" for p, v in graphe[etage].items()))
    question = (1, 6)
    exact = min(POINTS, key=lambda p: math.dist(question, POINTS[p]))
    for ef in (1, 2):
        trouves, vus, haut, bas = chercher(graphe, entree, question, ef)
        print(f"\nquestion {question}, ef = {ef}, départ {entree}")
        for nom, trace in (("étage 1", haut), ("étage 0", bas)):
            for ligne in trace:
                print(f"  {nom} : {ligne}")
        print(f"  réponse {trouves[0]}, exacte {exact}, {vus} points comparés au rez-de-chaussée")
