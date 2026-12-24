"""Le workflow : agir une fois, répondre, puis surveiller. Un fichier à part : il s'exécute dans un bac à sable, sans réseau."""
from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy


@workflow.defn
class Intervention:
    def __init__(self):
        self.reponse = None

    @workflow.update
    async def reponse_de_l_action(self) -> list:
        await workflow.wait_condition(lambda: self.reponse is not None)
        return self.reponse

    async def poster(self, chemin, corps, suffixe=""):
        return await workflow.execute_activity(
            "demander_a_la_salle", args=[chemin, corps, workflow.info().workflow_id + suffixe], result_type=list,
            start_to_close_timeout=timedelta(seconds=15), schedule_to_close_timeout=timedelta(hours=2),
            retry_policy=RetryPolicy(initial_interval=timedelta(seconds=1), maximum_interval=timedelta(seconds=30)))

    @workflow.run
    async def run(self, ordre: dict) -> list:
        self.reponse = await self.poster("/actions", ordre)
        if self.reponse[0] == 200 and ordre["outil"] == "redemarrer":
            service = ordre["arguments"]["service"]
            for _ in range(3):                             # Redémarré n'est pas réparé : on regarde encore pendant trente secondes.
                await workflow.sleep(timedelta(seconds=10))
                etats = (await self.poster("/outils/lister_services", {}))[1]["resultat"]
                if etats[service] != "en marche":
                    texte = f"{service} est de nouveau « {etats[service]} », peu après son redémarrage."
                    message = {"outil": "envoyer_message", "arguments": {"equipe": "astreinte", "texte": texte}}
                    apercu = (await self.poster("/apercu", message))[1]
                    await self.poster("/actions", {**message, "version": apercu["version"]}, "-alerte")
                    break
            await workflow.wait_condition(workflow.all_handlers_finished)
        return self.reponse
