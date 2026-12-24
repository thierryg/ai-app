construire:
	@javac -Xlint:all,-serial -Werror -cp "$(CLASSPATH_LIBS)" -d classes Serveur.java
commande:
	@echo "java -cp 'classes:$(CLASSPATH_LIBS)' Serveur"
executer:
	@DONNEES=../../donnees java -cp 'classes:$(CLASSPATH_LIBS)' Serveur < ../../donnees/demandes.jsonl
.PHONY: construire commande executer
