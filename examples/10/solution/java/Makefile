LIBS = $(CLASSPATH_LIBS)
construire:
	@javac -Xlint:all,-serial -Werror -cp "$(LIBS)" -d classes Ingerer.java
commande:
	@echo "java -Xshare:auto -XX:TieredStopAtLevel=1 -cp 'classes:$(CLASSPATH_LIBS)' Ingerer"
executer:
	@java -cp 'classes:$(CLASSPATH_LIBS)' Ingerer dossier /tmp/ingestion ../../donnees/propres ../../donnees/imparfaits
.PHONY: construire commande executer
