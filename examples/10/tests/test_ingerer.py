"""Contrat commun de l'ingestion. SOLUTION désigne le dossier de l'implémentation."""
import base64
import hashlib
import json
import os
import pathlib
import shlex
import subprocess
import tempfile
import unittest

SOLUTION = os.environ["SOLUTION"]
DONNEES = pathlib.Path(__file__).resolve().parent.parent / "donnees"
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True,
                                      capture_output=True, check=True).stdout)
LONG = "Le service de nuit commence à vingt heures et se termine à six heures, avec une pause de trente minutes au milieu. "


def lignes(chemin):
    return [json.loads(ligne) for ligne in chemin.read_text("utf-8").splitlines()]


class Base(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.racine = pathlib.Path(dossier.name)
        self.sortie = self.racine / "sortie"

    def lancer(self, *arguments, entree="", **environnement):
        retour = subprocess.run([*COMMANDE, *map(str, arguments)], cwd=SOLUTION, input=entree, text=True, encoding="utf-8",
                                capture_output=True, timeout=60, env=os.environ | environnement)
        self.assertEqual(retour.returncode, 0, retour.stderr)
        return retour.stdout

    def ingerer(self, fichiers, sortie=None, **environnement):
        """fichiers : {nom: texte ou octets}, ou une liste de dossiers."""
        if isinstance(fichiers, dict):
            dossier = pathlib.Path(tempfile.mkdtemp(dir=self.racine))
            for nom, contenu in fichiers.items():
                (dossier / nom).write_bytes(contenu if isinstance(contenu, bytes) else contenu.encode())
            fichiers = [dossier]
        self.lancer("dossier", sortie or self.sortie, *fichiers, **environnement)

    def lire(self, nom, sortie=None):
        return lignes((sortie or self.sortie) / f"{nom}.jsonl")

    def motifs(self):
        return {q["source"]: q["motif"] for q in self.lire("quarantaine")}

    def textes(self):
        return [f["texte"] for f in self.lire("fragments")]


class Decouverte(Base):
    def test_dix_documents_propres(self):
        self.ingerer([DONNEES / "propres"])
        documents = self.lire("documents")
        self.assertEqual([d["source"] for d in documents], sorted(f.name for f in (DONNEES / "propres").iterdir()))
        self.assertEqual(self.lire("quarantaine"), [])
        astreinte = documents[1]
        self.assertEqual((astreinte["titre"], astreinte["date"], astreinte["equipe"], astreinte["fragments"]),
                         ("Astreinte", "2026-07-01", "exploitation", 4))

    def test_chaque_fragment_remonte_a_sa_source(self):
        self.ingerer([DONNEES / "propres"])
        for fragment in self.lire("fragments"):
            brut = (DONNEES / "propres" / fragment["source"]).read_bytes()
            self.assertEqual(fragment["empreinte"], hashlib.sha256(brut).hexdigest())
            propre = (self.sortie / "textes" / fragment["source"]).read_text("utf-8").split("\n")
            self.assertEqual("\n".join(propre[fragment["debut"] - 1:fragment["fin"]]), fragment["texte"])

    def test_aucun_mot_perdu(self):
        self.ingerer([DONNEES / "propres"])
        for document in self.lire("documents"):
            propre = (self.sortie / "textes" / document["source"]).read_text("utf-8")
            attendu = " ".join(l for l in propre.split("\n") if not l.startswith("#")).split()
            obtenu = " ".join(f["texte"] for f in self.lire("fragments") if f["source"] == document["source"]).split()
            self.assertEqual(obtenu, attendu)

    def test_tableau_et_code_entiers(self):
        self.ingerer([DONNEES / "propres"], MOTS_MAX="30")
        tableau = [t for t in self.textes() if "| P1 |" in t]
        self.assertEqual(len(tableau), 1)
        self.assertIn("| Priorité |", tableau[0])
        self.assertIn("| P4 |", tableau[0])
        self.assertTrue(all(t.count("```") % 2 == 0 for t in self.textes()))

    def test_diese_dans_le_code(self):
        self.ingerer({"a.md": f"# A\n\n{LONG}\n\n```bash\n# ceci n'est pas un titre\nls\n```\n"})
        self.assertEqual([f["titre"] for f in self.lire("fragments")], ["A"])

    def test_chemin_des_titres(self):
        self.ingerer({"a.md": f"# A\n\n## B\n\n### C\n\n{LONG}\n\n## D\n\n{LONG}{LONG}\n"})
        self.assertEqual([f["titre"] for f in self.lire("fragments")], ["A > B > C", "A > D"])

    def test_taille_maximale(self):
        self.ingerer({"a.md": "# A\n\n" + "\n\n".join([LONG.strip()] * 10)}, MOTS_MAX="50")
        self.assertEqual([f["mots"] for f in self.lire("fragments")], [44] * 5)
        self.assertEqual(len({f["id"] for f in self.lire("fragments")}), 5)


class Application(Base):
    def test_corpus_imparfait(self):
        self.ingerer([DONNEES / "propres", DONNEES / "imparfaits"])
        self.assertEqual(self.motifs(), {
            "a-completer.md": "trop_court", "acces-vpn-ancien.md": "quasi_doublon", "astreinte-imprimee.md": "illisible",
            "comptes-export.txt": "quasi_doublon", "copie-de-sauvegardes.md": "doublon",
            "migration-serveur.md": "secret", "notes-reunion.md": "vide"})
        self.assertEqual(len(self.lire("documents")), 13)

    def test_encodages_repares(self):
        self.ingerer({"a.txt": f"À l'été, {LONG}".encode("cp1252"),
                      "b.md": f"L'été dernier, {LONG} Voilà l’œuvre.".encode().decode("cp1252")})
        documents = {d["source"]: d["corrections"] for d in self.lire("documents")}
        self.assertEqual(documents, {"a.txt": ["windows-1252"], "b.md": ["double-encodage"]})
        self.assertTrue(self.textes()[0].startswith("À l'été, Le service"))
        self.assertTrue(self.textes()[1].endswith("Voilà l’œuvre."))

    def test_texte_correct_laisse_intact(self):
        texte = f"L'âge, « l’œuvre » et Ångström : {LONG}".strip()
        self.ingerer({"a.md": texte})
        self.assertEqual((self.textes(), self.lire("documents")[0]["corrections"]), ([texte], []))

    def test_html(self):
        self.ingerer([DONNEES / "imparfaits"])
        texte = (self.sortie / "textes" / "teletravail.html").read_text("utf-8")
        for absent in ("Annuaire", "suivre", "color", "Vie privée", "trois jours", "<", "&"):
            self.assertNotIn(absent, texte)
        self.assertIn("## Équipement prêté\n\n| Matériel | Durée |\n| Écran | un an |", texte)
        document = [d for d in self.lire("documents") if d["source"] == "teletravail.html"][0]
        self.assertEqual((document["titre"], document["date"]), ("Télétravail", "2026-09-01"))

    def test_caracteres_invisibles(self):
        self.ingerer([DONNEES / "imparfaits"])
        texte = (self.sortie / "textes" / "salles.md").read_text("utf-8")
        self.assertIn("dix minutes est libérée", texte)
        self.assertFalse(set(texte) & set("\r\ufeff\u00a0\u00ad\u200b\u202f"))

    def test_accents_decomposes(self):
        self.ingerer({"a.md": "Cafe\u0301 ouvert. " + LONG})
        self.assertIn("Café", self.textes()[0])

    def test_le_plus_recent_gagne(self):
        corps = f"# Nuit\n\n{LONG}"
        self.ingerer({"a.md": f"---\ndate: 2025-01-01\n---\n{corps}", "z.md": f"---\ndate: 2026-01-01\n---\n{corps}"})
        self.assertEqual(self.motifs(), {"a.md": "doublon"})
        self.assertTrue(self.lire("quarantaine")[0]["detail"].startswith("z.md"))

    def test_secret_jamais_recopie(self):
        self.ingerer([DONNEES / "imparfaits"])
        for fichier in self.sortie.rglob("*"):
            if fichier.is_file():
                self.assertNotIn("Tulipe", fichier.read_text("utf-8"), fichier.name)

    def test_format_sans_extracteur(self):
        self.ingerer({"plan.pdf": b"%PDF-1.7 " + LONG.encode() * 3})
        self.assertEqual(self.motifs(), {"plan.pdf": "format"})


class Rejouable(Base):
    def contenu(self, sortie):
        return {str(f.relative_to(sortie)): f.read_bytes() for f in sortie.rglob("*") if f.is_file()}

    def test_deux_executions_identiques(self):
        dossiers = [DONNEES / "propres", DONNEES / "imparfaits"]
        self.ingerer(dossiers)
        premier = self.contenu(self.sortie)
        self.ingerer(dossiers)
        self.assertEqual(self.contenu(self.sortie), premier)
        autre = self.racine / "ailleurs"
        self.ingerer(list(reversed(dossiers)), sortie=autre)
        self.assertEqual(self.contenu(autre), premier)

    def test_document_disparu(self):
        self.ingerer({"a.md": LONG, "b.md": "Autre sujet. " + LONG[::-1]})
        self.ingerer({"a.md": LONG})
        self.assertEqual([f.name for f in (self.sortie / "textes").iterdir()], ["a.md"])
        self.assertEqual({f["source"] for f in self.lire("fragments")}, {"a.md"})

    def test_identite_stable(self):
        """Ajouter une section au début ne change pas l'identité des suivantes."""
        self.ingerer({"a.md": f"# A\n\n## Nuit\n\n{LONG}"})
        avant = {f["id"] for f in self.lire("fragments")}
        self.ingerer({"a.md": f"# A\n\n## Jour\n\nUne section ajoutée.\n\n## Nuit\n\n{LONG}"})
        self.assertLess(avant, {f["id"] for f in self.lire("fragments")})

    def test_identite_commune_aux_langages(self):
        self.ingerer({"a.md": f"# A\n\n{LONG}"})
        attendu = hashlib.sha256(f"a.md\nA\n1\n{LONG.strip()}".encode()).hexdigest()[:16]
        self.assertEqual(self.lire("fragments")[0]["id"], attendu)


class AuFilDeLEau(Base):
    def message(self, identifiant, source, version, contenu=None):
        corps = {"id": identifiant, "source": source, "version": version, "action": "suppression" if contenu is None else "depot"}
        if contenu is not None:
            corps["contenu"] = base64.b64encode(contenu.encode()).decode()
        return json.dumps(corps) + "\n"

    def suivre(self, *messages):
        return [json.loads(l)["resultat"] for l in self.lancer("messages", self.sortie, entree="".join(messages)).splitlines()]

    def test_message_rejoue(self):
        m = self.message("m1", "a.md", 1, LONG)
        self.assertEqual(self.suivre(m, m), ["ingere", "deja_vu"])
        self.assertEqual(self.suivre(m), ["deja_vu"])  # Après un redémarrage aussi.
        self.assertEqual(len(self.lire("fragments")), 1)

    def test_messages_en_desordre(self):
        self.assertEqual(self.suivre(self.message("m2", "a.md", 2, "Version deux. " + LONG),
                                     self.message("m1", "a.md", 1, "Version une. " + LONG)), ["ingere", "ancien"])
        self.assertTrue(self.textes()[0].startswith("Version deux."))

    def test_suppression_puis_depot_en_retard(self):
        self.assertEqual(self.suivre(self.message("m3", "a.md", 3), self.message("m2", "a.md", 2, LONG)), ["supprime", "ancien"])
        self.assertEqual(self.lire("fragments"), [])

    def test_ordre_indifferent(self):
        """Quel que soit l'ordre d'arrivée, le résultat est celui d'une ingestion par lot."""
        fichiers = {f.name: f.read_text("utf-8") for d in ("propres", "imparfaits") for f in (DONNEES / d).iterdir()
                    if f.name in ("sauvegardes.md", "copie-de-sauvegardes.md", "acces-vpn.md", "acces-vpn-ancien.md", "salles.md")}
        self.ingerer(fichiers)
        attendu = [self.lire(n) for n in ("documents", "fragments", "quarantaine")]
        for i, ordre in enumerate((sorted(fichiers), sorted(fichiers, reverse=True))):
            sortie = self.racine / f"flux{i}"
            self.lancer("messages", sortie, entree="".join(self.message(n, n, 1, fichiers[n]) for n in ordre))
            self.assertEqual([self.lire(n, sortie) for n in ("documents", "fragments", "quarantaine")], attendu)

    def test_quarantaine_puis_correction(self):
        self.assertEqual(self.suivre(self.message("m1", "a.md", 1, "Trop court."), self.message("m2", "a.md", 2, LONG)),
                         ["quarantaine", "ingere"])
        self.assertEqual(self.motifs(), {})

    def test_messages_invalides(self):
        mauvais = ["pas du JSON\n", "{}\n", "[]\n", self.message("m", "../../etc/passwd", 1, LONG),
                   self.message("m", ".cache", 1, LONG), json.dumps({"id": "m", "source": "a.md", "version": "1", "action": "depot", "contenu": ""}) + "\n",
                   json.dumps({"id": "m", "source": "a.md", "version": 1, "action": "depot", "contenu": "***"}) + "\n"]
        self.assertEqual(self.suivre(*mauvais, self.message("bon", "a.md", 1, LONG)), ["invalide"] * 7 + ["ingere"])

    def test_reprise_apres_arret(self):
        self.suivre(self.message("m1", "a.md", 1, LONG))
        (self.sortie / "fragments.jsonl").unlink()
        self.suivre()
        self.assertEqual(len(self.lire("fragments")), 1)


if __name__ == "__main__":
    unittest.main()
