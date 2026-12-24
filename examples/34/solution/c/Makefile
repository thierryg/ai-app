CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: observatoire
observatoire: observatoire.c
	$(CC) $(CFLAGS) $< -o $@ -lcurl -lcjson
commande:
	@echo "./observatoire"
executer: observatoire
	@./observatoire veiller ../../donnees/catalogue.json
.PHONY: construire commande executer
