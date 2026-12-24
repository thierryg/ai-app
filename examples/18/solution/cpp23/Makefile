CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: console
console: console.cpp fil.hpp monde.hpp http.hpp
	$(CXX) $(CXXFLAGS) console.cpp -o $@ -lcurl -lcrypto
commande:
	@echo "./console"
executer: console
	@echo "Voir ../README.md : la console a besoin du monde et d un modele."
.PHONY: construire commande executer
