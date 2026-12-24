"""Vendredi, 17 h 40. Un message part deux fois à 4 800 clients. Une seule personne a cliqué, une seule fois, dit-elle."""
import threading

DEMANDE = {"id": "d-7", "etat": "en attente", "action": "écrire à 4800 clients"}
journal, envois = [], []
ensemble = threading.Barrier(2)                                  # Deux requêtes au même instant. En vrai, cela arrive parfois. Ici, toujours.


def envoyer(cle):
    envois.append(cle)


def approuver(requete, par):
    demande = dict(DEMANDE)                                      # 1. Lire la demande dans la base.
    if demande["etat"] != "en attente":                          # 2. Vérifier.
        journal.append(f"{requete} {par} : déjà traitée")
        return
    ensemble.wait()
    envoyer(cle=requete)                                         # 3. Agir. La clé est le numéro de la requête.
    DEMANDE["etat"] = "approuvée"                                # 4. Écrire le nouvel état.
    journal.append(f"{requete} {par} : approuvée, message envoyé")


if __name__ == "__main__":
    # Le navigateur n'a pas reçu de réponse en 3 secondes. Le proxy a rejoué la requête tout seul.
    fils = [threading.Thread(target=approuver, args=(r, "ana")) for r in ("req-81", "req-82")]
    for f in fils:
        f.start()
    for f in fils:
        f.join()
    print("\n".join(sorted(journal)))
    print(f"… {len(envois)} envois, demande {DEMANDE['id']} : {DEMANDE['etat']}, 0 erreur")
