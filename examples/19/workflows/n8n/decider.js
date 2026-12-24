// La demande d'accord est-elle connue ? La personne a-t-elle dit oui ?
const { id, decision } = $('Contrôler').first().json;
const attendu = $input.first().json; // Sur la sortie d'erreur, n8n rend l'ENTRÉE plus un champ « error » : l'id y est aussi.
if (attendu.error || typeof attendu.montant !== 'number') return [{ json: { id, etat: 'refusé', motif: 'aucune validation en attente' } }];
if (decision.accord !== true) return [{ json: { id, etat: 'refusé', motif: `refusé par ${decision.par}` } }];
return [{ json: { id, etat: 'classé', motif: '', dossier: { ...attendu, valide_par: decision.par } } }];
