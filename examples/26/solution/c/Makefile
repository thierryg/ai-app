CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: prevoir
prevoir: prevoir.c
	$(CC) $(CFLAGS) prevoir.c -o $@ -lcjson -lm
commande:
	@echo "./prevoir"
executer: prevoir
	@MODELE=../../donnees/modele.json ./prevoir < ../../donnees/demandes.jsonl
.PHONY: construire commande executer
