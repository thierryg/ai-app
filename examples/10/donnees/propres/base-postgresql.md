---
date: 2026-08-02
equipe: exploitation
---
# Base PostgreSQL

La production utilise PostgreSQL 18 sur le serveur `base-1`, avec un réplica en lecture sur `base-2`.

## Connexions

Les applications ne se connectent jamais directement. Elles passent par PgBouncer, sur le port 6432. La limite est de 200 connexions par application. L'erreur « too many clients already » indique presque toujours une application qui contourne PgBouncer.

## Espace disque

Le volume `/var/lib/postgresql` mesure 500 Go. Trois seuils sont surveillés :

- 75 % : message dans le canal `#exploitation` ;
- 85 % : ticket automatique ;
- 92 % : appel de l'astreinte.

Quand le disque est plein, PostgreSQL ne peut plus écrire ses journaux et s'arrête. Ne supprimez jamais le contenu de `pg_wal` à la main.

## Requêtes lentes

Toute requête de plus de 500 millisecondes est enregistrée. Le rapport part chaque lundi à 8 h.

```sql
SELECT query, calls, mean_exec_time
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 10;
```

## Basculer vers le réplica

La bascule est manuelle. Elle demande l'accord de deux personnes de l'exploitation et coupe le service pendant 2 à 3 minutes.
