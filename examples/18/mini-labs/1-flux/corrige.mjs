const FINS = { success: 'terminé', cancelled: 'arrêté', interrupt: 'terminé' };

export function demarrer(adresse, montrer) {
  const coupure = new AbortController();
  let vue = { texte: '', etat: 'en cours' };
  const changer = (change) => { vue = { ...vue, ...change }; montrer(vue); };
  const fini = (async () => {
    changer({});
    try {
      const reponse = await fetch(adresse, { method: 'POST', signal: coupure.signal });
      if (!reponse.ok) return changer({ etat: 'en échec' });
      const decodeur = new TextDecoder(); // « stream » garde les octets d'un accent coupé en deux.
      let reste = '';
      for await (const octets of reponse.body) {
        const blocs = (reste + decodeur.decode(octets, { stream: true })).split('\n\n');
        reste = blocs.pop();
        for (const bloc of blocs.filter((b) => b.startsWith('data:'))) {
          if (coupure.signal.aborted) break;
          const e = JSON.parse(bloc.slice(5));
          if (e.type === 'TEXT_MESSAGE_CONTENT') changer({ texte: vue.texte + e.delta });
          else if (e.type === 'RUN_FINISHED') changer({ etat: FINS[e.outcome?.type ?? 'success'] ?? 'terminé' });
          else if (e.type === 'RUN_ERROR') changer({ etat: 'en échec' });
        }
      }
    } catch { /* Coupée par nous, ou par le réseau : la suite fait la différence. */ }
    if (vue.etat === 'en cours') changer({ etat: coupure.signal.aborted ? 'arrêté' : 'connexion perdue' });
  })();
  return { arreter: () => coupure.abort(), fini };
}
