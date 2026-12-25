CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: superviseur
superviseur: superviseur.cpp
	$(CXX) $(CXXFLAGS) $< -o $@
commande:
	@echo "./superviseur"
executer:
	@echo '{"etat": true}' | POLITIQUE=$${POLITIQUE:-../../donnees/politique.json} JOURNAL=$${JOURNAL:-/dev/null} ./superviseur
.PHONY: construire commande executer
