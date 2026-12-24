Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Trois traitements de données chaque nuit, dont deux en parallèle, jamais de retour en arrière. Le modèle naturel est : *(objectif : connaître)*

- A. un DAG
- B. BPMN
- C. une saga
- D. une file d'attente

**2.** Un juriste doit relire et valider le processus lui-même. On pense d'abord à : *(objectif : connaître)*

- A. un fichier Python
- B. un journal d'événements
- C. BPMN
- D. une machine à états en SQL

**3.** Un agent décide lui-même du nombre de ses tours. Le modèle le moins adapté est : *(objectif : connaître)*

- A. le code durable
- B. le DAG
- C. la machine à états
- D. une boucle avec journal

**4.** Au rejeu, une étape déjà notée : *(objectif : expliquer)*

- A. est refaite par prudence
- B. est annulée
- C. est refaite si elle est ancienne
- D. rend son résultat enregistré, sans agir

**5.** Le programme meurt après avoir agi, avant d'avoir noté. À la reprise, l'action : *(objectif : expliquer)*

- A. est refaite
- B. est sautée
- C. est annulée
- D. bloque le workflow

**6.** Dans un workflow Temporal, quelle instruction est permise ? *(objectif : diagnostiquer)*

- A. `datetime.now()`
- B. `requests.get(…)`
- C. `workflow.now()`
- D. `random.random()`

**7.** Une erreur de non-déterminisme apparaît juste après une livraison. On cherche d'abord : *(objectif : diagnostiquer)*

- A. un disque plein
- B. une étape ajoutée, retirée ou déplacée
- C. un modèle trop lent
- D. une clé expirée

**8.** Dans une saga, la compensation se note : *(objectif : développer)*

- A. après l'action, si elle a réussi
- B. à la fin du workflow
- C. seulement en cas d'erreur
- D. avant l'action

**9.** La bonne clé d'idempotence d'un paiement est : *(objectif : développer)*

- A. un UUID tiré dans l'activité
- B. l'heure de l'essai
- C. l'identifiant du workflow, suivi du nom de l'action
- D. le numéro de l'essai

**10.** Une tâche de nuit peut être relancée depuis le début sans aucun dommage, et dure dix minutes. On choisit : *(objectif : concevoir)*

- A. une tâche ordinaire, relancée en cas d'échec
- B. un serveur Temporal
- C. une saga
- D. un moteur BPMN

# Questions ouvertes

**11.** (1,5 point) Pour chaque besoin, donnez un modèle d'orchestration et une raison courte : le suivi d'un colis ; un pipeline de nuit ; un agent qui réserve un voyage et attend un accord. *(objectif : connaître)*

**12.** (1,5 point) Un workflow fait A, B, C. L'ouvrier meurt pendant B : l'action B a eu lieu, sa réponse n'a pas été notée. Dites ce que fait le nouvel ouvrier pour A, B et C, et combien de fois chaque action a lieu dans le monde, avec puis sans clé. *(objectif : expliquer)*

**13.** (1,5 point) « Réponse perdue » : la banque a débité, vous recevez une erreur. Pourquoi faut-il pouvoir annuler par la clé, et pourquoi annuler ce qui n'existe pas doit-il être permis ? *(objectif : développer)*

**14.** (1,5 point) Une politique par défaut, sans limite d'essais, protège une réservation d'hôtel et un appel à un modèle payant. Est-ce un bon choix pour chacun ? Donnez vos réglages. *(objectif : concevoir)*

# Exercice de code

**15.** (4 points) Écrivez `saga(ident, etapes, faire, annuler)`. *(objectif : développer)*

- `etapes` est une liste de noms, par exemple `["trains", "hotels", "paiements"]`.
- `faire(etape, cle)` et `annuler(etape, cle)` peuvent lever `Passagere` ou `Definitive`.
- La clé d'une étape est `f"{ident}-{etape}"`, la même pour agir et pour annuler.
- `faire` : trois essais au plus sur `Passagere`. Aucun nouvel essai sur `Definitive`.
- En cas d'échec : annuler dans l'ordre inverse, **y compris l'étape qui a échoué**. Une annulation est réessayée tant qu'elle lève `Passagere`.
- Rendez `"réservé"` ou `"annulé"`.

Les attentes entre deux essais ne sont pas demandées.

# Diagnostic

**16.** (3 points) Vendredi, une nouvelle version est livrée. Lundi, 14 voyages sont bloqués, toujours « en cours ». Les voyages créés depuis vendredi vont bien. *(objectif : diagnostiquer)*

```text
histoire de v-812, commencé jeudi
  1 commencé      2 modèle : fait     3 catalogue : fait
  4 modèle : fait 5 minuterie de trois jours : démarrée
  6 message « decider » reçu samedi
erreur, répétée depuis samedi
  l'histoire dit « minuterie démarrée », le code demande l'activité « verifier_budget »
```

```python
total = choix["total"]
await workflow.execute_activity(verifier_budget, total, **COURT)     # ajouté vendredi
if total >= SEUIL:
    decision = await attendre_accord()
```

1. Pourquoi les nouveaux voyages vont-ils bien, et pas les anciens ? Pourquoi l'erreur n'est-elle apparue que samedi pour `v-812` ?
2. Les 14 voyages sont-ils perdus ? Que faites-vous ce matin ?
3. Écrivez la correction, et dites comment l'équipe aurait vu l'erreur avant de livrer.

# Conception

**17.** (3 points) Un assureur traite 400 résiliations par jour. Un modèle lit la lettre. Il faut attendre quatorze jours, rembourser le trop-perçu, clore le contrat, puis écrire au client. L'équipe a PostgreSQL, une seule application, et personne pour exploiter un serveur de plus. *(objectif : concevoir)*

1. Quel type de moteur choisissez-vous ? Écartez deux autres solutions, avec une raison chacune.
2. Placez les étapes dans l'ordre, et donnez la compensation de chacune quand elle existe.
3. Le client change d'avis le dixième jour. Que se passe-t-il ?
