import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.time.Duration;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;

/** Un agent borné, sans framework : une machine à états, un journal, et une fin que le programme vérifie. */
public final class Agent {
    private static final ObjectMapper JSON = new ObjectMapper();
    private static final HttpClient CLIENT = HttpClient.newHttpClient();
    private static final int REPETITIONS = 3;
    private static final int ERREURS = 3;
    private static final int REFUS = 2;

    /** La mission s'arrête. L'état dit pourquoi : budget, boucle, echec ou erreur. */
    private static final class Arret extends Exception {
        final String etat;

        Arret(String etat, String raison) {
            super(raison);
            this.etat = etat;
        }
    }

    /** Un record compare ses champs : deux appels identiques donnent la même clé. */
    private record Cle(String nom, String arguments, String resultat, int moment) { }

    private record Resultat(String contenu, boolean reussi) { }

    private final JsonNode regles; // Consignes et schémas, communs aux sept langages.
    private final String tache;
    private final String mode;
    private final JsonNode budget;
    private final long debut = System.nanoTime();
    private int tours;
    private long jetons;
    private int refus;
    private ArrayNode plan = JSON.createArrayNode();
    private final ArrayNode journal = JSON.createArrayNode();
    private final ArrayNode messages = JSON.createArrayNode();
    private final List<ObjectNode> contrats = new ArrayList<>();
    private final Set<String> effets = new HashSet<>();
    private final Map<Cle, Integer> vus = new HashMap<>();
    private int changements; // Réparations réussies depuis le début.
    private final Set<String> aVerifier = new TreeSet<>(); // Services touchés, pas encore relus en marche.

    private Agent(JsonNode regles, JsonNode demande) {
        this.regles = regles;
        tache = demande.path("tache").asText();
        mode = demande.path("mode").asText("react");
        budget = demande.path("budget");
        messages.addObject().put("role", "system").put("content", regles.path("consigne").asText());
        messages.addObject().put("role", "user").put("content", tache);
    }

    private static String variable(String nom, String defaut) {
        String valeur = System.getenv(nom);
        return valeur == null || valeur.isEmpty() ? defaut : valeur;
    }

    private static JsonNode envoyer(String adresse, JsonNode corps) throws IOException, InterruptedException {
        var requete = HttpRequest.newBuilder(URI.create(adresse)).timeout(Duration.ofMinutes(2)).header("Content-Type", "application/json");
        if (corps != null) {
            requete.POST(HttpRequest.BodyPublishers.ofString(corps.toString()));
        }
        String cle = variable("LLM_API_KEY", "");
        if (!cle.isEmpty() && adresse.startsWith(variable("LLM_BASE_URL", ""))) {
            requete.header("Authorization", "Bearer " + cle);
        }
        var recue = CLIENT.send(requete.build(), HttpResponse.BodyHandlers.ofString());
        if (recue.statusCode() != 200) {
            throw new IOException("HTTP " + recue.statusCode());
        }
        return JSON.readTree(recue.body());
    }

    private ObjectNode noter(String etat) {
        return journal.addObject().put("tour", tours).put("etat", etat);
    }

    // ---- Le modèle, et le budget contrôlé avant chaque appel ----

    private JsonNode appeler(JsonNode discussion, String option, JsonNode valeur) throws IOException, InterruptedException, Arret {
        if (tours >= budget.path("tours").asInt(12)) {
            throw new Arret("budget", tours + " tours");
        }
        if (jetons >= budget.path("jetons").asLong(40_000)) {
            throw new Arret("budget", jetons + " jetons");
        }
        if (System.nanoTime() - debut >= budget.path("secondes").asLong(120) * 1_000_000_000L) {
            throw new Arret("budget", "durée dépassée");
        }
        tours++;
        ObjectNode corps = JSON.createObjectNode().put("model", variable("LLM_MODEL", "faux-llm-1")).put("temperature", 0).put("max_tokens", 700);
        corps.set("messages", discussion);
        corps.set(option, valeur);
        JsonNode reponse = envoyer(variable("LLM_BASE_URL", "") + "/chat/completions", corps);
        jetons += reponse.path("usage").path("total_tokens").asLong();
        JsonNode choix = reponse.path("choices").path(0);
        String raison = choix.path("finish_reason").asText();
        if (!List.of("stop", "tool_calls").contains(raison) || !choix.path("message").isObject()) {
            throw new Arret("erreur", "réponse incomplète (" + raison + ")");
        }
        return choix.get("message");
    }

