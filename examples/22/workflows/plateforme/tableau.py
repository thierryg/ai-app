"""Écrit grafana/agent.json. Un tableau de bord se relit et se versionne : le générer évite 600 lignes de JSON à la main.

Trois rangées, dans l'ordre des questions d'une astreinte : les gens souffrent-ils ? où ? combien cela coûte-t-il ?
"""
import json
import pathlib

BLEU, ORANGE, GRIS, ROUGE = "#257de0", "#f47230", "#898781", "#d03b3b"
SOURCE = {"type": "prometheus", "uid": "metriques"}
A, C = "gen_ai_invoke_agent_duration_seconds", "gen_ai_client_inference"
F = "[$__rate_interval]"
panneaux = []


def panneau(titre, aide, x, y, l, h, unite, *requetes, forme="timeseries", seuils=None, **options):
    """requetes : (légende, expression, couleur)."""
    defauts = {"unit": unite, "min": 0, "noValue": "aucune mission"}
    if forme == "timeseries":
        defauts["custom"] = {"lineWidth": 2, "fillOpacity": 0, "showPoints": "auto", "pointSize": 6, "spanNulls": 60000}
        options = {"legend": {"showLegend": len(requetes) > 1, "placement": "bottom"}, "tooltip": {"mode": "multi"}}
    else:
        options = {"reduceOptions": {"calcs": ["lastNotNull"]}, "colorMode": "value", "graphMode": "none", "textMode": "value"}
        etapes = [{"color": "text", "value": None}, *([{"color": ROUGE, "value": seuils}] if seuils else [])]
        defauts |= {"color": {"mode": "thresholds"}, "thresholds": {"mode": "absolute", "steps": etapes}}
    regles = [{"matcher": {"id": "byName", "options": nom}, "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": couleur}}]}
              for nom, _, couleur in requetes if forme == "timeseries"]
    panneaux.append({"id": len(panneaux) + 1, "type": forme, "title": titre, "description": aide, "datasource": SOURCE, "gridPos": {"x": x, "y": y, "w": l, "h": h},
                     "targets": [{"refId": chr(65 + i), "expr": e, "legendFormat": n, "datasource": SOURCE} for i, (n, e, _) in enumerate(requetes)],
                     "fieldConfig": {"defaults": defauts, "overrides": regles}, "options": options})


def quantile(q, metrique, par="le"):
    return f"histogram_quantile({q}, sum by ({par}) (rate({metrique}_bucket{F})))"


PERIODE = "[$__range]"
panneau("Missions", "Sur la période affichée.", 0, 0, 6, 4, "short", ("", f"round(sum(increase({A}_count{PERIODE})))", ""), forme="stat")
panneau("Missions en échec", "Erreur, budget épuisé ou outil en panne.", 6, 0, 6, 4, "percentunit",
        ("", f'(sum(increase({A}_count{{error_type!=""}}{PERIODE})) or vector(0)) / sum(increase({A}_count{PERIODE}))', ""), forme="stat", seuils=0.2)
panneau("Premier mot, au pire pour 1 sur 20", "95e centile de l'attente avant le premier morceau de réponse du modèle.", 12, 0, 6, 4, "s",
        ("", f"histogram_quantile(0.95, sum by (le) (increase({C}_time_to_first_chunk_seconds_bucket{PERIODE})))", ""), forme="stat", seuils=5)
panneau("Coût d'une mission", "Dépense divisée par le nombre de missions.", 18, 0, 6, 4, "currencyEUR",
        ("", f"sum(increase(cursus_cout_EUR_total{PERIODE})) / sum(increase({A}_count{PERIODE}))", ""), forme="stat")
panneau("Attente du premier mot", "La médiane dit l'habitude, le 95e centile dit les plaintes.", 0, 4, 12, 8, "s",
        ("95e centile", quantile(0.95, f"{C}_time_to_first_chunk_seconds"), ORANGE), ("médiane", quantile(0.5, f"{C}_time_to_first_chunk_seconds"), BLEU))
panneau("Part des jetons d'entrée servie par le cache", "Si elle tombe, le début de la consigne a changé.", 12, 4, 12, 8, "percentunit",
        ("part du cache", f"sum(rate({C}_usage_cache_read_input_tokens_total{F})) / sum(rate({C}_usage_input_tokens_total{F}))", BLEU))
panneau("Durée d'une mission", "Tout compris : modèle, outils, attentes.", 0, 12, 12, 8, "s", ("95e centile", quantile(0.95, A), ORANGE), ("médiane", quantile(0.5, A), BLEU))
panneau("Appels d'outils par minute", "Une ligne rouge qui monte seule : un outil est en panne.", 12, 12, 12, 8, "short",
        ("réussis", f'60 * sum(rate(gen_ai_execute_tool_duration_seconds_count{{error_type=""}}{F}))', GRIS),
        ("en erreur", f'60 * sum(rate(gen_ai_execute_tool_duration_seconds_count{{error_type!=""}}{F}))', ROUGE))
panneau("Dépense par heure", "Au rythme du moment.", 0, 20, 12, 8, "currencyEUR", ("dépense", f"3600 * sum(rate(cursus_cout_EUR_total{F}))", BLEU))
panneaux.append({"id": 99, "type": "table", "title": "Dernières missions : cliquer sur une trace", "datasource": {"type": "tempo", "uid": "traces"},
                 "gridPos": {"x": 12, "y": 20, "w": 12, "h": 8}, "options": {}, "fieldConfig": {"defaults": {}, "overrides": []},
                 "targets": [{"refId": "A", "queryType": "traceql", "query": '{ name =~ "invoke_agent.*" }', "limit": 20, "tableType": "traces"}]})
tableau = {"uid": "agent", "title": "Agent d'exploitation", "schemaVersion": 41, "editable": True, "refresh": "10s", "time": {"from": "now-15m", "to": "now"},
           "timezone": "browser", "templating": {"list": []}, "annotations": {"list": []}, "panels": panneaux}
(pathlib.Path(__file__).parent / "grafana/agent.json").write_text(json.dumps(tableau, ensure_ascii=False, indent=1) + "\n", "utf-8")
