<!-- Fichier généré par scripts/generer_syllabus.py : ne pas modifier à la main. -->

495 technologies : 50 pratiquées en TP, 136 comparées dans le cours, 309 citées dans l'inventaire.

Un état autre que « actif » est signalé entre parenthèses.

## Chapitre 01. Environnement de travail et installation des dépendances

- **Pratiqué** : Git, Docker, Docker Compose.
- **Comparé** : systemd, OpenSSH, Podman.

## Chapitre 02. Architecture logicielle, API et concurrence

- **Pratiqué** : OpenAPI, PostgreSQL.
- **Comparé** : JSON-RPC, gRPC, WebSocket, SSE, OAuth 2.0, OpenID Connect, JWT, SQLite.
- **Cité** : AsyncAPI, CloudEvents, GraphQL, MySQL, MariaDB, MongoDB.

## Chapitre 03. DevOps et panorama des cinq cycles Ops

- **Pratiqué** : Forgejo, Cosign.
- **Comparé** : GitHub, GitLab, GitLab CI, GitHub Actions, Syft, Gitleaks, Ruff.
- **Cité** : Gitea, SonarQube, Jenkins, Woodpecker CI, Grype, Trivy.

## Chapitre 04. Évolution et fonctionnement interne des LLM

- **Pratiqué** : PyTorch.
- **Comparé** : Hugging Face Transformers.

## Chapitre 05. Inférence locale, quantification et serving

- **Pratiqué** : Ollama, llama.cpp.
- **Comparé** : vLLM, SGLang, ONNX Runtime, CUDA.
- **Cité** : Hugging Face TGI (archivé), LocalAI, LM Studio, Jan, MLX, TensorRT-LLM, NVIDIA Triton, OpenLLM, MLC LLM, Aphrodite Engine, ExLlamaV2 (peu actif), KoboldCpp, GPT4All (peu actif), PowerInfer (peu actif), OpenVINO, AMD ROCm, LiteRT (TensorFlow Lite), NVIDIA NIM.

## Chapitre 06. API de modèles, streaming et sorties structurées

- **Comparé** : Outlines, Instructor.
- **Cité** : Guidance (peu actif), LM Format Enforcer, Jsonformer (peu actif), BAML.

## Chapitre 07. Prompt engineering et context engineering

- **Comparé** : DSPy.
- **Cité** : Humanloop (arrêté), PromptLayer, Agenta.

## Chapitre 08. Tool calling et exécution d'outils

- **Cité** : Jira, Linear, Proxmox VE API, libvirt, Nextcloud, Tavily, Exa, Brave Search API, You.com.

## Chapitre 09. Gateway LLM, routage et FinOps

- **Pratiqué** : LiteLLM.
- **Comparé** : Portkey (peu actif), Kong AI Gateway, Redis, Valkey.
- **Cité** : Bifrost, Cloudflare AI Gateway, OpenRouter, Martian, Unify, TensorZero (archivé).

## Chapitre 10. Pipelines de données et ingestion documentaire

- **Pratiqué** : NATS, Docling.
- **Comparé** : Apache Kafka, RabbitMQ, Airbyte, dlt, DuckDB, Polars, pandas, SeaweedFS, Garage, Crawl4AI, Unstructured, Marker, Tesseract.
- **Cité** : LibreOffice, Redpanda (archivé), Apache Pulsar, Apache NiFi, Meltano, Apache Spark, Apache Flink, dbt, MinIO (archivé), Apache Iceberg, Delta Lake, Firecrawl, Scrapy, Apache Tika, Jina Reader.

## Chapitre 11. Embeddings, recherche vectorielle et reranking

- **Pratiqué** : Qdrant, Sentence Transformers, BGE et BGE-M3.
- **Comparé** : Milvus, Weaviate, Chroma, FAISS, Elasticsearch, OpenSearch, pgvector, ColBERT (peu actif).
- **Cité** : Pinecone, LanceDB, Vespa, E5, Nomic Embed (peu actif), Jina Embeddings et Reranker, GTE, Snowflake Arctic Embed (archivé), Cohere Embed et Rerank, OpenAI Embeddings, Voyage AI, FlashRank.

## Chapitre 12. RAG, du naïf à l'agentique, et GraphRAG

