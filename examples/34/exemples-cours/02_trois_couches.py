"""Un agent complet en trois objets : le fournisseur, la plateforme et l'agent."""
import json


class FournisseurFactice:
    """Couche 1 : reçoit des messages, renvoie du texte ou une demande d'outil. Il n'exécute rien."""

    def completer(self, messages):
        dernier = messages[-1]
        if dernier["role"] == "user":
            return {"outil": "etat_du_depot", "arguments": {"nom": "Flowise"}}
        return {"texte": f"Ne choisissez pas Flowise : son dépôt est {dernier['contenu']}."}


def boucle(fournisseur, outils, question, tours_max=5):
    """Couche 2 : la plateforme fait tourner la boucle, exécute les outils et impose une limite."""
    messages = [{"role": "user", "contenu": question}]
    for tour in range(1, tours_max + 1):
        reponse = fournisseur.completer(messages)
        if "texte" in reponse:
            return reponse["texte"], tour
        resultat = outils[reponse["outil"]](**reponse["arguments"])
        print(f"  tour {tour} : {reponse['outil']}({json.dumps(reponse['arguments'])}) -> {resultat}")
        messages.append({"role": "outil", "contenu": resultat})
    raise RuntimeError(f"aucune réponse après {tours_max} tours")


def agent_de_veille(question, fournisseur):
    """Couche 3 : l'agent est un réglage, avec un but et des outils choisis."""
    etats = {"Flowise": "archivé", "LangGraph": "actif"}
    return boucle(fournisseur, {"etat_du_depot": lambda nom: etats.get(nom, "inconnu")}, question)


if __name__ == "__main__":
    texte, tours = agent_de_veille("Puis-je choisir Flowise ?", FournisseurFactice())
    print(f"{texte} ({tours} tours)")
