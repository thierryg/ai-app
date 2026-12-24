# La plateforme d'observabilité

Un collecteur, trois magasins, un écran. Tout tourne sur votre poste ; environ 600 Mo de mémoire au repos, et 3 Go d'images.

```bash
docker network create cursus-inference 2>/dev/null; cd examples/22/workflows/plateforme
docker compose up -d --build
python3 trafic.py --missions 60 --changement 30          # modèle simulé : deux à trois minutes
```

| Adresse | Vous y trouvez |
|---|---|
| http://127.0.0.1:8137/d/agent | le tableau de bord, sans mot de passe |
| http://127.0.0.1:8138/alerts | les trois alertes de Prometheus |
| http://127.0.0.1:8139 | l'entrée du collecteur, en OTLP sur HTTP |
| http://127.0.0.1:8140 | l'API de Tempo |

Le modèle simulé calcule son temps d'attente d'après les jetons absents du cache. Avec le vrai moteur du chapitre 05 : `LLM_BASE_URL=http://127.0.0.1:11700/v1 python3 trafic.py --missions 6 --reel`.

Le tableau de bord est écrit par `tableau.py` : modifiez-le, relancez-le, puis `docker compose up -d --build grafana`.

Tester les alertes sans panne :

```bash
docker compose exec prometheus promtool test rules /etc/prometheus/regles_test.yaml
```

**Pour la production, il manque** : une connexion devant Grafana, du chiffrement entre les pièces, un vrai stockage, et un destinataire pour les alertes. Ici, elles s'affichent seulement dans Prometheus.

Arrêter : `docker compose down`. Tout effacer, mesures comprises : `docker compose down -v`.
