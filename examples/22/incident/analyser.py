"""L'enquête, question par question, à partir des seuls signaux : ni le code de l'agent, ni celui de la gateway.

    python3 examples/22/incident/analyser.py [signaux.jsonl]
"""
import json
import pathlib
import statistics
import sys

ICI = pathlib.Path(__file__).resolve().parent


def simple(attributs):
    return {a["key"]: float(v) if k in ("intValue", "doubleValue") else v for a in attributs for k, v in a["value"].items()}


def missions(fichier):
    """Une ligne par mission : sa durée, et où elle passe."""
    traces = {}
    for ligne in fichier.read_text("utf-8").splitlines():
        envoi = json.loads(ligne)
        for ressource in envoi["corps"].get("resourceSpans", []):
            for bloc in ressource["scopeSpans"]:
                for s in bloc["spans"]:
                    traces.setdefault(s["traceId"], []).append(s | {"a": simple(s["attributes"]), "debut": int(s["startTimeUnixNano"]) / 1e9, "fin": int(s["endTimeUnixNano"]) / 1e9})
    lignes = []
    for spans in traces.values():
        racine = next(s for s in spans if s["name"].startswith("invoke_agent"))
        appels = [s for s in spans if s["name"].startswith("chat")]
        outils = [s for s in spans if s["name"].startswith("execute_tool")]
        total = lambda cle: sum(s["a"].get(cle, 0) for s in appels)  # noqa: E731
        premier = [s["a"]["gen_ai.response.time_to_first_chunk"] for s in appels if "gen_ai.response.time_to_first_chunk" in s["a"]]
        lignes.append({"debut": racine["debut"], "duree": racine["fin"] - racine["debut"], "erreurs": sum(s.get("status", {}).get("code") == 2 for s in spans),
                       "appels": len(appels), "outils": sum(s["fin"] - s["debut"] for s in outils), "modele": sum(s["fin"] - s["debut"] for s in appels),
                       "premier": statistics.median(premier), "attente": sum(premier), "entree": total("gen_ai.usage.input_tokens"),
                       "sortie": total("gen_ai.usage.output_tokens"), "cache": total("gen_ai.usage.cache_read.input_tokens")})
    return sorted(lignes, key=lambda m: m["debut"])


def bascule(lignes):
    """Le moment où l'attente du premier mot change : la coupure qui sépare le mieux les deux médianes."""
    def ecart(i):
        return statistics.median(m["premier"] for m in lignes[i:]) / statistics.median(m["premier"] for m in lignes[:i])
    return max(range(3, len(lignes) - 2), key=ecart)


def comparer(lignes, i):
    avant, apres = lignes[:i], lignes[i:]
    mesures = {"durée d'une mission (s)": lambda m: m["duree"], "temps dans les outils (s)": lambda m: m["outils"], "appels au modèle": lambda m: m["appels"],
               "attente du premier mot (s)": lambda m: m["premier"], "écriture, par jeton (ms)": lambda m: 1000 * (m["modele"] - m["attente"]) / m["sortie"],
               "jetons d'entrée, par appel": lambda m: m["entree"] / m["appels"], "part servie par le cache (%)": lambda m: 100 * m["cache"] / m["entree"],
               "spans en erreur": lambda m: m["erreurs"]}
    return {nom: (statistics.median(map(f, avant)), statistics.median(map(f, apres))) for nom, f in mesures.items()}


if __name__ == "__main__":
    lignes = missions(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ICI / "signaux.jsonl")
    print("mission  durée   premier mot   cache")
    for n, m in enumerate(lignes, 1):
        print(f"{n:>4}   {m['duree']:6.1f} s   {m['premier']:6.2f} s   {m['cache'] / m['entree']:6.0%}  {'█' * round(m['premier'] * 10)}")
    i = bascule(lignes)
    print(f"\nLe changement a lieu après la mission {i}. Médianes, avant et après :")
    for nom, (a, b) in comparer(lignes, i).items():
        print(f"{nom:<30}{a:>9.2f}{b:>9.2f}   {f'× {b / a:.1f}' if a else ''}")
