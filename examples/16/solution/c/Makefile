CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: serveur
serveur: serveur.c
	$(CC) $(CFLAGS) $< -o $@ -lcjson -lcrypto -lpthread
commande:
	@echo "./serveur"
executer:
	@DONNEES=../../donnees ./serveur < ../../donnees/demandes.jsonl
.PHONY: construire commande executer
