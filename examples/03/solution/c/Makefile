CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: juge
juge: juge.c
	$(CC) $(CFLAGS) $< -o $@ -lcjson -lm
commande:
	@echo "./juge"
executer: juge
	@./juge < ../../donnees/mesures-exemple.json
.PHONY: construire commande executer
