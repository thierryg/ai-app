# Incident : le service qui redémarre en boucle

**Durée : 30 minutes.** Vous êtes d'astreinte. Un collègue écrit : « J'ai déployé, le service ne répond pas. »

```bash
docker compose up -d --build
curl http://127.0.0.1:18081/
```

## Votre mission

1. Décrire l'état du service sans le modifier.
2. Trouver la cause dans les journaux et le code de sortie.
3. Corriger, puis prouver que le service répond.
4. Votre collègue insiste pour publier le service sur le port 18080. Que se passe-t-il ? Pourquoi ?
5. Rédiger cinq lignes : symptôme, cause, correction, preuve, prévention.

Règle : ne lisez pas `service.py` avant d'avoir formulé une hypothèse à partir des journaux.

Pour terminer : `docker compose down`.
