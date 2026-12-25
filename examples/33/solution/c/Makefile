CFLAGS = -std=c17 -D_GNU_SOURCE -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: recette
recette: recette.c
	$(CC) $(CFLAGS) $< -o $@ -lcjson
commande:
	@echo "./recette"
executer:
	@./recette < $${DOSSIER:-../../donnees/dossier.json} || true
.PHONY: construire commande executer
