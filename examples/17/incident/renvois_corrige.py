"""La correction : le trajet voyage avec la demande. Celui qui s'y trouve déjà ne la repasse plus, il répond ou il appelle un humain."""
import uuid

from renvois import CONSIGNES, JETONS_PAR_TOUR, Bureau

RELAIS_MAX = 3


class BureauCorrige(Bureau):
    def agent(self, moi, message, tache):
        trajet = [*message.get("trajet", []), moi]
        croit, autre = CONSIGNES[moi]
        if autre in trajet or len(trajet) > RELAIS_MAX:          # Lui repasser la demande ne lui apprendrait rien.
            tache["etat"] = "INPUT_REQUIRED"
            tache["question"] = f"{' → '.join(trajet)} : personne ne prend la demande. {moi} accuse « {croit} ». Qui doit s'en charger ?"
            return tache
        rendue = self.confier(autre, {"messageId": str(uuid.uuid4()), "contextId": message["contextId"], "texte": message["texte"],     # Le texte d'origine, pas mon interprétation.
                                      "trajet": trajet, "avis": [*message.get("avis", []), f"{moi} : {croit}"]})
        tache |= {k: rendue[k] for k in ("etat", "question") if k in rendue}      # Transmettre n'est pas réussir : mon état est celui du suivant.
        return tache


if __name__ == "__main__":
    bureau = BureauCorrige(40)
    fin = bureau.confier("api", {"messageId": "m-1", "contextId": "c-1", "texte": "L'accueil est lent depuis 9 h."})
    print(f"{len(bureau.journal)} tâches, {len(bureau.journal) * JETONS_PAR_TOUR} jetons, état : {fin['etat']}")
    print(fin["question"])
