CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: client
client: client.c
	$(CC) $(CFLAGS) $< -o $@ -lcurl -lcjson -lpthread
commande:
	@echo "./client"
executer:
	@./client "$$NOMBRE"
.PHONY: construire commande executer
