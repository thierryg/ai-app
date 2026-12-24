CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: rag
rag: rag.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcurl
commande:
	@echo "./rag"
executer: rag
	@echo '{"question": "Combien de temps un compte reste-t-il verrouillé ?"}' | ./rag
.PHONY: construire commande executer
