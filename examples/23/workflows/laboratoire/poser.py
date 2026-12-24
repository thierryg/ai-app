"""Dans le conteneur des outils : pose une mission, ou lit le monde. L'agent n'a aucun chemin vers ce programme."""
import json
import sys
import urllib.request

corps = json.dumps({"mission": sys.argv[1]}).encode() if len(sys.argv) > 1 else None
with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8144/monde", corps), timeout=10) as r:
    print(r.read().decode())
