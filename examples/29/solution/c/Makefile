CFLAGS = -std=c17 -D_GNU_SOURCE -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: superviseur
superviseur: superviseur.c
	$(CC) $(CFLAGS) $< -o $@ -lcjson
commande:
	@echo "./superviseur"
executer:
	@echo '{"etat": true}' | POLITIQUE=$${POLITIQUE:-../../donnees/politique.json} JOURNAL=$${JOURNAL:-/dev/null} ./superviseur
.PHONY: construire commande executer
