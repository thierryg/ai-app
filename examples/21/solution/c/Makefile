CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: barriere
barriere: barriere.c
	$(CC) $(CFLAGS) $< -o $@ -lcurl -lcjson -lcrypto -lm
commande:
	@echo "./barriere"
executer: barriere
	@./barriere decider ../../donnees/reference.json ../../donnees/candidat.json
.PHONY: construire commande executer
