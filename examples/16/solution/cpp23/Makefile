CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: serveur
serveur: serveur.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcrypto
commande:
	@echo "./serveur"
executer:
	@DONNEES=../../donnees ./serveur < ../../donnees/demandes.jsonl
.PHONY: construire commande executer
