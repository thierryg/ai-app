"""Service de l'incident : il exige un secret au démarrage."""
import os
import sys
import http.server

if not os.environ.get("JETON_SERVICE"):
    print("FATAL configuration : JETON_SERVICE est vide", file=sys.stderr)
    sys.exit(78)  # EX_CONFIG, voir sysexits.h.
print("service prêt sur le port 8000", flush=True)
http.server.ThreadingHTTPServer(("0.0.0.0", 8000), http.server.SimpleHTTPRequestHandler).serve_forever()
