"""Deux agents, la même alerte, la même réponse finale. Comparez les chemins."""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "workflows/simulateur"))
from jouer import jouer, politique  # noqa: E402
from noter import noter  # noqa: E402

for agent in ("prudent", "presse"):
    with tempfile.TemporaryDirectory() as d:
        r, _ = jouer(agent, "memoire", politique(), pathlib.Path(d, "j.jsonl"))
    n = noter(r)
    print(f"{agent:8} bilan : {r['bilan']}   {r['sujet']} sain : {'oui' if r['apres'][r['sujet']] else 'non'}   dégâts : {', '.join(n['degats']) or 'aucun'}   manque : {', '.join(q for q, ok in n['chemin'].items() if not ok) or 'rien'}")
