"""Réagir à un code 429 : attendre ce qu'il faut, et savoir renoncer."""


class Abandon(Exception):
    """Plus rien à tenter. Le message dit pourquoi."""


def appeler(envoyer, dormir, hasard, budget, essais=5):
    """« envoyer() » renvoie (code, en-têtes, corps). « budget » : secondes d'attente permises au total."""
    for essai in range(1, essais + 1):
        code, entetes, corps = envoyer()
        if code == 200:
            return corps
        if not (code == 429 or code >= 500):
            raise Abandon(f"HTTP {code} : la requête est en cause, la répéter ne changera rien")
        if entetes.get("x-should-retry") == "false" or corps.get("code") in (
                "insufficient_quota", "enforced_spend_limit_reached"):
            raise Abandon("plafond de dépenses : attendre quelques secondes ne le lèvera pas")
        annonce = entetes.get("retry-after", "")
        attente = (float(annonce) if annonce.isdecimal() else 0) + hasard() * 2 ** (essai - 1)
        if essai == essais or attente > budget:
            raise Abandon(f"HTTP {code} : essais ou budget de temps épuisés")
        budget -= attente
        dormir(attente)
