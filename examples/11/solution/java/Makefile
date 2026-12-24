LIBS = $(CLASSPATH_LIBS)
construire:
	@javac -Xlint:all,-serial -Werror -cp "$(LIBS)" -d classes Recherche.java
commande:
	@echo "java -cp 'classes:$(CLASSPATH_LIBS)' Recherche"
executer:
	@echo '{"mode": "bm25", "question": "AX-4411-A"}' | java -cp 'classes:$(CLASSPATH_LIBS)' Recherche ../../donnees
.PHONY: construire commande executer
