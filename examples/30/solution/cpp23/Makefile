CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: veilleur
veilleur: veilleur.cpp
	$(CXX) $(CXXFLAGS) $< -o $@
commande:
	@echo "./veilleur"
executer:
	@echo '{"bilan": true}' | TOPOLOGIE=$${TOPOLOGIE:-../../donnees/topologie.json} ./veilleur
.PHONY: construire commande executer