- **Pratiqué** : LlamaIndex.
- **Comparé** : Haystack, RAGFlow, GraphRAG (peu actif), LightRAG, Neo4j, NetworkX.
- **Cité** : txtai, Kotaemon (peu actif), Verba (archivé), Quivr, fastRAG (archivé), FalkorDB, Kuzu (archivé), LadybugDB, Memgraph, GraphFrames.

## Chapitre 14. Frameworks d'agents : comparaison et choix

- **Pratiqué** : LangGraph, CrewAI, Pydantic AI.
- **Comparé** : LangChain, Microsoft Agent Framework, smolagents, OpenAI Agents SDK, Google ADK, Claude Agent SDK, Mastra.
- **Cité** : Semantic Kernel, AutoGen (archivé), AG2, Burr, Agno, Atomic Agents, BeeAI Framework, Julep, Qwen-Agent (peu actif), NeMo Agent Toolkit (archivé), Cloudflare Agents.

## Chapitre 15. Mémoire, état et contexte des agents

- **Comparé** : Letta, Mem0, Graphiti.
- **Cité** : Zep, Cognee.

## Chapitre 16. MCP : serveurs, clients et autorisation

- **Pratiqué** : MCP.

## Chapitre 17. Systèmes multi-agents et A2A

- **Pratiqué** : A2A.
- **Cité** : ACP (archivé), x402, MetaGPT (peu actif), CAMEL.

## Chapitre 18. Interfaces agentiques et validation humaine

- **Pratiqué** : AG-UI.
- **Comparé** : Open WebUI, LibreChat, Gradio, Streamlit, Vercel AI SDK, CopilotKit.
- **Cité** : Mattermost, Rocket.Chat, Matrix, AnythingLLM, LobeChat, Big-AGI, Chatbot UI (peu actif), Chainlit (archivé), Shiny, Reflex, NiceGUI, Flet.

## Chapitre 19. Workflows No-Code et Low-Code

- **Pratiqué** : n8n, Node-RED, Langflow, Dify, Activepieces.
- **Comparé** : Flowise (archivé), Windmill.
- **Cité** : Make, Zapier, Pipedream, Automatisch (peu actif), Huginn, Microsoft Power Automate, Appsmith, Budibase, Retool, Botpress, Coze Studio, Voiceflow, Gumloop, Relevance AI, StackAI, MindStudio, Dust, Beam AI, Lyzr.

## Chapitre 20. Exécution durable et orchestration distribuée

- **Pratiqué** : Temporal.
- **Comparé** : Kestra, Apache Airflow, Prefect, Dagster, Argo Workflows, Camunda, DBOS, Restate.
- **Cité** : Argo Events, Conductor, Orkes, Flowable, Hatchet, BullMQ, Celery, Drools.

## Chapitre 21. Évaluation et tests des systèmes IA

- **Pratiqué** : Ragas.
- **Comparé** : DeepEval, Promptfoo, Inspect AI.
- **Cité** : TruLens, Giskard, Braintrust, Galileo, AgentBench (peu actif).

## Chapitre 22. Observabilité des LLM et des agents

- **Pratiqué** : Langfuse, Prometheus, Grafana, Loki, OpenTelemetry.
- **Comparé** : LangSmith, Arize Phoenix, OpenLLMetry, Grafana Alloy, Jaeger, Tempo.
- **Cité** : Helicone, InfluxDB, Opik, Promtail (arrêté), Fluent Bit, Vector, VictoriaMetrics, Netdata, Zabbix.

## Chapitre 23. Sécurité des applications agentiques

- **Pratiqué** : NeMo Guardrails, Open Policy Agent, Keycloak.
- **Comparé** : Guardrails AI, HashiCorp Vault, OpenBao, Falco.
- **Cité** : LLM Guard (archivé), Lakera Guard, Rebuff (archivé), Cedar, Infisical, SPIRE et SPIFFE.

## Chapitre 24. Gouvernance, conformité et gestion des risques

- **Comparé** : Microsoft Presidio.

## Chapitre 25. Déploiement, CI/CD, Kubernetes et GPU

