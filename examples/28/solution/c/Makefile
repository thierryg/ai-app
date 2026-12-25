CFLAGS = -std=c17 -D_GNU_SOURCE -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: relais
relais: relais.c
	$(CC) $(CFLAGS) $< -o $@ -lcurl -lcjson -lcrypto
commande:
	@echo "./relais"
executer:
	@echo '{"etat": true}' | ./relais
.PHONY: construire commande executer
