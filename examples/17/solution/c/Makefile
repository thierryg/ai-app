CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: equipe
equipe: agent.c superviseur.c commun.c http.c equipe.h http.h
	$(CC) $(CFLAGS) agent.c superviseur.c commun.c http.c -o $@ -lcurl -lcjson -lcrypto -pthread
commande:
	@echo "./equipe"
executer: equipe
	@echo "./equipe agent 8120   puis   ./equipe superviseur"
.PHONY: construire commande executer
