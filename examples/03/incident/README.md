# Incident : le pipeline passe sur un poste et échoue sur le serveur

**Durée : 30 minutes.** Une collègue publie son travail. « Tous les tests passent chez moi. » Le pipeline affiche trois échecs.

```bash
python3 examples/03/incident/reproduire.py
```

Le programme joue les mêmes tests deux fois : dans l'environnement du poste, puis dans celui du serveur.

## Votre mission

1. Lire les trois messages d'échec. Lequel cite la vraie cause ? Lequel égare ?
2. Pour chaque échec, dire si le défaut est dans le **code**, dans le **test** ou dans l'**environnement**.
3. Trouver la différence responsable, une seule à la fois :

   ```bash
   python3 examples/03/incident/reproduire.py --ajouter TZ
   python3 examples/03/incident/reproduire.py --ajouter cas-local.json
   ```

4. Corriger les fichiers de `projet`. Les trois tests doivent passer **dans les deux environnements**.
5. Rédiger cinq lignes : symptôme, cause, correction, preuve, prévention.

Question finale : ajouter `TZ=Europe/Paris` au pipeline rend le test vert. Pourquoi est-ce une mauvaise correction ?

Le corrigé se trouve dans `corrige/`, avec son explication.
