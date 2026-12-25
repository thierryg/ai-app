CFLAGS = -std=c17 -D_GNU_SOURCE -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: meneur
meneur: meneur.c
	$(CC) $(CFLAGS) $< -o $@ -lcjson
commande:
	@echo "./meneur"
executer:
	@cat $${EVENEMENTS:-../../donnees/exemple.jsonl} | CONVERSATION=$${CONVERSATION:-../../donnees/conversation.json} ./meneur
.PHONY: construire commande executer
