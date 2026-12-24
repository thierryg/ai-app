# Mesures

`mesurer.py [langage…]` lance un voyage, puis cent, puis tue l'ouvrier trois fois pendant une réservation. Il se lance dans l'image `durable` :

```bash
python3 scripts/conteneur.py durable python3 examples/20/mesures/mesurer.py
```

Résultats du 24 décembre 2026, Intel i7-1360P, serveur de développement. La machine servait aussi à autre chose : charge moyenne de 11.

```json
{"langage": "python3", "un_voyage_ms": 500, "cent_a_la_fois_s": 7.1, "reprise_s (ouvrier prêt, voyage fini)": [[0.6, 15.9], [0.6, 15.8], [0.5, 15.5]]}
{"langage": "golang", "un_voyage_ms": 500, "cent_a_la_fois_s": 8.3, "reprise_s (ouvrier prêt, voyage fini)": [[0.1, 10.4], [0.1, 10.7], [0.2, 10.9]]}
{"langage": "nodejs", "un_voyage_ms": 499, "cent_a_la_fois_s": 13.4, "reprise_s (ouvrier prêt, voyage fini)": [[2.8, 15.8], [2.9, 16.1], [2.7, 15.9]]}
```

Un premier essai, avec une charge de 37, donnait pour cent voyages 17,8 s, 15,0 s et 6,7 s. L'ordre s'inverse : ne comparez pas les langages avec cette ligne. La reprise, elle, reste la même : elle dépend de délais, pas de la vitesse de la machine.

## Six langages

Le même jour, un peu plus tard, avec les six versions. Charge moyenne de 19 à 24 : la machine travaillait beaucoup.

```json
{"langage": "c", "un_voyage_ms": 951, "cent_a_la_fois_s": 5.6, "reprise_s (ouvrier prêt, voyage fini)": [[0.0, 5.6], [0.0, 6.0], [0.0, 5.8]]}
{"langage": "cpp23", "un_voyage_ms": 951, "cent_a_la_fois_s": 6.0, "reprise_s (ouvrier prêt, voyage fini)": [[0.0, 5.2], [0.0, 5.8], [0.0, 5.9]]}
{"langage": "golang", "un_voyage_ms": 500, "cent_a_la_fois_s": 6.2, "reprise_s (ouvrier prêt, voyage fini)": [[0.1, 10.5], [0.1, 10.8], [0.1, 10.9]]}
{"langage": "rust", "un_voyage_ms": 501, "cent_a_la_fois_s": 7.9, "reprise_s (ouvrier prêt, voyage fini)": [[0.2, 15.4], [0.2, 15.9], [0.3, 15.5]]}
{"langage": "nodejs", "un_voyage_ms": 500, "cent_a_la_fois_s": 7.6, "reprise_s (ouvrier prêt, voyage fini)": [[2.6, 15.8], [2.4, 16.0], [3.2, 15.6]]}
{"langage": "python3", "un_voyage_ms": 499, "cent_a_la_fois_s": 8.1, "reprise_s (ouvrier prêt, voyage fini)": [[0.7, 15.4], [0.5, 16.0], [0.8, 15.7]]}
```

- **Reprise.** C et C++ : 5 à 6 secondes. Notre moteur écrit à la main n'a pas de file attitrée ; il n'attend donc que le délai de l'activité. Go ajoute cinq secondes, Python, Node.js et Rust dix.
- **Un voyage seul.** C et C++ mettent près de deux fois plus de temps : 950 ms contre 500. Nous n'avons pas isolé la cause.
