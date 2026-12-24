CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: recherche
recherche: recherche.c
	$(CC) $(CFLAGS) $< -o $@ -lcurl -lcjson -lm
commande:
	@echo "./recherche"
executer:
	@echo '{"mode": "bm25", "question": "AX-4411-A"}' | ./recherche ../../donnees
.PHONY: construire commande executer
