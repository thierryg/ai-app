construire:
	@javac -Xlint:all,-serial -Werror -cp "$(CLASSPATH_LIBS)" -d classes Agent.java
commande:
	@echo "java -cp 'classes:$(CLASSPATH_LIBS)' Agent ../../donnees/agent.json"
executer:
	@echo '{"tache": "Le cache est en panne. Remets-le en marche."}' | java -cp 'classes:$(CLASSPATH_LIBS)' Agent ../../donnees/agent.json
.PHONY: construire commande executer
