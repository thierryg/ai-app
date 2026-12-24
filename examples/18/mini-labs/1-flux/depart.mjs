// Affichez le texte au fil de l'eau, et sachez l'arrêter.
//
// demarrer(adresse, montrer) lance POST adresse, et rend { arreter, fini }.
//   montrer({ texte, etat })  est appelée à chaque changement.
//   etat : « en cours », puis « terminé », « en échec », « arrêté » ou « connexion perdue ».
//   arreter()                 coupe la connexion. Plus aucun appel à montrer ensuite, sauf un dernier : « arrêté ».
//   fini                      une promesse, tenue quand tout est fini. Elle ne rejette jamais.
//
// Ce départ attend la fin avant d'afficher, ne s'arrête pas, et croit que tout flux qui se tait a réussi.
export function demarrer(adresse, montrer) {
  const fini = (async () => {
    const reponse = await fetch(adresse, { method: 'POST' });
    const texte = (await reponse.text()).split('\n\n').filter(Boolean).map((b) => JSON.parse(b.slice(5)))
      .filter((e) => e.type === 'TEXT_MESSAGE_CONTENT').map((e) => e.delta).join('');
    montrer({ texte, etat: 'terminé' });
  })();
  return { arreter() {}, fini };
}
