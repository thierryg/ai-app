CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: reconcilier
reconcilier: reconcilier.cpp
	$(CXX) $(CXXFLAGS) reconcilier.cpp -o $@ -lcurl -lcrypto
commande:
	@echo "./reconcilier"
executer: reconcilier
	@echo "Voir ../README.md : le réconciliateur a besoin d'un cluster."
.PHONY: construire commande executer
