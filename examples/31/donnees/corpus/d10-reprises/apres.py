def avec_reprises(action, essais=3):
    """Recommence en cas de panne réseau. Après le dernier essai, l'erreur remonte."""
    for _ in range(essais):
        try:
            return action()
        except ConnectionError:
            continue
