CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
SOURCES = voyage.c moteur.c proto.c
construire: voyage
voyage: $(SOURCES) moteur.h proto.h
	$(CC) $(CFLAGS) $(SOURCES) -o $@ -lcurl -lcjson -lcrypto -pthread
commande:
	@echo "./voyage"
executer: voyage
	@./voyage
.PHONY: construire commande executer
