CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
SOURCES = reconcilier.c cluster.c dossier.c
construire: reconcilier
reconcilier: $(SOURCES) gitops.h
	$(CC) $(CFLAGS) $(SOURCES) -o $@ -lcurl -lcjson -lcrypto -lm
commande:
	@echo "./reconcilier"
executer: reconcilier
	@echo "Voir ../README.md : le réconciliateur a besoin d'un cluster."
.PHONY: construire commande executer
