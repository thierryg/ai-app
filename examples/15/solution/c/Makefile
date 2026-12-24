CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: memoire
memoire: memoire.c
	$(CC) $(CFLAGS) $< -o $@ -lcurl -lcjson_utils -lcjson -lsqlite3
commande:
	@echo "./memoire"
executer: memoire
	@./memoire /tmp/memoire.sqlite
.PHONY: construire commande executer
