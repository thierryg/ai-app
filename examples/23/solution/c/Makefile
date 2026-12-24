CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
SOURCES = garde.c filtre.c journal.c http.c
construire: garde
garde: $(SOURCES) garde.h http.h
	$(CC) $(CFLAGS) $(SOURCES) -o $@ -lcurl -lcjson -lcrypto -pthread
commande:
	@echo "./garde ../../donnees/politique.json"
executer: garde
	@echo "Voir ../README.md : la garde a besoin du laboratoire."
.PHONY: construire commande executer
