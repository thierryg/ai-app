"""Le contrat du meneur, commun aux six langages. SOLUTION=dossier python3 -m unittest"""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

SOLUTION = pathlib.Path(os.environ.get("SOLUTION", pathlib.Path(__file__).resolve().parents[1] / "solution/python3")).resolve()
REGLES = {"trame_ms": 20, "seuil": 0.5, "seuil_coupure": 0.8, "debut_ms": 60, "coupure_ms": 300, "silence_ms": 600, "parole_min_ms": 200, "silence_max": 0.6,
          "inventions": ["amara.org"], "mots_min": 3, "premiere_max": 8, "phrase_max": 12, "abreviations": ["M."], "memoire": 6, "secours": "Pouvez-vous répéter ?"}


def son(debut, fin, voix=0.9):
    """Des trames de 20 ms, de debut à fin."""
    return [{"type": "son", "t": t, "voix": voix} for t in range(debut, fin, 20)]


def texte(t, tour, mots, silence=0.1):
    return {"type": "texte", "t": t, "tour": tour, "texte": mots, "silence": silence}


def jeton(t, tour, mots):
    return {"type": "jeton", "t": t, "tour": tour, "texte": mots}


def fin(t, tour):
    return {"type": "fin", "t": t, "tour": tour}


def joue(t, tour, phrase, duree=1000):
    return {"type": "lecture", "t": t, "tour": tour, "phrase": phrase, "etat": "debut", "duree": duree}


def joue_fin(t, tour, phrase):
    return {"type": "lecture", "t": t, "tour": tour, "phrase": phrase, "etat": "fin"}


# Une question d'une seconde, puis le silence. Le tour 1 s'ouvre à 1 580 ms.
QUESTION = son(0, 1000) + son(1000, 1600, 0.1)
DEMANDE = QUESTION + [texte(1700, 1, "Quel parking ?")]
REPONSE = DEMANDE + [jeton(1900, 1, "Le parking du Port. Il ferme à minuit ce soir. ")]


