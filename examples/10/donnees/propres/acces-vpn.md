---
date: 2026-06-20
equipe: réseau
---
# Accès distant par VPN

Le VPN donne accès aux applications internes depuis l'extérieur. Il utilise WireGuard.

## Installer le client

1. Demandez un profil sur le portail `acces.atelier.example`.
2. Installez WireGuard depuis le catalogue logiciel.
3. Importez le profil. Il est personnel et valable pour un seul appareil.

Chaque personne peut enregistrer trois appareils. Un profil inutilisé pendant 60 jours est supprimé.

## Problèmes fréquents

**La connexion s'établit, mais aucune page ne s'ouvre.** Le DNS interne n'est pas utilisé. Vérifiez que le profil contient `DNS = 10.20.0.53`.

**La connexion échoue depuis un hôtel.** Le port UDP 51820 est souvent bloqué. Utilisez le profil de secours, qui passe par le port 443.

**La connexion coupe toutes les deux minutes.** Ajoutez `PersistentKeepalive = 25` dans le profil.

## Prestataires

Un prestataire reçoit un profil limité à 30 jours. La demande vient de son responsable dans l'entreprise. L'accès se limite aux serveurs nommés dans la demande.
