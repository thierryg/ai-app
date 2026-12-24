# Langfuse, derrière le même collecteur

Six conteneurs, environ 1,3 Go de mémoire au repos et 3 Go d'images. L'éditeur conseille quatre cœurs et 16 Go.

```bash
cd examples/22/workflows/langfuse
sh preparer.sh                       # tire les secrets au hasard, dans .env
docker compose up -d
cd ../plateforme                     # le collecteur envoie désormais les traces aux deux endroits
docker compose -f compose.yaml -f compose.langfuse.yaml --env-file ../langfuse/.env up -d --build
OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT=SPAN_ONLY python3 trafic.py --missions 3
```

Ouvrez http://127.0.0.1:8142. Adresse : `formation@example.org`. Mot de passe : `LANGFUSE_MOT_DE_PASSE`, dans `.env`.

L'agent n'a pas changé d'une ligne. Langfuse reconnaît les noms d'OpenTelemetry : `chat` devient une « génération », `execute_tool` un outil, `gen_ai.conversation.id` une session.

**Deux manques constatés, version 4.105.0.** Le coût est vide : il ne connaît pas le prix de notre modèle, à déclarer dans ses réglages. Les messages, envoyés sous leur forme structurée, s'affichent en `kvlistValue` au lieu d'un dialogue.

Arrêter : `docker compose down` ici, puis `docker compose up -d --build` dans `../plateforme`.
