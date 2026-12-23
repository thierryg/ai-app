CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: agent
agent: agent.c
	$(CC) $(CFLAGS) $< -o $@ -lcurl -lcjson -lpthread
commande:
	@echo "./agent"
executer:
	@./agent ../../donnees/outils.json
.PHONY: construire commande executer
