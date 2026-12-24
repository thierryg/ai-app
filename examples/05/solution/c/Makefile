CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: banc
banc: banc.c
	$(CC) $(CFLAGS) $< -o $@ -lcurl -lcjson -lm -pthread
commande:
	@echo "./banc"
executer: banc
	@./banc < ../../donnees/demande-exemple.json
.PHONY: construire commande executer
