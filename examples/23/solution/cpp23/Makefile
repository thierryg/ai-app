CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: garde
garde: garde.cpp http.hpp
	$(CXX) $(CXXFLAGS) garde.cpp -o $@ -lcurl -lcrypto
commande:
	@echo "./garde ../../donnees/politique.json"
executer: garde
	@echo "Voir ../README.md : la garde a besoin du laboratoire."
.PHONY: construire commande executer
