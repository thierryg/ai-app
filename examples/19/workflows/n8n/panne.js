// Une étape a échoué trois fois. On garde le document et la raison : rien ne disparaît.
const e = $input.first().json.error;
return [{ json: { id: $('Contrôler').first().json.id, etat: 'en erreur', motif: `panne : ${e?.message ?? e}` } }];
