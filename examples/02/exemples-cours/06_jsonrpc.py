"""JSON-RPC 2.0 en quarante lignes : le protocole sur lequel repose MCP (chapitre 16)."""
import json

METHODES = {"additionner": lambda a, b: a + b, "etat": lambda: "prêt"}


def erreur(identifiant, code, message):
    return {"jsonrpc": "2.0", "id": identifiant, "error": {"code": code, "message": message}}


def traiter(texte):
    """Renvoie la réponse, ou None pour une notification, qui n'en attend pas."""
    try:
        requete = json.loads(texte)
    except ValueError:
        return erreur(None, -32700, "JSON illisible")
    if not isinstance(requete, dict) or requete.get("jsonrpc") != "2.0" or not isinstance(requete.get("method"), str):
        return erreur(None, -32600, "requête invalide")
    identifiant, parametres = requete.get("id"), requete.get("params", [])
    methode = METHODES.get(requete["method"])
    if methode is None:
        reponse = erreur(identifiant, -32601, "méthode inconnue")
    else:
        try:
            resultat = methode(**parametres) if isinstance(parametres, dict) else methode(*parametres)
            reponse = {"jsonrpc": "2.0", "id": identifiant, "result": resultat}
        except TypeError:
            reponse = erreur(identifiant, -32602, "paramètres invalides")
    return reponse if "id" in requete else None


if __name__ == "__main__":
    for exemple in ('{"jsonrpc": "2.0", "id": 1, "method": "additionner", "params": [2, 3]}',
                    '{"jsonrpc": "2.0", "id": 2, "method": "inconnue"}',
                    '{"jsonrpc": "2.0", "id": 3, "method": "additionner", "params": [2]}',
                    '{"jsonrpc": "2.0", "method": "etat"}', '{"jsonrpc"'):
        print("→", exemple)
        print("←", json.dumps(traiter(exemple), ensure_ascii=False))
