CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
SOURCES = console.c agent.c fil.c monde.c commun.c http.c
construire: console
console: $(SOURCES) console.h http.h
	$(CC) $(CFLAGS) $(SOURCES) -o $@ -lcurl -lcjson_utils -lcjson -lcrypto -lm -pthread
commande:
	@echo "./console"
executer: console
	@echo "Voir ../README.md : la console a besoin du monde et d un modele."
.PHONY: construire commande executer
