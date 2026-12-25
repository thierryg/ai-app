CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: recette
recette: recette.cpp
	$(CXX) $(CXXFLAGS) $< -o $@
commande:
	@echo "./recette"
executer:
	@./recette < $${DOSSIER:-../../donnees/dossier.json} || true
.PHONY: construire commande executer
