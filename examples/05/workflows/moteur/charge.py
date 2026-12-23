"""Courbe de charge : on double les clients jusqu'à ce que le service se dégrade."""
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[2] / "solution/python3"))
import banc  # noqa: E402

PROMPT = "Explique en cinq phrases le rôle d'un serveur web."

if __name__ == "__main__":
    modele, paliers = sys.argv[1], [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [1, 2, 4, 8, 16]
    limite = float(os.environ.get("TTFT_MAX_MS", "1000"))
    print("clients   TTFT médian   TTFT max   débit par client   débit total   échecs")
    for clients in paliers:
        demande = {"modele": modele, "prompt": PROMPT, "max_jetons": 64, "passages": max(4, 2 * clients), "chauffe": 1, "simultanees": clients}
        r = banc.banc(os.environ["LLM_BASE_URL"], demande)
        if not r["reussies"]:
            print(f"{clients:>7}   aucune réponse {json.dumps(r['echecs'])}")
            break
        alerte = "  ← trop" if r["ttft_ms"]["max"] > limite else ""
        print(f"{clients:>7}{r['ttft_ms']['mediane']:>11.0f} ms{r['ttft_ms']['max']:>8.0f} ms{r['debit']['mediane']:>14.1f} j/s"
              f"{r['debit_total']:>12.1f} j/s{sum(r['echecs'].values()):>8}{alerte}", flush=True)
