CFLAGS = -std=c17 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: rag
rag: rag.c
	$(CC) $(CFLAGS) $< -o $@ -lcurl -lcjson
commande:
	@echo "./rag"
executer: rag
	@echo '{"question": "Combien de temps un compte reste-t-il verrouillé ?"}' | ./rag
.PHONY: construire commande executer
