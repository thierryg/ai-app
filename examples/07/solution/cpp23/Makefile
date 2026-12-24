CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: banc
banc: banc.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcurl  -lcrypto 
commande:
	@echo "./banc"
executer: banc
	@./banc evaluer ../../prompts/triage/v4 ../../donnees/test.jsonl
.PHONY: construire commande executer
