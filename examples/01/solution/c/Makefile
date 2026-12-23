CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: client
client: client.c
	$(CC) $(CFLAGS) $< -o $@ -lcurl -lcjson
commande:
	@echo "./client"
executer:
	@./client "$$QUESTION"
.PHONY: construire commande executer
