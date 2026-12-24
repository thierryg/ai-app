"""Le workflow : la suite des décisions. Aucun appel réseau, aucune horloge, aucun hasard."""
import asyncio
import json
from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError

with workflow.unsafe.imports_passed_through():
    import activites

SEUIL = 1000
TOURS = 6
OUTILS = {"chercher_trains": "trains", "chercher_hotels": "hotels"}
COURT = {"start_to_close_timeout": timedelta(seconds=5),
         "retry_policy": RetryPolicy(initial_interval=timedelta(milliseconds=200), maximum_attempts=4)}
MODELE = {**COURT, "start_to_close_timeout": timedelta(seconds=60)}
# Une annulation ne renonce jamais : sinon, il reste une chambre que personne n'occupera.
TENACE = {"start_to_close_timeout": timedelta(seconds=5),
          "retry_policy": RetryPolicy(initial_interval=timedelta(milliseconds=200), maximum_interval=timedelta(minutes=5))}


class APreciser(Exception):
    pass


@workflow.defn(name="Voyage")
class Voyage:
    def __init__(self):
        self.etape, self.decision = "commence", None

    @workflow.signal
    def decider(self, decision: dict):
        if self.decision is None:                      # La première réponse compte, les suivantes sont ignorées.
            self.decision = decision

    @workflow.query
    def ou_en_est(self) -> str:
        return self.etape

    @workflow.run
    async def run(self, demande: dict) -> dict:
        ident = workflow.info().workflow_id
        rendre = lambda etat, motif="", total=0: {"id": ident, "etat": etat, "motif": motif, "total": total}
        try:
            choix = await self.preparer(demande["texte"])
        except APreciser as erreur:
            return rendre("à préciser", str(erreur))
        total = choix["total"]
        if total >= SEUIL:
            self.etape = "attend l'accord"
            try:
                await workflow.wait_condition(lambda: self.decision is not None,
                                              timeout=timedelta(seconds=demande.get("delai_accord_s", 3 * 24 * 3600)))
            except asyncio.TimeoutError:
                return rendre("expiré", "personne n'a répondu", total)
            if self.decision.get("accord") is not True:
                return rendre("refusé", f"refus de {self.decision.get('par', 'inconnu')}", total)
        return rendre(*await self.reserver(ident, choix), total)

    async def preparer(self, texte):
        """La boucle de l'agent. Chaque appel au modèle et à un outil est une activité : aucun n'est payé deux fois."""
        self.etape = "l'agent prépare"
        messages, prix = [{"role": "user", "content": texte}], {}
        for _ in range(TOURS):
            reponse = await workflow.execute_activity(activites.demander_modele, messages, **MODELE)
            messages.append(reponse)
            if not reponse.get("tool_calls"):
                return self.verifier(reponse.get("content") or "", prix)
            for appel in reponse["tool_calls"]:
                quoi = OUTILS.get(appel["function"]["name"])
                try:
                    ville = json.loads(appel["function"]["arguments"])["ville"]
                except (ValueError, KeyError, TypeError):
                    quoi = None
                trouves = await workflow.execute_activity(activites.chercher, args=[quoi, ville], **COURT) if quoi else []
                prix.update({t["ref"]: t["prix"] for t in trouves})
                messages.append({"role": "tool", "tool_call_id": appel["id"], "content": json.dumps(trouves)})
        raise APreciser("l'agent n'a pas conclu")

    def verifier(self, contenu, prix):
        """Le modèle propose. Les prix viennent du catalogue, jamais de sa réponse."""
        try:
            choix = json.loads(contenu[contenu.index("{"):contenu.rindex("}") + 1])
            train, hotel, nuits = choix["train"], choix["hotel"], choix["nuits"]
            if train not in prix or hotel not in prix or type(nuits) is not int or not 1 <= nuits <= 30:
                raise ValueError
        except (ValueError, KeyError, TypeError):
            raise APreciser("proposition illisible")
        return {"train": train, "hotel": hotel, "nuits": nuits, "total": prix[train] + nuits * prix[hotel]}

    async def reserver(self, ident, choix):
        """La saga : trois actions, et pour chacune son contraire, noté AVANT d'agir."""
        self.etape = "réserve"
        a_defaire = []
        try:
            for action, corps in (("trains", {"ref": choix["train"]}),
                                  ("hotels", {"ref": choix["hotel"], "nuits": choix["nuits"]}),
                                  ("paiements", {"montant": choix["total"]})):
                a_defaire.append(action)
                await workflow.execute_activity(activites.faire, args=[action, f"{ident}-{action}", corps], **COURT)
        except ActivityError as erreur:
            self.etape = "annule"
            for action in reversed(a_defaire):
                await workflow.execute_activity(activites.annuler, args=[action, f"{ident}-{action}"], **TENACE)
            return "annulé", f"{a_defaire[-1]} : {erreur.cause}"
        if workflow.patched("prevenir"):               # Ajouté en version 2. Les voyages commencés avant n'ont pas cette étape.
            await workflow.execute_activity(activites.faire, args=["messages", f"{ident}-messages", {"texte": "Voyage réservé"}], **TENACE)
        return "réservé", ""