- **Pratiqué** : K3s, Helm, Argo CD.
- **Comparé** : Kubernetes, Kustomize, Ansible, Terraform, OpenTofu, Flux CD, NVIDIA DCGM, NVIDIA GPU Operator.
- **Cité** : Kyverno, Authentik, Zitadel, Dex, Ory Kratos, MicroK8s, Nomad, OpenShift (peu actif), Pulumi, Crossplane, Packer, Tekton, Ceph, Hugging Face Inference Endpoints, Baseten, Truss, Together AI, Fireworks AI, Runpod, Modal, Workers AI.

## Chapitre 26. MLOps : du jeu de données au réentraînement

- **Pratiqué** : MLflow, Evidently, scikit-learn, DVC.
- **Comparé** : Kubeflow, Feast.
- **Cité** : Weights & Biases, Ray, lakeFS.

## Chapitre 27. Fine-tuning et adaptation des modèles

- **Pratiqué** : Hugging Face PEFT, TRL.
- **Comparé** : bitsandbytes, Axolotl, Unsloth.
- **Cité** : LLaMA-Factory, torchtune, DeepSpeed, Megatron-LM, LitGPT, OpenRLHF, ModelScope, Flower, FedML (peu actif), SDV, Gretel (archivé).

## Chapitre 29. AgentOps : exploiter des agents autonomes

- **Cité** : Mesa.

## Chapitre 31. Agents de développement et pilotage de navigateur

- **Pratiqué** : Playwright.
- **Comparé** : Browser Use, Claude Code, OpenAI Codex, Aider (peu actif), OpenHands, OpenCode.
- **Cité** : Puppeteer, Selenium, Stagehand, Skyvern, Browserbase, Chrome DevTools Protocol, SWE-agent, Cline, Roo Code (archivé), Continue, Goose, Mentat (introuvable), GPT Pilot (peu actif), Devin, Factory Droid, Tabby (archivé), WebArena (peu actif), BrowserGym, UI-TARS (archivé), Gemini CLI, Antigravity, Jules, Cursor, Devin Desktop, Replit Agent, Amp, Kiro, Kimi CLI (archivé), Qwen Code, Mistral Vibe, Agent TARS (archivé), AGI-0, ACT-1.

## Chapitre 32. IA multimodale : vision, audio, image, vidéo

- **Pratiqué** : faster-whisper, Piper.
- **Comparé** : Stable Diffusion et SDXL (peu actif), FLUX (peu actif), ComfyUI, Diffusers, Whisper, whisper.cpp, LLaVA (peu actif), Qwen-VL (peu actif), OpenCV.
- **Cité** : AUTOMATIC1111 (peu actif), InvokeAI, Fooocus (peu actif), Krita AI Diffusion, Wan, HunyuanVideo, LTX-Video, CogVideoX (peu actif), AnimateDiff (peu actif), VideoCrafter (peu actif), NVIDIA NeMo, Vosk, FunASR, Moonshine, Kokoro (peu actif), Coqui TTS et XTTS, F5-TTS, Fish Speech, Parler-TTS (peu actif), StyleTTS2 (peu actif), OpenVoice (peu actif), MeloTTS (peu actif), InternVL (peu actif), MiniCPM-V, Florence-2, Grounding DINO (peu actif), SAM 2 (peu actif), YOLO, Detectron2, ElevenLabs, Vapi, Retell AI, LiveKit Agents, Pipecat, Hume AI, Deepgram, AssemblyAI, Cartesia, PlayAI.

## Chapitre 34. Acteurs, plateformes et agents IA du marché

- **Comparé** : Claude (Anthropic), OpenAI API, Gemini, Microsoft Foundry, Amazon Bedrock AgentCore, Muse, Mistral AI, Qwen, Manus, Perplexity, Agentforce.
- **Cité** : Amazon Nova, Llama, Grok, DeepSeek, Cohere, Jamba, Pi, Kimi, GLM, MiniMax, Hunyuan, Doubao, HyperCLOVA X, Lindy, Genspark, ChatGPT, Microsoft Copilot, Glean, Elicit, Consensus, ServiceNow AI Agents, Moveworks, watsonx Orchestrate, Joule, Oracle AI Agents, Palantir AIP, UiPath, Automation Anywhere, Workday, Pega, Kore.ai, Appian, Sierra, Decagon, Harvey, Ema.
