construire:
	@ln -sfn /opt/temporal/node_modules node_modules; for f in *.js; do node --check $$f || exit 1; done
commande:
	@echo "node ouvrier.js"
executer: construire
	@node ouvrier.js
.PHONY: construire commande executer
