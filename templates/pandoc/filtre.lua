-- Filtre commun : encadrés, code inclus depuis les sources, diagrammes, renvois.
local ENCADRES = {
  attention = {"accent", "Attention"},
  question  = {"primaire", "Vous vous demandez peut-être…"},
  arret     = {"agentops", "Point d'arrêt"},
  reponse   = {"discret", "Réponse"},
  retenir   = {"mlops", "À retenir"},
  minilab   = {"devops", "Mini-lab"},
  panne     = {"aiops", "Cassons-le"},
  incident  = {"aiops", "Incident à diagnostiquer"},
  cas       = {"llmops", "Étude de cas"},
  indice    = {"discret", "Indice"},
}
local LANGAGES = {py="python", c="c", h="c", cpp="cpp", hpp="cpp", go="go", rs="rust", js="javascript",
  mjs="javascript", ts="typescript", java="java", sh="bash", yml="yaml", yaml="yaml", json="json",
  toml="toml", sql="sql", rego="default", md="markdown"}

local function tex(texte) return pandoc.RawInline("latex", texte) end
local function echapper(texte)
  return (texte:gsub("[\\{}%$&#_%%~^]", function(c)
    if c == "\\" then return "\\textbackslash{}" end
    if c == "~" or c == "^" then return "\\" .. c .. "{}" end
    return "\\" .. c
  end))
end

function CodeBlock(bloc)
  local chemin = bloc.attributes.include
  if not chemin then return nil end
  local fichier = io.open(chemin, "r")
  if not fichier then error("code inclus introuvable : " .. chemin) end
  local premiere, derniere = 1, math.huge
  if bloc.attributes.lignes then
    premiere, derniere = bloc.attributes.lignes:match("^(%d+)%-(%d+)$")
    if not premiere then error("attribut « lignes » invalide pour " .. chemin) end
    premiere, derniere = tonumber(premiere), tonumber(derniere)
  end
  local lignes, numero, marge = {}, 0, math.huge
  for ligne in fichier:lines() do
    numero = numero + 1
    if numero >= premiere and numero <= derniere then
      lignes[#lignes + 1] = ligne
      if ligne:match("%S") then marge = math.min(marge, #ligne:match("^ *")) end
    end
  end
  fichier:close()
  if #lignes == 0 or (derniere ~= math.huge and numero < derniere) then
    error("lignes demandées absentes de " .. chemin)
  end
  for i, ligne in ipairs(lignes) do lignes[i] = ligne:sub(marge + 1) end
  local langage = bloc.classes[1] or LANGAGES[chemin:match("%.(%w+)$") or ""] or "default"
  local legende = chemin .. (derniere ~= math.huge and (", lignes " .. premiere .. " à " .. derniere) or "")
  return {pandoc.CodeBlock(table.concat(lignes, "\n"), {class = langage}),
          pandoc.RawBlock("latex", "\\cheminsource{" .. echapper(legende) .. "}")}
end

function Div(div)
  for _, classe in ipairs(div.classes) do
    local modele = ENCADRES[classe]
    if modele then
      local titre = echapper(modele[2] .. (div.attributes.titre and (" : " .. div.attributes.titre) or ""))
      local blocs = pandoc.List({pandoc.RawBlock("latex",
        "\\begin{encadre}{" .. modele[1] .. "}{" .. titre .. "}")})
      blocs:extend(div.content)
      blocs:insert(pandoc.RawBlock("latex", "\\end{encadre}"))
      return blocs
    end
  end
end

function Image(image)
  local nom = image.src:match("([^/]+)$")
  if nom:match("%.puml$") or nom:match("%.mmd$") or nom:match("%.dot$") then
    image.src = os.getenv("DOSSIER_DIAGRAMMES") .. nom .. ".pdf"
  else
    image.src = os.getenv("DOSSIER_SOURCE") .. image.src
  end
  return image
end

-- Typographie française : espace insécable avant « : ; ? ! » et à l'intérieur des guillemets.
function Inlines(elements)
  for i = 2, #elements do
    if elements[i - 1].t == "Space" or elements[i - 1].t == "SoftBreak" then
      local suivant, precedent = elements[i], elements[i - 2]
      if (suivant.t == "Str" and (suivant.text:match("^[:;?!]") or suivant.text:match("^»")))
        or (precedent and precedent.t == "Str" and precedent.text:match("«$")) then
        elements[i - 1] = pandoc.Str("\u{a0}")
      end
    end
  end
  return elements
end

-- Une image seule dans une slide est centrée.
function Para(paragraphe)
  if FORMAT:match("beamer") and #paragraphe.content == 1 and paragraphe.content[1].t == "Image" then
    return {pandoc.RawBlock("latex", "\\begin{center}"), pandoc.Plain(paragraphe.content),
            pandoc.RawBlock("latex", "\\end{center}")}
  end
end

function Link(lien)
  -- [](#fig:x) devient « figure n ».
  if #lien.content == 0 then
    local genre, cible = lien.target:match("^#(%a+):(.+)$")
    local noms = {fig = "figure", tbl = "tableau"}
    if noms[genre] then return tex(noms[genre] .. "~\\ref{" .. genre .. ":" .. cible .. "}") end
  end
end

function Table(tableau)
  -- « : Légende {#tbl:x} » : l'étiquette devient un \label dans la légende.
  local legende = tableau.caption.long[1]
  if not legende or not legende.content then return nil end
  local dernier = legende.content[#legende.content]
  local etiquette = dernier and dernier.t == "Str" and dernier.text:match("^{#(tbl:[%w%-]+)}$")
  if etiquette then
    legende.content:remove()
    legende.content[#legende.content] = tex("\\label{" .. etiquette .. "}")
    return tableau
  end
end
