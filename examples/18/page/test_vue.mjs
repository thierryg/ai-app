import assert from 'node:assert/strict';
import test from 'node:test';
import { appliquer, couper, evenements, modifier, vide } from './vue.mjs';

const suite = (...types) => types.map(([type, champs], seq) => ({ type, ...champs, metadata: { seq } }));
const jouer = (liste, vue = vide()) => liste.reduce(appliquer, vue);
const DEBUT = [['RUN_STARTED', { threadId: 'f', runId: 'r' }], ['MESSAGES_SNAPSHOT', { messages: [{ id: 'u', role: 'user', content: 'Alors ?' }] }],
  ['STATE_SNAPSHOT', { snapshot: { tour: 0, lectures: [] } }]];
const TEXTE = [['TEXT_MESSAGE_START', { messageId: 'm', role: 'assistant' }], ['TEXT_MESSAGE_CONTENT', { messageId: 'm', delta: 'Tout ' }],
  ['TEXT_MESSAGE_CONTENT', { messageId: 'm', delta: 'va bien.' }], ['TEXT_MESSAGE_END', { messageId: 'm' }]];
const FIN = [['RUN_FINISHED', { outcome: { type: 'success' }, usage: [{ totalTokens: 110 }] }]];

test('une exécution complète', () => {
  const v = jouer(suite(...DEBUT, ...TEXTE, ...FIN));
  assert.deepEqual([v.etat, v.jetons, v.messages.map((m) => m.content), v.alertes], ['terminé', 110, ['Alors ?', 'Tout va bien.'], []]);
});
test('rejouer depuis le début ne double rien', () => {
  const liste = suite(...DEBUT, ...TEXTE, ...FIN);
  const v = jouer(liste, jouer(liste.slice(0, 5)));
  assert.deepEqual([v.messages.length, v.messages[1].content, v.alertes], [2, 'Tout va bien.', []]);
});
test('un événement perdu se voit, un doublon ne compte pas', () => {
  const liste = suite(...DEBUT, ...TEXTE, ...FIN);
  assert.match(jouer(liste.toSpliced(4, 1)).alertes[0], /il manque 1/);
  const v = jouer(liste.toSpliced(4, 0, liste[4]));
  assert.deepEqual([v.messages[1].content, v.alertes], ['Tout va bien.', ['événement 4 déjà reçu']]);
});
test("un appel d'outil, son résultat, et une demande", () => {
  const v = jouer(suite(...DEBUT, ['TOOL_CALL_START', { toolCallId: 'a', toolCallName: 'purger' }], ['TOOL_CALL_ARGS', { toolCallId: 'a', delta: '{"x"' }],
    ['TOOL_CALL_ARGS', { toolCallId: 'a', delta: ':1}' }], ['TOOL_CALL_END', { toolCallId: 'a' }],
    ['RUN_FINISHED', { outcome: { type: 'interrupt', interrupts: [{ id: 'i' }] } }]));
  assert.deepEqual([v.appels.a, v.etat, v.demandes], [{ nom: 'purger', arguments: '{"x":1}' }, 'attend votre décision', [{ id: 'i' }]]);
});
test('arrêté, en échec, coupé : trois fins, trois mots', () => {
  const debut = jouer(suite(...DEBUT));
  assert.equal(appliquer(debut, { type: 'RUN_FINISHED', outcome: { type: 'cancelled' } }).etat, 'arrêté');
  assert.equal(appliquer(debut, { type: 'RUN_ERROR', message: 'panne' }).etat, 'en échec');
  assert.equal(couper(debut).etat, 'connexion perdue');
  assert.equal(couper(jouer(suite(...DEBUT, ...FIN))).etat, 'terminé');
});
test("un événement inconnu n'arrête rien", () => assert.equal(jouer(suite(...DEBUT, ['NOUVEAUTE_2027', {}], ...FIN)).etat, 'terminé'));
test('modifications : toutes ou aucune', () => {
  const avant = { tour: 1, lectures: ['a'] };
  assert.deepEqual(modifier(avant, [{ op: 'replace', path: '/tour', value: 2 }, { op: 'add', path: '/lectures/-', value: 'b' }]), { tour: 2, lectures: ['a', 'b'] });
  assert.throws(() => modifier(avant, [{ op: 'replace', path: '/tour', value: 9 }, { op: 'remove', path: '/absent' }]));
  assert.deepEqual(avant, { tour: 1, lectures: ['a'] });
  const v = jouer(suite(...DEBUT, ['STATE_DELTA', { delta: [{ op: 'replace', path: '/absent', value: 1 }] }], ...FIN));
  assert.deepEqual([v.partage.tour, v.alertes.length], [0, 1]);
});
test('des paquets coupés n’importe où', async () => {
  const octets = new TextEncoder().encode(': vivant\n\ndata: {"type":"A","x":"été"}\n\ndata: {"type":"B"}\n\n');
  for (const taille of [1, 7, 1000]) {
    const recus = [];
    const flux = (async function* () { for (let i = 0; i < octets.length; i += taille) yield octets.slice(i, i + taille); })();
    for await (const e of evenements(flux)) recus.push(e);
    assert.deepEqual(recus, [{ type: 'A', x: 'été' }, { type: 'B' }]);
  }
});
