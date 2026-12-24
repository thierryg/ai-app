#!/bin/sh
# Écrit .env avec des secrets tirés au hasard. Ce fichier ne quitte jamais votre poste : git l'ignore.
set -eu
cd "$(dirname "$0")"
[ -e .env ] && { echo ".env existe déjà"; exit 0; }
umask 077
{
    for nom in CLE_BASE CLE_SEL CLE_CLICKHOUSE CLE_REDIS CLE_MINIO CLE_SESSION LANGFUSE_MOT_DE_PASSE; do echo "$nom=$(openssl rand -hex 16)"; done
    echo "CLE_CHIFFREMENT=$(openssl rand -hex 32)"
    echo "LANGFUSE_CLE_PUBLIQUE=pk-lf-$(openssl rand -hex 16)"
    echo "LANGFUSE_CLE_SECRETE=sk-lf-$(openssl rand -hex 16)"
} > .env
echo "secrets écrits dans .env"
