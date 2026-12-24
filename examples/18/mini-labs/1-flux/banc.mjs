// Le banc d'essai : un petit serveur, et votre fonction devant lui. Lancé par test_flux.py.
import assert from 'node:assert/strict';
import http from 'node:http';
import test, { after, before } from 'node:test';

const { demarrer } = await import(`./${process.env.MODULE ?? 'corrige'}.mjs`);
const attendre = (ms) => new Promise((f) => setTimeout(f, ms));
const mot = (delta) => `data: ${JSON.stringify({ type: 'TEXT_MESSAGE_CONTENT', messageId: 'm', delta })}\n\n`;
const DEBUT = 'data: {"type":"RUN_STARTED","threadId":"f","runId":"r"}\n\n';
const finir = (outcome) => `data: ${JSON.stringify({ type: 'RUN_FINISHED', threadId: 'f', runId: 'r', outcome })}\n\n`;
let serveur, base, coupures = 0;

const ROUTES = {
  async '/normal'(res) {
    res.write(DEBUT + mot('Bon'));
    await attendre(300);
    const octets = Buffer.from(': vivant\n\n' + mot('jour é') + mot('té') + finir({ type: 'success' }));
    const milieu = octets.indexOf(Buffer.from('é')) + 1; // En plein milieu d'une lettre.
    res.write(octets.subarray(0, milieu));
    await attendre(50);
    res.end(octets.subarray(milieu));
  },
  '/echec'(res) { res.end(`${DEBUT}${mot('Je')}data: {"type":"RUN_ERROR","message":"panne"}\n\n`); },
  async '/coupe'(res) { res.write(DEBUT + mot('Je com')); await attendre(100); res.destroy(); },
  '/silence'(res) { res.end(DEBUT + mot('Je com')); },
  async '/sansfin'(res) {
    res.on('close', () => { coupures++; });
    res.write(DEBUT);
    while (!res.destroyed) { res.write(mot('encore ')); await attendre(20); }
  },
};

before(() => new Promise((f) => {
  serveur = http.createServer((req, res) => {
    if (req.url === '/refus') return res.writeHead(403).end('{}');
    res.writeHead(200, { 'Content-Type': 'text/event-stream' });
    ROUTES[req.url](res);
  }).listen(0, '127.0.0.1', () => { base = `http://127.0.0.1:${serveur.address().port}`; f(); });
}));
after(() => { serveur.closeAllConnections(); serveur.close(); });

async function jouer(route) {
  const vues = [];
  await demarrer(base + route, (v) => vues.push(v)).fini;
  return vues;
}

test('le texte arrive avant la fin', async () => {
  const vues = await jouer('/normal');
  assert.deepEqual(vues.at(-1), { texte: 'Bonjour été', etat: 'terminé' });
  assert.ok(vues.some((v) => v.texte === 'Bon' && v.etat === 'en cours'));
});
test('un échec annoncé', async () => assert.deepEqual((await jouer('/echec')).at(-1), { texte: 'Je', etat: 'en échec' }));
test('un refus du serveur', async () => assert.equal((await jouer('/refus')).at(-1).etat, 'en échec'));
test('un flux coupé n’est pas un succès', async () => {
  for (const route of ['/coupe', '/silence']) assert.deepEqual((await jouer(route)).at(-1), { texte: 'Je com', etat: 'connexion perdue' });
});
test('arrêter coupe vraiment', { timeout: 10_000 }, async () => {
  const vues = [], vus = coupures, exe = demarrer(`${base}/sansfin`, (v) => vues.push(v));
  while (vues.length < 5) { assert.ok(vues.length < 5); await attendre(20); }
  exe.arreter();
  await exe.fini;
  const nombre = vues.length;
  await attendre(200);
  assert.equal(vues.at(-1).etat, 'arrêté');
  assert.equal(vues.length, nombre);
  assert.equal(coupures, vus + 1);
});
