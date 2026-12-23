Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Que partage un conteneur avec son hôte ? *(objectif : expliquer)*

- A. Rien, c'est une machine virtuelle
- B. Le noyau Linux
- C. La liste de tous les processus
- D. Le système de fichiers complet

**2.** Quel composant du poste exécute le modèle ? *(objectif : connaître)*

- A. Git
- B. L'éditeur
- C. Le serveur de modèle
- D. Le fichier `.env`

**3.** Un conteneur écrit dans `/tmp`, hors volume. On le recrée. Le fichier : *(objectif : expliquer)*

- A. est conservé dans l'image
- B. est déplacé dans un volume
- C. est perdu
- D. est copié sur l'hôte

**4.** Depuis un conteneur Compose, comment joindre le service `modele` sur son port interne 8099 ? *(objectif : connaître)*

- A. `localhost:8099`
- B. `modele:8099`
- C. `127.0.0.1:8099`
- D. `0.0.0.0:8099`

**5.** Un conteneur se termine avec le code 137 et `OOMKilled` vaut `true`. La cause est : *(objectif : diagnostiquer)*

- A. une commande introuvable
- B. un arrêt normal
- C. une limite de mémoire dépassée
- D. un port occupé

**6.** Quelle forme garantit le contenu exact d'une image ? *(objectif : concevoir)*

- A. `python:latest`
- B. `python:3.14`
- C. `python:3.14.11-slim-trixie`
- D. `python@sha256:…`

**7.** Dans le conteneur, `sleep 300` est le PID 1 et `docker stop` dure dix secondes. Pourquoi ? *(objectif : diagnostiquer)*

- A. l'image est trop lourde
- B. le signal 15 est ignoré, Docker finit par tuer
- C. le réseau se ferme lentement
- D. le volume se vide

**8.** Un conteneur se termine avec le code 127. Vous cherchez d'abord : *(objectif : diagnostiquer)*

- A. une commande mal orthographiée ou absente de l'image
- B. un manque de mémoire
- C. une option Docker inexistante
- D. un arrêt demandé

**9.** Un service démarre avant que le modèle soit chargé. La bonne réponse est : *(objectif : développer)*

- A. `sleep 60`
- B. retirer le contrôle de santé
- C. un contrôle de santé, et `depends_on` avec `service_healthy`
- D. relancer à la main

**10.** Quel fichier de configuration doit être versionné ? *(objectif : concevoir)*

- A. `.env`, avec les vraies valeurs
- B. `.env.example`, sans aucun secret
- C. les deux
- D. aucun

# Questions ouvertes

**11.** Expliquez pourquoi l'ordre des instructions `COPY` influence la durée de construction. *(2 points, objectif : expliquer)*

**12.** Un collègue a envoyé une clé d'API dans Git, puis a supprimé le fichier dans le commit suivant. Est-ce suffisant ? Que faut-il faire ? *(2 points, objectif : concevoir)*

**13.** Une question simple reçoit une réponse vide, avec `finish_reason` égal à `length`. Que s'est-il passé, et que changez-vous ? *(1 point, objectif : diagnostiquer)*

**14.** Citez deux différences entre un conteneur et une machine virtuelle, et une conséquence pratique de l'une d'elles. *(1 point, objectif : expliquer)*

# Exercice de code

**15.** Écrivez, dans le langage de votre choix, une fonction qui reçoit un numéro de port et indique s'il est libre sur `127.0.0.1`. Elle ne doit jamais interrompre le programme. *(4 points, objectif : développer)*

# Diagnostic

**16.** Voici ce que vous observez : *(3 points, objectif : diagnostiquer)*

```text
SERVICE   STATE        STATUS
service   restarting   Restarting (78) Less than a second ago
FATAL configuration : JETON_SERVICE est vide
```

Donnez la cause, la correction et une mesure de prévention.

# Conception

**17.** Une équipe de six personnes utilise Python, Rust et un modèle local. Décrivez l'environnement que vous proposez : fichiers versionnés, gestion des secrets, dépendances, contrôle du poste. Justifiez deux de vos choix et citez un inconvénient. *(3 points, objectif : concevoir)*
