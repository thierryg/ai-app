"""À vous : réserver une place, sur les versions 1, 2 et 3 du site, avec le même programme."""
import re  # noqa: F401  utile pour l'étape 4

VOULU = {"plaque": "AB-123-CD", "lieu": "Centre", "duree": "2"}


def reserver(page, adresse):
    """Remplit le formulaire et l'envoie. Rend vrai si la page confirme."""
    page.goto(adresse)
    page.fill("#champ-plaque", VOULU["plaque"])                # TODO étape 2 : ce repère ne survit pas à la version 2.
    # TODO étape 3 : le parking, la durée, l'envoi.
    # TODO étape 4 : la version 3 appelle son bouton « Confirmer la réservation ».
    # TODO étape 5 : attendre la confirmation, sans « sleep ».
    return False
