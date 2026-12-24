CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: recherche
recherche: recherche.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcurl
commande:
	@echo "./recherche"
executer:
	@echo '{"mode": "bm25", "question": "AX-4411-A"}' | ./recherche ../../donnees
.PHONY: construire commande executer
