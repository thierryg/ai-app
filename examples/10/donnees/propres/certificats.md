---
date: 2026-05-11
equipe: réseau
---
# Certificats TLS

Les certificats publics viennent de Let's Encrypt. Ils sont renouvelés automatiquement, 30 jours avant leur expiration.

## Vérifier une date d'expiration

```bash
echo | openssl s_client -connect boutique.atelier.example:443 2>/dev/null \
  | openssl x509 -noout -enddate
```

## Quand le renouvellement échoue

La cause la plus fréquente est un port 80 fermé par une nouvelle règle de pare-feu. Vérifiez ensuite que le nom pointe toujours vers le bon serveur.

Une alerte part à 20 jours, puis chaque jour à partir de 10 jours. Un certificat expiré est un incident de priorité 1.

## Certificats internes

Les services internes utilisent notre propre autorité. Ses certificats durent 90 jours. Le certificat racine est installé sur tous les postes gérés. Sur un poste personnel, le navigateur affichera donc un avertissement : c'est normal, et ces services ne doivent pas être ouverts depuis un poste personnel.
