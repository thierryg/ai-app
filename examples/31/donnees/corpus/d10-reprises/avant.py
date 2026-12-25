def avec_reprises(action, essais=3):
    """Recommence en cas de panne réseau. Après le dernier essai, l'erreur remonte."""
    for essai in range(1, essais + 1):
        try:
            return action()
        except ConnectionError:
            if essai == essais:
                raise
