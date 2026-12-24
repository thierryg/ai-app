# Mesures

`mesurer.py` interroge une plateforme déjà démarrée, puis la tue pendant qu'elle travaille. `vrai_modele.py` envoie douze documents à un vrai modèle. Résultats du 24 décembre 2026, Intel i7-1360P, une plateforme à la fois :

```json
{"plateforme": "dify", "p50_ms": 326, "p95_ms": 399, "vingt_a_la_fois_s": 3.8, "memoire_mio": 1357, "images_mo": 4004, "client_au_moment_de_l_arret": "RemoteDisconnected", "reprise_seule_en_90_s": false, "retour_en_service_s": 33}
{"plateforme": "n8n", "p50_ms": 66, "p95_ms": 97, "vingt_a_la_fois_s": 1.5, "memoire_mio": 996, "images_mo": 1114, "client_au_moment_de_l_arret": "RemoteDisconnected", "reprise_seule_en_90_s": false, "retour_en_service_s": 27}
{"plateforme": "node-red", "p50_ms": 90, "p95_ms": 97, "vingt_a_la_fois_s": 1.1, "memoire_mio": 143, "images_mo": 400, "client_au_moment_de_l_arret": "RemoteDisconnected", "reprise_seule_en_90_s": false, "retour_en_service_s": 8}
{"plateforme": "langgraph", "p50_ms": 11, "p95_ms": 17, "vingt_a_la_fois_s": 2.1, "memoire_mio": 70, "images_mo": 205, "client_au_moment_de_l_arret": "RemoteDisconnected", "reprise_seule_en_90_s": false, "retour_en_service_s": 8}
{"plateforme": "activepieces", "p50_ms": 235, "p95_ms": 350, "vingt_a_la_fois_s": 26.8, "memoire_mio": 3743, "images_mo": 1641, "client_au_moment_de_l_arret": "RemoteDisconnected", "reprise_seule_en_90_s": false, "retour_en_service_s": 18}
{"plateforme": "langflow", "p50_ms": 115, "p95_ms": 215, "vingt_a_la_fois_s": 2.7, "memoire_mio": 1157, "images_mo": 1810, "client_au_moment_de_l_arret": "RemoteDisconnected", "reprise_seule_en_90_s": false, "retour_en_service_s": 17}
```

`images_mo` additionne toutes les images, sauf celle du bureau. Pour Dify et pour elle seule, cela comprend PostgreSQL et Redis.
