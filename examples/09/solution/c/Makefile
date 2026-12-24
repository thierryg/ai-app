CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: gateway
gateway: gateway.c http.c http.h
	$(CC) $(CFLAGS) gateway.c http.c -o $@ -lcurl -lcjson -lcrypto -lm -pthread
commande:
	@echo "./gateway"
executer: gateway
	@./gateway ../../donnees/config.json
.PHONY: construire commande executer
