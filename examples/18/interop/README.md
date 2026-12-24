# Le client officiel devant notre console

`client_officiel.mjs` utilise `@ag-ui/client` 1.0.7. Il pose une question, accepte la première demande, et affiche la suite. La bibliothèque vérifie elle-même l'ordre et la forme des événements.

```bash
mkdir /tmp/essai && cp examples/18/interop/client_officiel.mjs /tmp/essai && cd /tmp/essai
npm install --ignore-scripts @ag-ui/client@1.0.7 zod@4
CONSOLE_URL=http://127.0.0.1:8120 JETON=ana node client_officiel.mjs
```

Essayé le 24 décembre 2026 avec les versions Python, Node.js et Java. L'installation demande le réseau : cet essai ne fait pas partie des tests automatiques.
