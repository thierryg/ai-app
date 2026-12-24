"""Déroule le scénario du cours sur la vraie pile. Usage : python3 essai.py (après « docker compose up -d --build --wait »)."""
import json
import pathlib
import subprocess
import urllib.error
import urllib.parse
import urllib.request

ICI = pathlib.Path(__file__).parent
SECRETS = dict(l.split("=", 1) for l in (ICI / ".env").read_text().split())


def compose(*arguments):
    return subprocess.run(["docker", "compose", *arguments], cwd=ICI, check=True, capture_output=True, text=True).stdout


def indexer(*options):
    bilan = json.loads(compose("--profile", "taches", "run", "--rm", "indexeur", "python3", "indexeur.py", *options).splitlines()[-1])
    print("  indexeur :", bilan)
    return bilan["encodes"], bilan["retires"], bilan["total"]


def demander(question, jeton="JETON_SUPPORT", **options):
    adresse = "http://127.0.0.1:8111/recherche?" + urllib.parse.urlencode({"q": question} | options)
    requete = urllib.request.Request(adresse, headers={"Authorization": "Bearer " + SECRETS.get(jeton, "faux")})
    try:
        with urllib.request.urlopen(requete, timeout=60) as reponse:
            corps = json.load(reponse)
    except urllib.error.HTTPError as erreur:
        return erreur.code
    premiers = [r["titre"].split(" > ")[-1] + (" : " + r["texte"][:45] if r["source"] == "catalogue.csv" else "") for r in corps["resultats"][:2]]
    print(f"  « {question} »\n     {premiers}  {corps['etapes_ms']} {corps['degrade'] or ''}")
    return corps


def titre(texte):
    print("\n" + texte)


if __name__ == "__main__":
    titre("1. Premier passage, puis second : rien à refaire")
    assert indexer()[2] == 108
    assert indexer() == (0, 0, 108)
    titre("2. Une référence exacte, puis une question sans aucun mot commun")
    assert "AX-4411-A" in demander("AX-4411-A", "JETON_ACHATS")["resultats"][0]["texte"]
    demander("Je me suis trompé plusieurs fois de code et je ne peux plus entrer")
    bon = demander("Je me suis trompé plusieurs fois de code et je ne peux plus entrer", reclasser=1)["resultats"][0]
    assert "verrouillé" in bon["texte"]
    titre("3. Les droits : le support ne voit pas le catalogue, un jeton inconnu ne voit rien")
    assert all(r["source"] != "catalogue.csv" for r in demander("AX-4411-A")["resultats"])
    assert demander("AX-4411-A", "INCONNU") == 401
    titre("4. Une source disparaît, puis revient")
    assert indexer("--sans", "catalogue.csv") == (0, 60, 48)
    assert not demander("AX-4411-A", "JETON_ACHATS")["resultats"]
    assert indexer() == (60, 0, 108)
    titre("5. L'encodeur tombe : la recherche par mots continue")
    compose("stop", "encodeur")
    reponse = demander("AX-4411-A", "JETON_ACHATS")
    assert reponse["degrade"] == ["sens"] and "AX-4411-A" in reponse["resultats"][0]["texte"]
    compose("start", "encodeur")
    print("\nScénario réussi.")