    private JsonNode structurer(String consigne, String texte, String schema) throws IOException, InterruptedException, Arret {
        ArrayNode discussion = JSON.createArrayNode();
        discussion.addObject().put("role", "system").put("content", regles.path(consigne).asText());
        discussion.addObject().put("role", "user").put("content", texte);
        ObjectNode format = JSON.createObjectNode().put("type", "json_schema");
        format.putObject("json_schema").put("name", "reponse").put("strict", true).set("schema", regles.path(schema));
        return JSON.readTree(appeler(discussion, "response_format", format).path("content").asText());
    }

    // ---- Les états ----

    private void planifier() throws IOException, InterruptedException, Arret {
        var outils = new StringBuilder();
        for (JsonNode c : contrats) {
            outils.append("- ").append(c.path("function").path("name").asText()).append(" : ")
                    .append(c.path("function").path("description").asText()).append('\n');
        }
        JsonNode recu = structurer("plan", "Outils :\n" + outils + "\nMission : " + tache, "schema_plan").path("etapes");
        if (!(recu instanceof ArrayNode etapes)) {
            throw new Arret("erreur", "plan illisible");
        }
        plan = etapes;
        noter("planifier").put("etapes", plan.size());
        var texte = new StringBuilder(tache).append("\n\nPlan proposé, à adapter selon ce que tu constates :");
        for (int i = 0; i < plan.size(); i++) {
            texte.append('\n').append(i + 1).append(". ").append(plan.get(i).asText());
        }
        ((ObjectNode) messages.get(1)).put("content", texte.toString());
    }

    private static ObjectNode erreur(String erreur, String conseil) {
        return JSON.createObjectNode().put("erreur", erreur).put("conseil", conseil).put("invalide", true);
    }

    private Resultat agir(JsonNode appel) throws IOException, InterruptedException, Arret {
        String nom = appel.path("function").path("name").asText();
        String texte = appel.path("function").path("arguments").asText();
        JsonNode arguments = JSON.createObjectNode();
        JsonNode resultat;
        if (contrats.stream().noneMatch(c -> c.path("function").path("name").asText().equals(nom))) {
            resultat = erreur("outil inconnu", "Utilisez un outil de la liste.");
        } else {
            try {
                arguments = JSON.readTree(texte);
                resultat = null;
            } catch (JsonProcessingException e) {
                resultat = erreur("les arguments ne sont pas du JSON", "Envoyez un objet.");
            }
            if (resultat == null) { // Hors du « try » : une panne du service n'est pas une faute du modèle.
                resultat = envoyer(variable("OUTILS_URL", "") + "/outils/" + nom, arguments);
            }
        }
        boolean reussi = !resultat.has("erreur");
        noter("agir").put("outil", nom).put("statut", reussi ? "ok" : "erreur").set("arguments", arguments);
        String service = arguments.path("service").asText();
        boolean effet = effets.contains(nom);
        if (effet) {
            if (!resultat.path("invalide").asBoolean()) { // Un appel refusé n'a rien touché.
                aVerifier.add(service);
            }
            changements += reussi ? 1 : 0;
        } else if (nom.equals("lire_etat") && resultat.path("resultat").path("etat").asText().equals("en marche")) {
            aVerifier.remove(service);
        }
        String contenu = resultat.toString();
        // Une lecture refaite après une réparation n'est pas une répétition : le monde a changé.
        if (vus.merge(new Cle(nom, texte, contenu, effet ? 0 : changements), 1, Integer::sum) == REPETITIONS) {
            throw new Arret("boucle", nom + " répété " + REPETITIONS + " fois, avec le même résultat");
        }
        return new Resultat(contenu, reussi);
    }

    /** Le modèle dit avoir fini. Ce contrôle ne lui demande pas son avis : il relit le journal. */
    private String verifier(JsonNode fin) {
        String issue = fin.path("issue").asText();
        if (!List.of("resolu", "impossible", "information").contains(issue) || fin.path("compte_rendu").asText().isEmpty()) {
            return "issue ou compte_rendu manquant";
        }
        if (issue.equals("resolu") && !aVerifier.isEmpty()) {
            return "rien ne prouve que " + String.join(", ", aVerifier)
                    + " fonctionne : appelle lire_etat, puis répare ou termine avec « impossible »";
        }
        return "";
    }

