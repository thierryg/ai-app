"""Trois étages réessaient chacun trois fois. Combien d'appels reçoit le service en panne ?"""


def reessayer(fois, faire):
    for essai in range(fois):
        try:
            return faire()
        except ConnectionError:
            if essai == fois - 1:
                raise


def compter(noeud, client, passerelle):
    appels = 0

    def service():
        nonlocal appels
        appels += 1
        raise ConnectionError

    try:
        reessayer(noeud, lambda: reessayer(client, lambda: reessayer(passerelle, service)))
    except ConnectionError:
        pass
    return appels


if __name__ == "__main__":
    print("le nœud seul réessaie             :", compter(3, 1, 1), "appels")
    print("le nœud et la bibliothèque        :", compter(3, 3, 1), "appels")
    print("le nœud, la bibliothèque, le proxy :", compter(3, 3, 3), "appels, pour un seul document")
