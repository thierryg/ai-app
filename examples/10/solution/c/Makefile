CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: ingerer
ingerer: ingerer.c
	$(CC) $(CFLAGS) $< -o $@ -lcjson -lcrypto
commande:
	@echo "./ingerer"
executer: ingerer
	@./ingerer dossier /tmp/ingestion ../../donnees/propres ../../donnees/imparfaits
.PHONY: construire commande executer
