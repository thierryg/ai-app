#!/usr/bin/env python3
"""Photographie une page web réellement servie sur ce poste, avec le Chromium de l'image « documentation ».

    python3 scripts/capturer.py http://127.0.0.1:11700/ docs/chapters/05/images/interface.png \\
        [--taper "question"] [--attendre 8] [--taille 1200x760] [--session jeton=ana] [--cookie nom=valeur] \\
        [--cliquer 'Non merci|#ajuster']

Le texte de --taper est saisi dans la zone active, puis validé. La capture est prise après --attendre secondes.
Ajoutez ensuite la ligne de l'image dans CREDITS.md.
"""
import argparse
import pathlib
import subprocess

PROGRAMME = r"""
const { execSync } = require('child_process');
const racine = execSync('npm root -g').toString().trim();
const puppeteer = require(require.resolve('puppeteer', { paths: [racine + '/@mermaid-js/mermaid-cli'] }));
const [url, texte, attendre, taille, session, cookie, cliquer] = process.argv.slice(2);
(async () => {
  const [width, height] = taille.split('x').map(Number);
  const navigateur = await (puppeteer.default ?? puppeteer).launch({
    executablePath: '/usr/bin/chromium', args: ['--no-sandbox', '--disable-gpu'] });
  const page = await navigateur.newPage();
  await page.setViewport({ width, height, deviceScaleFactor: 2 });
  if (session) {
    await page.evaluateOnNewDocument((paire) => {
      const egal = paire.indexOf('=');
      sessionStorage.setItem(paire.slice(0, egal), paire.slice(egal + 1));
    }, session);
  }
  if (cookie) {
    const egal = cookie.indexOf('=');
    await page.setCookie({ url, name: cookie.slice(0, egal), value: cookie.slice(egal + 1) });
  }
  await page.goto(url, { waitUntil: 'networkidle2', timeout: 60000 });
  for (const cible of cliquer ? cliquer.split('|') : []) {
    await new Promise((suite) => setTimeout(suite, 2000));
    if (cible.startsWith('touche:')) { await page.keyboard.press(cible.slice(7)); continue; }
    await (await page.waitForSelector(/^[#.]/.test(cible) ? cible : `::-p-text(${cible})`, { timeout: 15000 })).click();
  }
  if (texte) {
    await new Promise((suite) => setTimeout(suite, 1500));
    await page.keyboard.type(texte);
    await page.keyboard.press('Enter');
  }
  await new Promise((suite) => setTimeout(suite, Number(attendre) * 1000));
  process.stdout.write(Buffer.from(await page.screenshot({ type: 'png' })));
  await navigateur.close();
})().catch((erreur) => { console.error(erreur); process.exit(1); });
"""


def principal():
    analyseur = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    analyseur.add_argument("url")
    analyseur.add_argument("sortie", type=pathlib.Path)
    analyseur.add_argument("--taper", default="")
    analyseur.add_argument("--attendre", default="3")
    analyseur.add_argument("--taille", default="1200x760")
    analyseur.add_argument("--session", default="", help="nom=valeur, écrit dans sessionStorage avant l'ouverture")
    analyseur.add_argument("--cookie", default="", help="nom=valeur, pour une page qui demande une connexion")
    analyseur.add_argument("--cliquer", default="", help="textes, #identifiants, .classes ou touche:Enter, joués avant la capture, séparés par |")
    o = analyseur.parse_args()
    # Le réseau de l'hôte est nécessaire : les services des ateliers n'écoutent que sur 127.0.0.1.
    image = subprocess.run(
        ["docker", "run", "--rm", "-i", "--network", "host", "-e", "HOME=/tmp", "--entrypoint", "node",
         "cursus-ia/documentation:1", "-", o.url, o.taper, o.attendre, o.taille, o.session, o.cookie, o.cliquer],
        input=PROGRAMME.encode(), stdout=subprocess.PIPE, check=True).stdout
    o.sortie.parent.mkdir(parents=True, exist_ok=True)
    o.sortie.write_bytes(image)
    print(f"produit  {o.sortie}  ({len(image) // 1024} Kio)")


if __name__ == "__main__":
    principal()
