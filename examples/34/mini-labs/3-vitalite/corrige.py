"""Corrigé : seule une réponse claire autorise une conclusion."""


def interpreter(code, corps, depot_attendu):
    if code == 404:
        return "introuvable", "supprimé, renommé sans redirection, ou devenu privé"
    if code != 200 or not isinstance(corps, dict) or "archived" not in corps:
        return "inconnu", f"réponse {code} : ne rien conclure"
    if corps["archived"]:
        return "archivé", f"dernier envoi le {corps['pushed_at'][:10]}"
    if corps["full_name"].lower() != depot_attendu.lower():
        return "déplacé", corps["full_name"]
    return "vivant", f"dernier envoi le {corps['pushed_at'][:10]}"
