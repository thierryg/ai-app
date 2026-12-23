"""Un flux court, au format relevé sur llama.cpp, relu bloc par bloc : ce que chaque champ apprend."""
import json

FLUX = '''\
data: {"choices":[{"finish_reason":null,"index":0,"delta":{"role":"assistant","content":null}}]}

data: {"choices":[{"finish_reason":null,"index":0,"delta":{"content":"C"}}]}

data: {"choices":[{"finish_reason":null,"index":0,"delta":{"content":"'est"}}]}

data: {"choices":[{"finish_reason":null,"index":0,"delta":{"content":" tout"}}]}

data: {"choices":[{"finish_reason":"stop","index":0,"delta":{}}]}

data: {"choices":[],"usage":{"completion_tokens":4,"prompt_tokens":18}}

data: [DONE]

'''

texte = ""
for bloc in FLUX.strip().split("\n\n"):
    donnees = bloc.removeprefix("data: ")
    if donnees == "[DONE]":
        print("fin du flux : la réponse est complète")
        break
    objet = json.loads(donnees)
    if objet.get("usage"):
        print("consommation :", objet["usage"])
        continue
    choix = objet["choices"][0]
    morceau = choix["delta"].get("content") or ""
    texte += morceau
    print(f"morceau {morceau!r:9} raison de fin {choix['finish_reason']}")
print("texte assemblé :", repr(texte))
