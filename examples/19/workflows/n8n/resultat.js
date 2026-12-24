// La dernière étape qui a décidé de l'état a raison. « isExecuted » évite de lire une étape jamais atteinte.
for (const nom of ['Panne', 'Décider', 'Vérifier', 'Contrôler']) {
  if ($(nom).isExecuted) {
    const { id, etat, motif } = $(nom).first().json;
    return [{ json: { id, etat, motif: motif ?? '' } }];
  }
}
