CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: gateway
gateway: gateway.cpp http.hpp
	$(CXX) $(CXXFLAGS) gateway.cpp -o $@ -lcurl -lcrypto
commande:
	@echo "./gateway"
executer: gateway
	@./gateway ../../donnees/config.json
.PHONY: construire commande executer
