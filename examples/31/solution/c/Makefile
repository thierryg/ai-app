CFLAGS = -std=c17 -D_GNU_SOURCE -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: relecteur
relecteur: relecteur.c
	$(CC) $(CFLAGS) $< -o $@ -lcurl -lcjson
commande:
	@echo "./relecteur"
executer:
	@REGLES=$${REGLES:-../../donnees/relecture.json} ./relecteur < ../../donnees/exemple.diff || test $$? = 1
.PHONY: construire commande executer
