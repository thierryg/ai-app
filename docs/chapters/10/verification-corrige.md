# Barème

| Partie | Points |
|------------|------|
| QCM, 10 × 0,4 | 4 |
| Questions ouvertes | 6 |
| Exercice de code | 4 |
| Diagnostic | 3 |
| Conception | 3 |
| **Total** | **20** |

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|----|----|------------------|
| 1 | B | On ne peut ni nettoyer ni découper un texte qu'on n'a pas encore extrait. |
| 2 | C | A, B et D n'ont pas de rapport avec un refus. |
| 3 | B | A et C supposent un texte que le modèle ne reçoit pas. D ne crée pas l'information. |
| 4 | A | B : la base grossit. C : il en crée. D : aucun rapport. |
| 5 | B | A perd un document en cas d'arrêt. C le fait revenir sans fin. D crée un double. |
| 6 | D | A et B sont faux. C : la trace ne contient plus le texte. |
| 7 | C | A et B glissent. D change à chaque exécution. |
| 8 | A | B confond des formes proches, comme l et 1. C mélange des phrases. D coupe la fin. |
| 9 | B | A provoque une erreur. C n'empêche pas d'extraire. D empêcherait d'écrire, avec un message. |
| 10 | D | A n'aide pas l'utilisateur. B et C n'ont aucun rapport. |

# Questions ouvertes

**11.** Collecter, extraire, nettoyer, contrôler, dédoublonner, découper, écrire (0,75 point, 0,25 en moins par oubli ou inversion). Trois défauts bien placés, 0,25 point chacun : fichier vide au contrôle, « Ã© » au nettoyage, ancienne version au dédoublonnage.

**12.** La ligne « P1 | boutique inaccessible » finit un fragment, « 15 minutes » commence le suivant : aucun ne contient la question *et* la réponse (0,75 point). Remèdes : ne jamais couper un tableau, couper aux titres, faire se recouvrir les fragments, répéter l'en-tête (0,75 point pour deux).

**13.** En commun : 4. Au total : 6. $J = 4/6 \approx 0{,}67$ (1 point). En dessous de 0,8 : non (0,5 point).

**14.** Deux raisons, 0,75 point chacune : l'erreur peut tomber sur un chiffre décisif ; la moyenne cache quelques pages très mauvaises ; l'ordre de lecture et les tableaux ne sont pas mesurés ; le jeu de test ne ressemble peut-être pas à nos pages.

# Exercice de code

**15.** Une solution :

```python
def appliquer(base, message):
    source, version = message["source"], message["version"]
    connue = base.get(source, (-1, None))[0]
    if version <= connue:
        return False
    base[source] = (version, message["texte"])
    return True
```

| Critère | Points |
|--------------|---|
| Nouveau document et mise à jour | 1 |
| Rejeu sans effet | 1 |
| Message ancien sans effet | 1 |
| Suppression gardée avec sa version | 1 |

# Diagnostic

**16.** Un point par fragment : 0,5 pour l'étape et l'indice, 0,5 pour la réparation.

a) OCR : « 1 » et « l » échangés. Relire l'image avec une meilleure résolution, contrôler la forme des durées, relire à la main les délais.

b) Parsing : deux colonnes lues ligne par ligne. Refaire l'extraction avec détection des colonnes. Nettoyer le texte ne servirait à rien.

c) Nettoyage ou décodage : UTF-8 lu en Windows-1252. Réparable par le chemin inverse, mais il vaut mieux corriger la chaîne et réingérer.

# Conception

**17.** Éléments attendus, 0,5 point chacun :

- tri par nombre de mots par page, OCR pour le quart numérisé ;
- lot initial, puis lot de nuit ou flux ; les deux sont acceptés s'ils sont justifiés par 50 ajouts par semaine ;
- contrôles : mots par page, dates et montants bien formés, quarantaine avec motif ;
- fragments aux articles, avec numéro et date de la délibération ;
- lignage : lien vers la page du PDF d'origine, que le citoyen peut ouvrir ;
- annulation : message avec version, état « annulé » dans la base et dans l'index, délai annoncé.

À deux secondes par page, un ordre de grandeur du lot initial est un bonus : 40 000 documents de cinq pages occupent un poste comme le nôtre un peu moins de cinq jours.
