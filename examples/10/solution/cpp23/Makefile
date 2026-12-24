CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: ingerer
ingerer: ingerer.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcrypto
commande:
	@echo "./ingerer"
executer: ingerer
	@./ingerer dossier /tmp/ingestion ../../donnees/propres ../../donnees/imparfaits
.PHONY: construire commande executer
