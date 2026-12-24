CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: mini
mini: mini.c
	$(CC) $(CFLAGS) $< -o $@ -lcjson -lm
commande:
	@echo "./mini"
executer: mini
	@./mini < ../../donnees/demande-exemple.json
.PHONY: construire commande executer
