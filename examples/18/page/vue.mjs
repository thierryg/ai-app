// Des événements AG-UI vers une vue. Aucun accès à la page ni au réseau : tout se teste.
export const vide = () => ({ etat: 'repos', etape: null, messages: [], appels: {}, partage: {}, demandes: [], jetons: 0, erreur: null, seq: -1, alertes: [] });

// Applique une liste de modifications JSON Patch (RFC 6902, ops add, replace et remove), toutes ou aucune.
export function modifier(document, operations) {
  const copie = structuredClone(document);
  for (const { op, path, value } of operations) {
    const cles = path.split('/').slice(1).map((c) => c.replaceAll('~1', '/').replaceAll('~0', '~'));
    const derniere = cles.pop();
    const parent = cles.reduce((o, c) => o?.[c], copie);
    if (parent === null || typeof parent !== 'object') throw new Error(`chemin inconnu : ${path}`);
    const existe = Object.hasOwn(parent, derniere);
    if (op !== 'add' && !existe) throw new Error(`rien à cet endroit : ${path}`);
    if (Array.isArray(parent) && op !== 'replace') {
      const rang = derniere === '-' ? parent.length : Number(derniere);
      if (!Number.isInteger(rang) || rang < 0 || rang > parent.length) throw new Error(`rang impossible : ${path}`);
      parent.splice(rang, op === 'add' ? 0 : 1, ...(op === 'add' ? [value] : []));
    } else if (op === 'remove') delete parent[derniere];
    else if (op === 'add' || op === 'replace') parent[derniere] = value;
    else throw new Error(`opération inconnue : ${op}`);
  }
  return copie;
}

// Rend une nouvelle vue. Un événement inconnu est ignoré : l'agent est peut-être plus récent que la page.
export function appliquer(vue, e) {
  const v = { ...vue, alertes: [...vue.alertes] };
  const seq = e.metadata?.seq;
  if (seq !== undefined && e.type !== 'RUN_STARTED') {
    if (seq <= v.seq) return { ...v, alertes: [...v.alertes, `événement ${seq} déjà reçu`] }; // Doublon : on ne l'applique pas.
    if (seq > v.seq + 1) v.alertes.push(`il manque ${seq - v.seq - 1} événement(s) avant le ${seq}`);
  }
  if (seq !== undefined) v.seq = seq;
  const message = (id, change) => v.messages.map((m) => m.id === id ? { ...m, ...change(m) } : m);
  const appel = (change) => ({ ...v.appels, [e.toolCallId]: { ...v.appels[e.toolCallId], ...change } });
  switch (e.type) {
    case 'RUN_STARTED': return { ...v, etat: 'en cours', etape: null, demandes: [], erreur: null, jetons: 0 };
    case 'MESSAGES_SNAPSHOT': { // Une photo remplace. Elle ne s'ajoute pas : c'est ce qui rend la reconnexion sans danger.
      v.messages = e.messages;
      v.appels = {};
      for (const a of e.messages.flatMap((m) => m.toolCalls ?? [])) v.appels[a.id] = { nom: a.function.name, arguments: a.function.arguments };
      for (const m of e.messages.filter((x) => x.role === 'tool')) v.appels[m.toolCallId] = { ...v.appels[m.toolCallId], resultat: m.content };
      return v;
    }
    case 'STATE_SNAPSHOT': return { ...v, partage: e.snapshot };
    case 'STATE_DELTA':
      try { return { ...v, partage: modifier(v.partage, e.delta) }; } catch (erreur) { return { ...v, alertes: [...v.alertes, erreur.message] }; }
    case 'STEP_STARTED': return { ...v, etape: e.stepName };
    case 'STEP_FINISHED': return { ...v, etape: null };
    case 'TEXT_MESSAGE_START': return { ...v, messages: [...v.messages, { id: e.messageId, role: e.role, content: '' }] };
    case 'TEXT_MESSAGE_CONTENT': return { ...v, messages: message(e.messageId, (m) => ({ content: m.content + e.delta })) };
    case 'TOOL_CALL_START': return { ...v, appels: appel({ nom: e.toolCallName, arguments: '' }) };
    case 'TOOL_CALL_ARGS': return { ...v, appels: appel({ arguments: (v.appels[e.toolCallId]?.arguments ?? '') + e.delta }) };
    case 'TOOL_CALL_RESULT': return { ...v, appels: appel({ resultat: e.content }) };
    case 'RUN_ERROR': return { ...v, etat: 'en échec', etape: null, erreur: e.message };
    case 'RUN_FINISHED': {
      const issue = e.outcome?.type ?? 'success';
      return { ...v, etape: null, etat: { success: 'terminé', interrupt: 'attend votre décision', cancelled: 'arrêté' }[issue] ?? 'terminé',
        demandes: e.outcome?.interrupts ?? [], jetons: (e.usage ?? []).reduce((n, u) => n + (u.totalTokens ?? 0), 0) };
    }
    default: return v;
  }
}

// Le flux s'est tu sans RUN_FINISHED ni RUN_ERROR : on ne sait pas comment il a fini. On ne dit donc pas « terminé ».
export const couper = (vue) => vue.etat === 'en cours' ? { ...vue, etat: 'connexion perdue' } : vue;

// Découpe un flux SSE en événements, quel que soit le découpage des paquets.
export async function* evenements(corps) {
  const decodeur = new TextDecoder();
  let reste = '';
  for await (const octets of corps) {
    const blocs = (reste + decodeur.decode(octets, { stream: true })).split('\n\n');
    reste = blocs.pop();
    for (const bloc of blocs) {
      const donnee = bloc.split('\n').filter((l) => l.startsWith('data:')).map((l) => l.slice(5).trimStart()).join('\n');
      if (donnee) yield JSON.parse(donnee);
    }
  }
}
