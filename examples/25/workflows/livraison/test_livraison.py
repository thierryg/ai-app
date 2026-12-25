"""Le contrôle du paquet, puis la livraison. Sans cluster. Demande Helm et PyYAML : image « langages »."""
import copy
import itertools
import pathlib
import shutil
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import controler  # noqa: E402
import promouvoir  # noqa: E402

PAQUET = ICI.parents[3] / "fil-rouge/deploiement/plateforme"


@unittest.skipUnless(shutil.which("helm"), "Helm absent : lancez ce test dans l'image « langages »")
class Paquet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.objets = controler.rendre(PAQUET, [PAQUET / "versions.json"])

    def abimer(self, sorte, nom, geste):
        objets = copy.deepcopy(self.objets)
        o = next(o for o in objets if (o["kind"], o["metadata"]["name"]) == (sorte, nom))
        geste(o, objets)
        return " ".join(f"{a} {b}" for a, b in controler.controler(objets))

    def test_le_paquet_est_propre(self):
        self.assertEqual(controler.controler(self.objets), [])
        self.assertEqual(controler.controler(controler.rendre(PAQUET, [ICI / "test-essai.json"])), [])

    def test_chaque_faute_est_vue(self):
        pod = lambda o: o["spec"]["template"]["spec"]            # noqa: E731
        c = lambda o: pod(o)["containers"][0]                    # noqa: E731
        cas = [
            ("sans registre", "Deployment", "api", lambda o, _: c(o).update(image="cursus-ia/api:1")),
            ("sans version", "Deployment", "api", lambda o, _: c(o).update(image="cursus.local/api")),
            ("sans version", "Deployment", "api", lambda o, _: c(o).update(image="cursus.local:5000/api:latest")),
            ("requests absent", "Deployment", "api", lambda o, _: c(o)["resources"].pop("requests")),
            ("limite de mémoire", "StatefulSet", "base", lambda o, _: c(o)["resources"].pop("limits")),
            ("securityContext", "Deployment", "modele", lambda o, _: c(o).pop("securityContext")),
            ("administrateur", "Deployment", "modele", lambda o, _: pod(o).pop("securityContext")),
            ("readinessProbe", "Deployment", "api", lambda o, _: c(o).pop("readinessProbe")),
            ("même question", "Deployment", "api", lambda o, _: c(o).update(livenessProbe=c(o)["readinessProbe"])),
            ("en clair", "Deployment", "api", lambda o, _: c(o)["env"].append({"name": "LLM_API_KEY", "value": "x"})),
            ("clé du cluster", "Deployment", "api", lambda o, _: pod(o).pop("automountServiceAccountToken")),
            ("machine hôte", "Deployment", "api", lambda o, _: pod(o).update(hostNetwork=True)),
            ("PodDisruptionBudget", "PodDisruptionBudget", "api", lambda o, tous: tous.remove(o)),
            ("aucun pod", "Service", "api", lambda o, _: o["spec"].update(selector={"app": "apy"})),
            ("n'existe pas", "Service", "api", lambda o, tous: tous.remove(o)),
            ("ferme tout", "NetworkPolicy", "tout-fermer", lambda o, tous: tous.remove(o)),
            ("ferme tout", "NetworkPolicy", "tout-fermer", lambda o, _: o["spec"].update(policyTypes=["Ingress"])),
            ("base64", "Service", "api", lambda _, tous: tous.append({"kind": "Secret", "metadata": {"name": "x"}})),
        ]
        for attendu, sorte, nom, geste in cas:
            with self.subTest(attendu):
                self.assertIn(attendu, self.abimer(sorte, nom, geste))


class Faux:
    """Un cluster où tout réussit, sauf ce que le test demande."""

    def __init__(self, echec=0.0, demarre=True, propre=True, montee=True):
        self.versions, self.commits = {"api": {"version": "1"}, "essai": {"actif": False, "version": ""}}, []
        self.echec, self.demarre, self.propre, self.montee, self.n = echec, demarre, propre, montee, itertools.count(1)

    def controler(self):
        return self.propre

    def lire(self):
        return copy.deepcopy(self.versions)

    def pousser(self, versions, message):
        self.versions = versions
        self.commits.append(message)
        return message

    def attendre(self, commit):
        return self.demarre if commit.startswith("Essai") else self.montee if commit.startswith("Promotion") else True

    def demander(self):
        n = next(self.n)
        if n % 3 or not self.versions["essai"]["actif"]:
            return "1", True
        return "2", not (self.echec and (n // 3) % round(1 / self.echec) == 0)


class Livraison(unittest.TestCase):
    def jouer(self, **options):
        f, lignes = Faux(**options), []
        r = promouvoir.promouvoir(f, "2", dire=lignes.append)
        return f, r, "\n".join(lignes)

    def test_une_bonne_version_entre(self):
        f, r, _ = self.jouer()
        self.assertTrue(r)
        self.assertEqual(f.commits, ["Essai de 2", "Promotion de 2"])
        self.assertEqual(f.versions, {"api": {"version": "2"}, "essai": {"actif": False, "version": ""}})

    def test_une_mauvaise_ressort(self):
        for options in ({"echec": 0.2}, {"demarre": False}):
            with self.subTest(options):
                f, r, _ = self.jouer(**options)
                self.assertFalse(r)
                self.assertEqual((f.commits, f.versions["api"]["version"], f.versions["essai"]["actif"]), (["Essai de 2", "Retrait de 2"], "1", False))

    def test_un_paquet_sale_ne_part_pas(self):
        self.assertEqual(self.jouer(propre=False)[0].commits, [])

    def test_une_montee_ratee_revient(self):
        f, r, _ = self.jouer(montee=False)
        self.assertEqual((r, f.commits[-1], f.versions["api"]["version"]), (False, "Retrait de 2", "1"))

    def test_pas_de_preuve_pas_de_promotion(self):
        f, lignes = Faux(), []
        self.assertFalse(promouvoir.promouvoir(f, "2", maximum=60, dire=lignes.append))
        self.assertIn("pas de preuve", "\n".join(lignes))

    def test_deja_servie(self):
        f = Faux()
        self.assertFalse(promouvoir.promouvoir(f, "1", dire=lambda _: None))
        self.assertEqual(f.commits, [])


if __name__ == "__main__":
    unittest.main()
