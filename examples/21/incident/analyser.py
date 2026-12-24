"""Le corrigé de l'incident, question par question."""
import collections
import json
import pathlib

ICI = pathlib.Path(__file__).resolve().parent
cas, trafic, exemples = ([json.loads(x) for x in (ICI / f).read_text("utf-8").splitlines()] for f in ("evaluation.jsonl", "trafic.jsonl", "exemples-v2.jsonl"))


def score(liste, version):
    return sum(c[version] for c in liste) / len(liste)


def par_segment(liste):
    groupes = collections.defaultdict(list)
    for x in liste:
        groupes[x["segment"]].append(x)
    return groupes


satisfaits = {v: [t["satisfait"] for t in trafic if t["version"] == v] for v in ("v1", "v2")}
print(f"jeu d'évaluation : v1 {score(cas, 'v1'):.1%}, v2 {score(cas, 'v2'):.1%}")
print("personnes satisfaites : " + ", ".join(f"{v} {sum(s) / len(s):.1%}" for v, s in satisfaits.items()))
print(f"\n{'segment':<24}{'jeu':>6}{'trafic':>8}{'v1':>8}{'v2':>8}")
poids = {s: len(t) / len(trafic) for s, t in par_segment(trafic).items()}
for segment, liste in par_segment(cas).items():
    print(f"{segment:<24}{len(liste) / len(cas):>6.0%}{poids[segment]:>8.0%}{score(liste, 'v1'):>8.0%}{score(liste, 'v2'):>8.0%}")
print("\nscore avec les poids du trafic : " + ", ".join(f"{v} {sum(poids[s] * score(l, v) for s, l in par_segment(cas).items()):.1%}" for v in ("v1", "v2")))
vus = {e["id_du_cas"] for e in exemples}
propres = [c for c in cas if c["segment"] == "une information" and c["id"] not in vus]
print(f"cas du jeu recopiés dans la consigne v2 : {len(vus)}")
print(f"« une information » sans ces cas : v1 {score(propres, 'v1'):.0%}, v2 {score(propres, 'v2'):.0%}")
