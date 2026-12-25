CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: trier
trier: trier.c
	$(CC) $(CFLAGS) trier.c -o $@ -lcjson -lm
commande:
	@echo "./trier"
executer: trier
	@TEST=../../donnees/test.jsonl ./trier < ../../donnees/brut.jsonl
.PHONY: construire commande executer
