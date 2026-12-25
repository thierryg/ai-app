CFLAGS = -std=c17 -D_GNU_SOURCE -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: veilleur
veilleur: veilleur.c
	$(CC) $(CFLAGS) $< -o $@ -lcjson -lm
commande:
	@echo "./veilleur"
executer:
	@echo '{"bilan": true}' | TOPOLOGIE=$${TOPOLOGIE:-../../donnees/topologie.json} ./veilleur
.PHONY: construire commande executer
