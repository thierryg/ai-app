CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: relais
relais: relais.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcurl -lcrypto
commande:
	@echo "./relais"
executer:
	@echo '{"etat": true}' | ./relais
.PHONY: construire commande executer
