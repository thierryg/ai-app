"""Le même parcours, écrit de trois façons, joué sur les quatre versions du site. Laquelle survit à une refonte ?

    python3 scripts/conteneur.py navigateur python3 examples/31/workflows/navigateur/parcours.py
"""
import time

from playwright.sync_api import Error, sync_playwright
from site_parking import demarrer

VOULU = {"plaque": "AB-123-CD", "lieu": "Port", "duree": "3"}
DELAI = 2500                                                   # Millisecondes. Playwright attend qu'un élément soit prêt, jusqu'à cette limite.


def par_position(page, position):
    """Un enregistreur de clics : il se souvient d'un endroit de l'écran, pas de ce qui s'y trouve."""
    for nom in ("plaque", "duree"):
        page.mouse.click(*position[nom])
        page.keyboard.type(VOULU[nom])
    page.mouse.click(*position["lieu"])
    page.keyboard.type("Port")
    page.keyboard.press("Enter")
    page.mouse.click(*position["envoyer"])


def par_identifiant(page, _):
    page.fill("#champ-plaque", VOULU["plaque"])
    page.select_option("#champ-lieu", VOULU["lieu"])
    page.fill("#champ-duree", VOULU["duree"])
    page.click("#envoyer")


def par_role(page, _):
    page.get_by_label("Plaque").fill(VOULU["plaque"])
    page.get_by_label("Parking").select_option(VOULU["lieu"])
    page.get_by_label("Durée en heures").fill(VOULU["duree"])
    page.get_by_role("button", name="Réserver").click()


def relever(page):
    """Où sont les éléments dans la version 1 ?"""
    centres = {}
    for nom, choix in {"plaque": "#champ-plaque", "lieu": "#champ-lieu", "duree": "#champ-duree", "envoyer": "#envoyer"}.items():
        b = page.locator(choix).bounding_box()
        centres[nom] = (b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
    return centres


def essayer(navigateur, adresse, reservations, version, facon, position):
    page = navigateur.new_page()
    page.set_default_timeout(DELAI)
    reservations.clear()
    debut, raison = time.monotonic(), ""
    try:
        page.goto(f"{adresse}/?v={version}")
        facon(page, position)
        page.get_by_role("status").wait_for()
    except Error as e:
        raison = str(e).splitlines()[0]
    duree = time.monotonic() - debut
    page.close()
    # La page peut dire « réservé » avec une mauvaise plaque. On regarde ce que le serveur a reçu.
    return {"juste": reservations == [VOULU], "recu": list(reservations), "raison": raison, "secondes": round(duree, 1)}


def main():
    adresse, reservations = demarrer()
    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        page = navigateur.new_page()
        page.goto(f"{adresse}/?v=1")
        position = relever(page)
        page.close()
        print(f"{'':16}" + "".join(f"{f'version {v}':>12}" for v in (1, 2, 3, 4)))
        for nom, facon in {"par position": par_position, "par identifiant": par_identifiant, "par rôle": par_role}.items():
            lus = [essayer(navigateur, adresse, reservations, v, facon, position) for v in (1, 2, 3, 4)]
            print(f"{nom:16}" + "".join(f"{'réussi' if r['juste'] else 'MAUVAIS' if r['recu'] else 'échec':>12}" for r in lus))
            for v, r in enumerate(lus, 1):
                if not r["juste"]:
                    print(f"    version {v} : {r['raison'] or r['recu']}")
        navigateur.close()


if __name__ == "__main__":
    main()