class Meneur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run(["make", "-s", "construire"], cwd=SOLUTION, check=True)
        cls.commande = subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, check=True, capture_output=True, text=True).stdout.split()

    def brut(self, entree, code=0, **regles):
        with tempfile.TemporaryDirectory() as d:
            chemin = pathlib.Path(d, "conversation.json")
            chemin.write_text(json.dumps(REGLES | regles), encoding="utf-8")
            r = subprocess.run(self.commande, cwd=SOLUTION, input=entree, capture_output=True, timeout=60, env=os.environ | {"CONVERSATION": str(chemin)})
        self.assertEqual(r.returncode, code, r.stderr.decode())
        return [json.loads(l) for l in r.stdout.decode().splitlines()]

    def lancer(self, *evenements, **regles):
        r = self.brut("".join((e if isinstance(e, str) else json.dumps(e, ensure_ascii=False)) + "\n" for e in evenements).encode(), **regles)
        self.assertEqual(r[-1]["ordre"], "bilan")
        return r[:-1]

    def ordres(self, nom, *evenements, **regles):
        return [o for o in self.lancer(*evenements, **regles) if o.get("ordre") == nom]

    def phrases(self, *morceaux, fini=True, **regles):
        """Ce qui est dit quand le modèle écrit ces morceaux."""
        e = DEMANDE + [jeton(1900 + i, 1, m) for i, m in enumerate(morceaux)] + ([fin(5000, 1)] if fini else [])
        return [o["texte"] for o in self.ordres("dire", *e, **regles)]

    # ---- À qui le tour ? ----
    def test_un_tour(self):
        self.assertEqual(self.lancer(*QUESTION), [{"ordre": "ecouter", "t": 40, "debut": 0}, {"ordre": "transcrire", "t": 1580, "tour": 1, "debut": 0, "fin": 1000}])

    def test_une_hesitation_ne_coupe_pas(self):
        r = self.ordres("transcrire", *son(0, 400), *son(400, 980, 0.1), *son(980, 1400), *son(1400, 2000, 0.1))
        self.assertEqual([(o["debut"], o["fin"]) for o in r], [(0, 1400)])

    def test_seuil_atteint(self):
        self.assertEqual(len(self.ordres("ecouter", *son(0, 60, 0.5))), 1)
        self.assertEqual(self.lancer(*son(0, 200, 0.49)), [])

    def test_bruits_isoles(self):
        self.assertEqual(self.lancer(*son(0, 40), *son(40, 60, 0.1), *son(60, 100)), [])

    def test_trop_court(self):
        r = self.lancer(*son(0, 180), *son(180, 800, 0.1))
        self.assertEqual(r, [{"ordre": "ecouter", "t": 40, "debut": 0}, {"ordre": "ignorer", "t": 760, "raison": "trop court"}])
        self.assertEqual(len(self.ordres("transcrire", *son(0, 200), *son(200, 800, 0.1))), 1)

    def test_debut_retrouve(self):
        self.assertEqual(self.ordres("ecouter", *son(0, 40), *son(40, 500, 0.1), *son(500, 700))[0], {"ordre": "ecouter", "t": 540, "debut": 500})

    # ---- La transcription ----
    def test_demander(self):
        r = self.ordres("demander", *QUESTION, texte(1700, 1, "  Quel \n parking ? "))
        self.assertEqual(r, [{"ordre": "demander", "t": 1700, "tour": 1, "messages": [{"role": "user", "texte": "Quel parking ?"}]}])

    def test_transcriptions_ecartees(self):
        for t, raison in ((texte(1700, 1, " \n"), "vide"), (texte(1700, 1, "Bonjour", 0.61), "silence"), (texte(1700, 1, "Sous-titres : Amara.ORG É"), "invention")):
            self.assertEqual(self.lancer(*QUESTION, t)[2:], [{"ordre": "ignorer", "t": 1700, "raison": raison}])
        self.assertEqual(len(self.ordres("demander", *QUESTION, texte(1700, 1, "Bonjour", 0.6))), 1)

    def test_ecartee_puis_nouveau_tour(self):
        r = self.ordres("demander", *QUESTION, texte(1700, 1, ""), *son(2000, 3000), *son(3000, 3600, 0.1), texte(3700, 2, "Allô ?"))
        self.assertEqual((r[0]["tour"], r[0]["messages"]), (2, [{"role": "user", "texte": "Allô ?"}]))

    def test_transcription_en_double(self):
        self.assertEqual(len(self.ordres("demander", *DEMANDE, texte(1750, 1, "Quel parking ?"), texte(1760, 7, "Quoi ?"))), 1)

    # ---- Les phrases ----
    def test_phrase_des_qu_elle_est_finie(self):
        r = self.ordres("dire", *DEMANDE, jeton(1900, 1, "Le parking du Po"), jeton(1950, 1, "rt."), jeton(2000, 1, " Il"), fin(2100, 1))
        self.assertEqual(r, [{"ordre": "dire", "t": 2000, "tour": 1, "phrase": 1, "texte": "Le parking du Port."}, {"ordre": "dire", "t": 2100, "tour": 1, "phrase": 2, "texte": "Il"}])

    def test_fins_de_phrase(self):
        self.assertEqual(self.phrases("Vous venez quand ? Je suis là ! On verra bien… Et après. Fin."), ["Vous venez quand ?", "Je suis là !", "On verra bien…", "Et après. Fin."])

    def test_abreviation_et_nombre(self):
        self.assertEqual(self.phrases("Bonjour cher M. Petit. Cela fait 3.5 euros. C'était en 2026. Merci."), ["Bonjour cher M. Petit.", "Cela fait 3.5 euros.", "C'était en 2026.", "Merci."])

    def test_liste(self):
        self.assertEqual(self.phrases("1. Prenez votre ticket. - **Payez** à la `borne`.", mots_min=1), ["1. Prenez votre ticket.", "Payez à la borne."])

    def test_rien_que_du_decor(self):
        self.assertEqual(self.phrases("** # - \n"), ["Pouvez-vous répéter ?"])

    def test_premiere_phrase_plus_courte(self):
        self.assertEqual(self.phrases("a b c d e f g h i j k l m n o p q r s t u"), ["a b c d e f g h", "i j k l m n o p q r s t", "u"])

    def test_coupe_a_la_virgule(self):
        self.assertEqual(self.phrases("un, deux trois quatre, cinq six sept huit neuf"), ["un, deux trois quatre,", "cinq six sept huit neuf"])
        self.assertEqual(self.phrases("un, deux trois quatre cinq six sept huit neuf"), ["un, deux trois quatre cinq six sept huit", "neuf"])

    def test_blancs_varies(self):
        self.assertEqual(self.phrases("Le\tport est\nouvert.\r\nVenez vite donc."), ["Le port est ouvert.", "Venez vite donc."])

    def test_modele_muet(self):
        self.assertEqual(self.phrases(), ["Pouvez-vous répéter ?"])

    # ---- La voix et la latence ----
    def test_latence(self):
        r = self.ordres("latence", *REPONSE, joue(2150, 1, 1), joue_fin(3150, 1, 1), joue(3160, 1, 2))
        self.assertEqual(r, [{"ordre": "latence", "t": 2150, "tour": 1, "attente": 580, "transcription": 120, "modele": 200, "voix": 250, "total": 1150}])

    def test_fini(self):
        suite = [fin(2000, 1), joue(2100, 1, 1), joue_fin(3100, 1, 1), joue(3100, 1, 2), joue_fin(4100, 1, 2)]
        self.assertEqual(self.lancer(*REPONSE, *suite)[-1], {"ordre": "fini", "t": 4100, "tour": 1})
        self.assertEqual(self.ordres("fini", *REPONSE, *suite[:-1]), [])

    def test_fin_du_modele_apres_la_voix(self):
        r = self.ordres("fini", *REPONSE, joue(2100, 1, 1), joue_fin(3100, 1, 1), joue(3100, 1, 2), joue_fin(4100, 1, 2), fin(4200, 1))
        self.assertEqual(r, [{"ordre": "fini", "t": 4200, "tour": 1}])

    def test_lecture_inattendue(self):
        for e in (joue(2000, 1, 2), joue(2000, 1, 3), joue_fin(2000, 1, 1)):
            self.assertEqual(self.lancer(*REPONSE, e)[-1], {"erreur": f"ligne {len(REPONSE) + 1} : lecture inattendue"})
        self.assertIn("inattendue", self.lancer(*REPONSE, joue(2000, 1, 1), joue(2001, 1, 1))[-1]["erreur"])
        self.assertIn("inattendue", self.lancer(*REPONSE, joue(2000, 1, 1), joue_fin(2001, 1, 2))[-1]["erreur"])

    # ---- L'interruption ----
    def test_interruption(self):
        r = self.lancer(*REPONSE, joue(2000, 1, 1), joue_fin(3000, 1, 1), joue(3000, 1, 2, 1000), *son(3300, 3700))
        self.assertEqual(r[-2:], [{"ordre": "taire", "t": 3580, "tour": 1, "entendu": "Le parking du Port. Il ferme à"}, {"ordre": "ecouter", "t": 3580, "debut": 3300}])

    def test_la_memoire_garde_ce_qui_a_ete_entendu(self):
        r = self.ordres("demander", *REPONSE, joue(2000, 1, 1), joue_fin(3000, 1, 1), *son(3020, 4000), *son(4000, 4600, 0.1), texte(4700, 2, "Et demain ?"))
        self.assertEqual(r[-1]["messages"], [{"role": "user", "texte": "Quel parking ?"}, {"role": "assistant", "texte": "Le parking du Port."}, {"role": "user", "texte": "Et demain ?"}])

    def test_rien_entendu(self):
        r = self.lancer(*REPONSE, *son(2000, 3000), *son(3000, 3600, 0.1), texte(3700, 2, "Celui du port."))
        self.assertEqual([o["entendu"] for o in r if o["ordre"] == "taire"], [""])
        self.assertEqual(r[-1]["messages"], [{"role": "user", "texte": "Quel parking ? Celui du port."}])

    def test_phrase_longue_deja_dite(self):
        r = self.ordres("taire", *REPONSE, joue(2000, 1, 1, 100), *son(3000, 3400))
        self.assertEqual(r[0]["entendu"], "Le parking du Port.")

    def test_une_toux_ne_coupe_pas(self):
        self.assertEqual(self.ordres("taire", *REPONSE, joue(2000, 1, 1), *son(2100, 2380), *son(2380, 2500, 0.1)), [])
        self.assertEqual(self.ordres("taire", *DEMANDE, *son(1800, 2080), *son(2080, 3000, 0.1)), [])

    def test_l_echo_ne_coupe_pas(self):
        self.assertEqual(self.ordres("taire", *REPONSE, joue(2000, 1, 1), *son(2100, 2900, 0.79)), [])
        self.assertEqual(len(self.ordres("taire", *REPONSE, joue(2000, 1, 1), *son(2100, 2900, 0.8))), 1)
        self.assertEqual(len(self.ordres("taire", *REPONSE, *son(2100, 2900, 0.6))), 1)      # Personne ne parle : pas d'écho.

    def test_voix_basse_apres_la_coupure(self):
        r = self.ordres("transcrire", *REPONSE, joue(2000, 1, 1), *son(2100, 2400), *son(2400, 3000, 0.6), *son(3000, 3600, 0.1))
        self.assertEqual((r[-1]["debut"], r[-1]["fin"]), (2100, 3000))

    def test_reprise_avant_la_transcription(self):
        r = self.lancer(*QUESTION, *son(1600, 2600), texte(2600, 1, "Je voudrais"), *son(2600, 3200, 0.1), texte(3300, 2, "deux places."))
        self.assertEqual([o["ordre"] for o in r], ["ecouter", "transcrire", "taire", "ecouter", "transcrire", "demander"])
        self.assertEqual(r[-1]["messages"], [{"role": "user", "texte": "Je voudrais deux places."}])

    def test_restes_d_un_tour_coupe(self):
        r = self.lancer(*REPONSE, joue(2000, 1, 1), *son(2100, 2420), jeton(2420, 1, "Encore une phrase. "), joue_fin(2430, 1, 1), fin(2440, 1), {"type": "panne", "t": 2450, "tour": 1})
        self.assertEqual(r[-1]["ordre"], "ecouter")

    def test_memoire_bornee(self):
        e, t = [], 0
        for n in range(1, 4):
            e += son(t, t + 1000) + son(t + 1000, t + 1600, 0.1) + [texte(t + 1700, n, f"Question {n}."), jeton(t + 1800, n, f"La réponse {n}."), fin(t + 1900, n), joue(t + 2000, n, 1), joue_fin(t + 3000, n, 1)]
            t += 4000
        r = self.ordres("demander", *e, memoire=4)
        self.assertEqual([m["texte"] for m in r[-1]["messages"]], ["Question 2.", "La réponse 2.", "Question 3."])

    def test_silences_non_cumules(self):
        # Trois hésitations de 400 ms : aucune n'atteint 600.
        r = self.ordres("transcrire", *[x for d in (0, 700, 1400) for x in son(d, d + 300) + son(d + 300, d + 700, 0.1)], *son(2100, 2400), *son(2400, 3000, 0.1))
        self.assertEqual([(o["debut"], o["fin"]) for o in r], [(0, 2400)])

    def test_silence_remis_a_zero(self):
        r = self.ordres("transcrire", *son(0, 60), *son(60, 660, 0.1), *son(1000, 1060), *son(1060, 1600, 0.1), *son(1600, 1900), *son(1900, 2500, 0.1))
        self.assertEqual([(o["debut"], o["fin"]) for o in r], [(1000, 1900)])

    def test_fin_des_le_seuil(self):
        self.assertEqual(self.ordres("transcrire", *son(0, 60), *son(60, 700, 0.1), parole_min_ms=60)[0]["fin"], 60)

    def test_memoire_exacte(self):
        r = self.ordres("demander", *REPONSE, joue(2000, 1, 1), joue_fin(3000, 1, 1), *son(3020, 4000), *son(4000, 4600, 0.1), texte(4700, 2, "Et demain ?"), memoire=3)
        self.assertEqual(len(r[-1]["messages"]), 3)

    def test_vieille_transcription_vide(self):
        # Le tour 1 est coupé, le tour 2 attend. Le texte vide du tour 1 ne doit pas fermer le tour 2.
        r = self.lancer(*QUESTION, *son(1600, 2600), *son(2600, 3200, 0.1), texte(3250, 1, ""), texte(3300, 2, "deux places."))
        self.assertEqual([o["ordre"] for o in r[-2:]], ["ignorer", "demander"])
        r = self.lancer(*QUESTION, *son(1600, 2600), *son(2600, 3200, 0.1), texte(3250, 1, "Je voudrais"), texte(3300, 2, "deux places."))
        self.assertEqual([(o["ordre"], o["tour"]) for o in r[-1:]], [("demander", 2)])
        self.assertEqual(sum(o["ordre"] == "demander" for o in r), 1)

    def test_tour_ecarte_vraiment_ferme(self):
        # Après une transcription vide, plus rien à couper : la parole reprend en 60 ms, sans « taire ».
        self.assertEqual([o["ordre"] for o in self.lancer(*QUESTION, texte(1700, 1, ""), *son(2000, 2060))][-1], "ecouter")

    def test_derniere_virgule(self):
        self.assertEqual(self.phrases("un deux trois, quatre cinq; six sept huit neuf"), ["un deux trois, quatre cinq;", "six sept huit neuf"])
        self.assertEqual(self.phrases("un deux trois, quatre cinq six sept huit neuf"), ["un deux trois,", "quatre cinq six sept huit neuf"])

    def test_latence_de_la_premiere_phrase(self):
        r = self.ordres("latence", *DEMANDE, jeton(1900, 1, "Le parking du Port. "), jeton(2000, 1, "Il ferme à minuit. "), joue(2150, 1, 1))
        self.assertEqual((r[0]["modele"], r[0]["voix"]), (200, 250))
        r = self.ordres("latence", *REPONSE, {"type": "panne", "t": 2000, "tour": 1}, joue(2150, 1, 1))
        self.assertEqual((r[0]["transcription"], r[0]["modele"]), (120, 200))

    def test_phrase_jamais_donnee(self):
        r = self.lancer(*DEMANDE, joue(1800, 1, 1))
        self.assertIn("inattendue", r[-1]["erreur"])

    def test_restes_pendant_le_tour_suivant(self):
        r = self.lancer(*REPONSE, *son(2000, 3000), *son(3000, 3600, 0.1), texte(3700, 2, "Et demain ?"), jeton(3800, 1, "Vieille phrase du tour un. "))
        self.assertEqual(r[-1]["ordre"], "demander")

    # ---- Les pannes ----
    def test_panne_du_modele(self):
        r = self.lancer(*REPONSE, jeton(1950, 1, "Et si"), {"type": "panne", "t": 2000, "tour": 1})
        self.assertEqual((r[-1]["texte"], r[-1]["phrase"]), ("Pouvez-vous répéter ?", 3))

    def test_panne_de_la_transcription(self):
        r = self.lancer(*QUESTION, {"type": "panne", "t": 2000, "tour": 1}, texte(2010, 1, "Trop tard"), joue(2100, 1, 1), joue_fin(3000, 1, 1))
        self.assertEqual([o["ordre"] for o in r[2:]], ["dire", "latence", "fini"])
        self.assertEqual((r[3]["transcription"], r[3]["modele"], r[3]["voix"]), (420, 0, 100))

    def test_ordre_impossible(self):
        self.assertIn("réponse avant la question", self.lancer(*QUESTION, jeton(1700, 1, "Oui"))[-1]["erreur"])
        self.assertIn("réponse déjà complète", self.lancer(*REPONSE, fin(2000, 1), jeton(2001, 1, "Oui"))[-1]["erreur"])

    def test_lignes_invalides(self):
        cas = {"{": "illisible", "[]": "type inconnu", '{"type": "chant", "t": 1}': "type inconnu", '{"type": "son", "voix": 1}': "champ invalide : t",
               '{"type": "son", "t": -1, "voix": 1}': "champ invalide : t", '{"type": "son", "t": true, "voix": 1}': "champ invalide : t", '{"type": "son", "t": 1, "voix": 1.1}': "champ invalide : voix",
               '{"type": "son", "t": 1, "voix": "1"}': "champ invalide : voix", '{"type": "son", "t": 1, "voix": true}': "champ invalide : voix", '{"type": "texte", "t": 1, "tour": 1, "texte": null, "silence": 0}': "champ invalide : texte",
               '{"type": "texte", "t": 1, "tour": 1, "texte": "a"}': "champ invalide : silence", '{"type": "fin", "t": 1, "tour": 0}': "champ invalide : tour",
               '{"type": "lecture", "t": 1, "tour": 1, "phrase": 1, "etat": "pause"}': "champ invalide : etat", '{"type": "lecture", "t": 1, "tour": 1, "phrase": 1, "etat": "debut", "duree": 0}': "champ invalide : duree"}
        self.assertEqual(self.lancer(*cas), [{"erreur": f"ligne {n} : {m}"} for n, m in enumerate(cas.values(), 1)])

    def test_temps_en_arriere(self):
        self.assertEqual(self.lancer(son(100, 120)[0], "", son(80, 100)[0], son(100, 120)[0]), [{"erreur": "ligne 3 : temps en arrière"}])

    def test_octets_etranges(self):
        r = self.brut(b'{"type": "son", "t": 0, "voix": 0.1, "note": "caf\xe9"}\n{"type": "son", "t": 1, "voix": 0.1}')
        self.assertEqual(r[-1]["ordre"], "bilan")

    def test_bilan(self):
        r = self.brut("\n".join(json.dumps(e) for e in REPONSE + son(2000, 3000) + son(3000, 3600, 0.1) + [texte(3700, 2, "")]).encode())
        self.assertEqual(r[-1], {"ordre": "bilan", "tours": 2, "interrompus": 1, "ignores": 1})

    def test_reglage_dangereux(self):
        self.brut(b"", code=2, coupure_ms=199)
        self.brut(b"", coupure_ms=200)


if __name__ == "__main__":
    unittest.main()
