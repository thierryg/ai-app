"""Réserver une place, sur les versions 1, 2 et 3 du site, avec le même programme."""
import re

VOULU = {"plaque": "AB-123-CD", "lieu": "Centre", "duree": "2"}


def reserver(page, adresse):
    """Remplit le formulaire et l'envoie. Rend vrai si la page confirme."""
    page.goto(adresse)
    page.get_by_label("Plaque").fill(VOULU["plaque"])
    page.get_by_label("Parking").select_option(VOULU["lieu"])
    page.get_by_label("Durée en heures").fill(VOULU["duree"])
    page.get_by_role("button", name=re.compile("réserv", re.IGNORECASE)).click()
    message = page.get_by_role("status")
    message.wait_for()                                         # Attend l'événement, pas une durée.
    return VOULU["plaque"] in message.inner_text()
