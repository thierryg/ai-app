CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: relecteur
relecteur: relecteur.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcurl
commande:
	@echo "./relecteur"
executer:
	@REGLES=$${REGLES:-../../donnees/relecture.json} ./relecteur < ../../donnees/exemple.diff || test $$? = 1
.PHONY: construire commande executer
