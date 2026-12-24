// Le montant lu par le modèle doit se trouver dans le document.
const { id, texte } = $('Contrôler').first().json;
let c = {};
try { c = JSON.parse($input.first().json.choices[0].message.content) ?? {}; } catch { /* Un texte libre : aucun champ. */ }
const rendre = (etat, motif = '') => [{ json: { id, etat, motif, dossier: { id, type: c.type, fournisseur: c.fournisseur, montant: c.montant, echeance: c.echeance } } }];
if (!['facture', 'devis'].includes(c.type)) return rendre('à trier', 'ni facture ni devis');
const ecrits = (texte.match(/\d[\d\s]*(?:,\d+)?/g) ?? []).map((n) => Number(n.replace(/\s/g, '').replace(',', '.')));
if (typeof c.montant !== 'number' || c.montant <= 0 || !ecrits.includes(c.montant)) return rendre('à trier', 'montant absent du document');
return rendre(c.montant >= 1000 ? 'à valider' : 'classé');