    private String critiquer(JsonNode fin) throws IOException, InterruptedException, Arret {
        var lignes = new StringBuilder();
        journal.forEach(l -> lignes.append(l).append('\n'));
        JsonNode avis = structurer("critique", "Demande : " + tache + "\n\nJournal :\n" + lignes + "\nCompte rendu : " + fin, "schema_critique");
        boolean accepte = avis.path("accepte").asBoolean();
        noter("critiquer").put("statut", accepte ? "accepte" : "refuse");
        String manque = avis.path("manque").asText();
        return accepte ? "" : manque.isEmpty() ? "travail refusé par la relecture" : manque;
    }

    private void refuser(String raison) throws Arret {
        noter("refuser").put("raison", raison);
        if (++refus > REFUS) {
            throw new Arret("echec", "fin refusée : " + raison);
        }
    }

    // ---- La boucle ----

    private JsonNode conduire() throws IOException, InterruptedException, Arret {
        ArrayNode outils = JSON.createArrayNode();
        for (JsonNode recu : envoyer(variable("OUTILS_URL", "") + "/outils", null)) {
            var contrat = (ObjectNode) recu;
            JsonNode effet = contrat.remove("effet");
            if (effet != null && effet.asBoolean()) {
                effets.add(contrat.path("function").path("name").asText());
            }
            contrats.add(contrat);
            outils.add(contrat);
        }
        outils.add(regles.path("terminer"));
        if (mode.equals("plan")) {
            planifier();
        }
        int erreurs = 0;
        boolean relu = !mode.equals("critique");
        while (true) {
            JsonNode message = appeler(messages, "tools", outils);
            messages.add(message);
            JsonNode appels = message.path("tool_calls");
            if (appels.isEmpty()) { // Du texte sans outil : ce n'est pas une fin.
                refuser("aucun outil appelé");
                messages.addObject().put("role", "user").put("content", "Continue avec un outil, ou appelle « terminer ».");
            }
            for (JsonNode appel : appels) {
                String contenu;
                if (!appel.path("function").path("name").asText().equals("terminer")) {
                    Resultat r = agir(appel);
                    contenu = r.contenu();
                    erreurs = r.reussi() ? 0 : erreurs + 1;
                    if (erreurs == ERREURS) {
                        throw new Arret("echec", ERREURS + " erreurs d'outil de suite");
                    }
                } else {
                    JsonNode fin = lireFin(appel);
                    String manque = verifier(fin);
                    if (manque.isEmpty() && !relu) {
                        relu = true;
                        manque = critiquer(fin);
                    }
                    if (manque.isEmpty()) {
                        noter("terminer").put("statut", fin.path("issue").asText());
                        return fin;
                    }
                    refuser(manque);
                    contenu = erreur("mission non terminée", manque).toString();
                }
                messages.addObject().put("role", "tool").put("tool_call_id", appel.path("id").asText()).put("content", contenu);
            }
        }
    }

    private static JsonNode lireFin(JsonNode appel) {
        try {
            return JSON.readTree(appel.path("function").path("arguments").asText());
        } catch (JsonProcessingException e) {
            return JSON.createObjectNode(); // Vide, donc refusée par verifier.
        }
    }

    private ObjectNode rendre() throws InterruptedException {
        ObjectNode sortie = JSON.createObjectNode();
        try {
            JsonNode fin = conduire();
            sortie.put("etat", fin.path("issue").asText()).put("reponse", fin.path("compte_rendu").asText());
        } catch (Arret arret) {
            sortie.put("etat", arret.etat).put("reponse", arret.getMessage());
        } catch (IOException e) {
            sortie.put("etat", "erreur").put("reponse", String.valueOf(e.getMessage()));
        }
        sortie.put("tours", tours).put("jetons", jetons).set("plan", plan);
        sortie.set("journal", journal);
        return sortie;
    }

    public static void main(String[] arguments) throws IOException, InterruptedException {
        JsonNode regles = JSON.readTree(Path.of(arguments[0]).toFile());
        var sortie = new PrintStream(System.out, true, StandardCharsets.UTF_8);
        var entree = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        for (String ligne = entree.readLine(); ligne != null; ligne = entree.readLine()) {
            sortie.println(new Agent(regles, JSON.readTree(ligne)).rendre());
        }
    }
}
