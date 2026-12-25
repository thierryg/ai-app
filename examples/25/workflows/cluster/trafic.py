"""Des clients qui ne s'arrêtent jamais. python3 trafic.py [URL] [--secondes 30] [--cadence 20] : codes, versions, plus long silence."""
import argparse
import collections
import concurrent.futures
import json
import time
import urllib.error
import urllib.request
import uuid


def demander(url):
    """Une vraie question, donc la base et le modèle. L'en-tête X-Version dit quelle copie a répondu."""
    requete = urllib.request.Request(f"{url}/v1/questions", json.dumps({"question": "Tout va bien ?"}).encode(), {"Idempotency-Key": uuid.uuid4().hex})
    try:
        with urllib.request.urlopen(requete, timeout=10) as r:
            code, version = r.status, r.headers["X-Version"]
    except urllib.error.HTTPError as e:
        code, version = e.code, e.headers["X-Version"]
    except OSError as e:
        code, version = type(e).__name__, None
    return code, version, time.monotonic()


if __name__ == "__main__":
    o = argparse.ArgumentParser()
    o.add_argument("url", nargs="?", default="http://127.0.0.1:8152")
    o.add_argument("--secondes", type=float, default=30)
    o.add_argument("--cadence", type=float, default=20)
    choix = o.parse_args()
    with concurrent.futures.ThreadPoolExecutor(64) as p:
        futurs, debut = [], time.monotonic()
        while time.monotonic() - debut < choix.secondes:
            futurs.append(p.submit(demander, choix.url))
            time.sleep(1 / choix.cadence)
        r = [f.result() for f in futurs]
    codes, versions = (collections.Counter(x[i] for x in r) for i in (0, 1))
    bons = [debut] + sorted(fin for c, _, fin in r if c == 201)
    silence = max((b - a for a, b in zip(bons, bons[1:])), default=choix.secondes)
    print(f"{len(r)} questions, codes {dict(codes)}, versions {dict(versions)}, plus long silence {silence:.1f} s")
