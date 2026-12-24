CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: banc
banc: banc.c
	$(CC) $(CFLAGS) $< -o $@ -lcurl -lcjson -lcrypto -lm -pthread
commande:
	@echo "./banc"
executer: banc
	@./banc evaluer ../../prompts/triage/v4 ../../donnees/test.jsonl
.PHONY: construire commande executer
