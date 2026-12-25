PYTHON ?= python3
N ?=
MODELE ?= qwen3.5:2b

.PHONY: aide modele modele-arret images syllabus complet pdf etudiant chapitre check check-local liens tests test-outils propre

aide:
	@echo "make images            construit les images Docker"
	@echo "make modele            démarre Ollama et télécharge le modèle des TP"
	@echo "make syllabus          régénère les documents du syllabus"
	@echo "make pdf               construit tous les PDF modifiés"
	@echo "make complet           construit un seul PDF avec tous les chapitres"
	@echo "make etudiant          construit les PDF sans corrigés ni notes"
	@echo "make chapitre N=01     construit un chapitre"
	@echo "make -j4 check         lance tous les contrôles et les tests"
	@echo "make propre            supprime build/ et output/"

images:
	docker build -t cursus-ia/documentation:1 docker/documentation
	docker build -t cursus-ia/langages:1 docker/langages
	docker build -t cursus-ia/ia:1 docker/ia
	docker build -t cursus-ia/extraction:1 docker/extraction
	docker build -t cursus-ia/recherche:1 docker/recherche
	docker build -t cursus-ia/agents:1 docker/agents
	docker build -t cursus-ia/durable:1 docker/durable
	docker build -t cursus-ia/evaluation:1 docker/evaluation
	docker build -t cursus-ia/mlops:1 docker/mlops
	docker build -t cursus-ia/adaptation:1 docker/adaptation
	docker build -t cursus-ia/navigateur:1 docker/navigateur
	docker build -t cursus-ia/voix:1 docker/voix

image-voix:
	docker build -t cursus-ia/voix:1 docker/voix

image-navigateur:
	docker build -t cursus-ia/navigateur:1 docker/navigateur

modele:
	docker compose -f docker/ollama/compose.yaml up -d --wait
	docker exec cursus-ia-ollama ollama pull $(MODELE)

modele-arret:
	docker compose -f docker/ollama/compose.yaml stop

syllabus:
	$(PYTHON) scripts/generer_syllabus.py

pdf: syllabus
	$(PYTHON) scripts/build_pdf.py --tout

complet: syllabus
	$(PYTHON) scripts/build_pdf.py --complet

etudiant: syllabus
	$(PYTHON) scripts/build_pdf.py --tout --public etudiant

chapitre:
	$(PYTHON) scripts/build_pdf.py --chapitre $(N)

# Contrôles indépendants, à lancer en parallèle avec -j4.
check: check-local liens tests test-outils
	@echo "Tous les contrôles ont réussi."

check-local:
	$(PYTHON) scripts/generer_syllabus.py --verifier
	$(PYTHON) scripts/verifier.py

liens:
	$(PYTHON) scripts/verifier.py liens

tests:
	$(PYTHON) scripts/tester_exemples.py

test-outils:
	$(PYTHON) -m unittest discover -s outils/faux-llm

propre:
	rm -rf build output
