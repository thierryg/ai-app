CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: prevoir
prevoir: prevoir.cpp
	$(CXX) $(CXXFLAGS) prevoir.cpp -o $@
commande:
	@echo "./prevoir"
executer: prevoir
	@MODELE=../../donnees/modele.json ./prevoir < ../../donnees/demandes.jsonl
.PHONY: construire commande executer
