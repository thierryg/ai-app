import { appliquer, couper, evenements, vide } from './vue.mjs';

const $ = (id) => document.getElementById(id);
const numero = () => crypto.randomUUID().replaceAll('-', '');
const element = (nom, texte = '', classe = '') => Object.assign(document.createElement(nom), { textContent: texte, className: classe });
let vue = vide(), lecture = 0;

// Le fil est dans l'adresse : recharger la page, ou l'envoyer à une collègue, montre la même chose.
if (!location.hash) location.hash = `f-${numero().slice(0, 8)}`;
const fil = () => location.hash.slice(1);
$('jeton').value = sessionStorage.getItem('jeton') ?? '';
$('jeton').addEventListener('change', () => { sessionStorage.setItem('jeton', $('jeton').value); suivre(); });

const appeler = (chemin, corps) => fetch(chemin, { method: corps ? 'POST' : 'GET', body: corps && JSON.stringify(corps),
  headers: { Authorization: `Bearer ${$('jeton').value}`, 'Content-Type': 'application/json' } });

async function lire(reponse) {
  const moi = ++lecture; // Une seule lecture à la fois : l'ancienne se tait.
  if (!reponse.ok) throw new Error((await reponse.json()).erreur);
  try {
    for await (const e of evenements(reponse.body)) {
      if (moi !== lecture) return;
      vue = appliquer(vue, e);
      dessiner();
    }
  } catch { /* La connexion est tombée : couper() le dira. */ }
  if (moi !== lecture) return;
  vue = couper(vue);
  dessiner();
  if (vue.etat === 'connexion perdue') setTimeout(suivre, 1000);
  const audit = await appeler('/audit');
  if (audit.ok) dessinerRegistre((await audit.text()).split('\n').filter(Boolean).map((l) => JSON.parse(l)));
}

// Se raccrocher : la console rejoue l'exécution depuis son début, puis continue en direct.
async function suivre() {
  try {
    const reponse = await appeler(`/fils/${fil()}`);
    if (reponse.status !== 404) await lire(reponse);
  } catch (erreur) { signaler(erreur); }
}

async function envoyer(champs) {
  signaler();
  try {
    await lire(await appeler('/agent', { threadId: fil(), runId: numero(), protocolVersion: '1.0', messages: [], ...champs }));
  } catch (erreur) { signaler(erreur); }
}

const signaler = (erreur) => { $('erreur').textContent = erreur?.message ?? ''; };

$('demander').addEventListener('submit', (e) => {
  e.preventDefault();
  const content = $('question').value.trim();
  if (!content) return;
  $('question').value = '';
  envoyer({ messages: [{ id: numero(), role: 'user', content }] });
});
$('arreter').addEventListener('click', () => appeler(`/fils/${fil()}/annuler`, {}));
addEventListener('hashchange', () => { vue = vide(); dessiner(); suivre(); });

function dessiner() {
  const actif = vue.etat === 'en cours';
  $('etat').textContent = vue.etat + (vue.etape ? ` : ${vue.etape}` : '') + (vue.jetons ? ` (${vue.jetons} jetons)` : '');
  $('arreter').disabled = !actif;
  $('envoyer').disabled = actif || vue.demandes.length > 0;
  if (vue.erreur) signaler({ message: vue.erreur });
  $('messages').replaceChildren(...vue.messages.filter((m) => m.role !== 'tool' && m.content)
    .map((m) => element('div', m.content, m.role === 'user' ? 'question' : 'message')));
  $('appels').replaceChildren(...Object.values(vue.appels).map((a) => {
    const ligne = element('pre', `${a.nom} ${a.arguments}`);
    ligne.append(element('div', a.resultat ? `→ ${a.resultat.slice(0, 160)}` : '…', 'faible'));
    return ligne;
  }));
  if (!$('demandes').childElementCount || !vue.demandes.length) dessinerDemandes(vue.demandes);
}

function dessinerDemandes(demandes) {
  const reponses = new Map(); // La norme veut une réponse à toutes les demandes, en un seul envoi.
  const repondre = (id, status, payload, carte) => {
    reponses.set(id, { interruptId: id, status, ...(payload && { payload }) });
    carte.querySelectorAll('button, textarea, input').forEach((b) => { b.disabled = true; });
    if (reponses.size === demandes.length) {
      $('demandes').replaceChildren();
      envoyer({ resume: demandes.map((d) => reponses.get(d.id)) });
    }
  };
  $('demandes').replaceChildren(...demandes.map((d) => {
    const { outil, touches, reversible, arguments: propose } = d.metadata;
    const carte = element('div', '', `demande${reversible ? '' : ' definitif'}`);
    let empreinte = d.metadata.empreinte, args = propose;
    const titre = element('strong', d.message), faits = element('dl');
    const motif = Object.assign(element('input'), { placeholder: 'motif (facultatif)', maxLength: 300 });
    const zone = Object.assign(element('textarea', JSON.stringify(propose, null, 1)), { hidden: true, rows: 4, cols: 50 });
    const montrer = (vu) => faits.replaceChildren(...Object.entries({ Action: outil, Personnes: vu.touches,
      Retour: vu.reversible ? 'possible' : 'impossible', 'Répondre avant': new Date(d.expiresAt).toLocaleTimeString('fr') })
      .flatMap(([nom, valeur]) => [element('dt', nom, 'faible'), element('dd', String(valeur))]));
    montrer({ touches, reversible });
    const oui = element('button', reversible ? 'Accepter' : 'Accepter, sans retour');
    const revoir = Object.assign(element('button', 'Revoir les conséquences', 'autre'), { hidden: true });
    const changer = element('button', 'Modifier', 'autre'), non = element('button', 'Refuser', 'non');
    changer.onclick = () => { zone.hidden = revoir.hidden = false; changer.hidden = true; };
    zone.oninput = () => { oui.disabled = true; }; // Ce qui est affiché n'est plus ce qui se passerait.
    revoir.onclick = async () => {
      try {
        const saisi = JSON.parse(zone.value), reponse = await appeler('/apercu', { outil, arguments: saisi }), vu = await reponse.json();
        if (!reponse.ok) throw new Error(vu.erreur);
        ({ empreinte } = vu);
        args = saisi;
        titre.textContent = vu.resume;
        montrer(vu);
        oui.disabled = false;
        signaler();
      } catch (erreur) { signaler(erreur); }
    };
    oui.onclick = () => repondre(d.id, 'resolved', { approved: true, empreinte, motif: motif.value,
      ...(args !== propose && { editedArgs: args }) }, carte);
    non.onclick = () => repondre(d.id, 'resolved', { approved: false, motif: motif.value }, carte);
    if (Date.parse(d.expiresAt) <= Date.now()) {
      const passer = element('button', 'Demande expirée : abandonner');
      passer.onclick = () => repondre(d.id, 'cancelled', null, carte);
      carte.append(titre, faits, passer);
      return carte;
    }
    const actions = element('div', '', 'actions');
    actions.append(oui, changer, revoir, non, motif);
    carte.append(titre, faits, element('pre', JSON.stringify(propose)), zone, actions);
    return carte;
  }));
}

function dessinerRegistre(lignes) {
  $('registre').replaceChildren(...lignes.slice(-8).reverse().map((l) => element('div', l.genre === 'décision'
    ? `${l.le.slice(11, 19)} ${l.accord ? '✔' : '✘'} ${l.par} : ${l.vu}` : `${l.le.slice(11, 19)} résultat : ${Object.values(l.resultat)[0]}`)));
}

suivre();
