import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ThreadLocalRandom;

/** Client de discussion portable : flux, reprise prudente, sortie validée, deux formats d'API. */
public final class Client {
    // Sans FAIL_ON_TRAILING_TOKENS, Jackson accepterait « {…} Voilà. » en ignorant la fin.
    private static final ObjectMapper JSON =
            new ObjectMapper().enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);
    private static final PrintStream SORTIE = new PrintStream(System.out, true, StandardCharsets.UTF_8);
    private static final PrintStream ERREUR = new PrintStream(System.err, true, StandardCharsets.UTF_8);
    private static final String CONSIGNE = "Extrais l'incident décrit par le message. Champs : service, gravite "
            + "(basse, moyenne ou haute), hote et port. Mets null si le message ne donne pas l'information.";

    /** « definitif » interdit de réessayer. « minimum » : attente demandée par le serveur, en millisecondes. */
    private static final class Echec extends Exception {
        final boolean definitif;
        final long minimum;

        Echec(String message, boolean definitif, long minimum) {
            super(message);
            this.definitif = definitif;
            this.minimum = minimum;
        }
    }

    /** Ce que le programme connaît d'une réponse, quel que soit le fournisseur. */
    private static final class Reponse {
        final StringBuilder texte = new StringBuilder();
        String fin = "inconnue";
        int entree;
        int sortie;
        boolean terminee;
    }

    /** Cache les différences entre deux API. « sealed » : le compilateur connaît tous les cas. */
    private sealed interface Format permits Openai, Anthropic {
        String chemin();

        Map<String, String> entetes(String cle);

        ObjectNode corps(String modele, int maximum, String question, JsonNode schema);

        /** Met la réponse à jour et renvoie le nouveau morceau de texte. */
        String lire(String donnees, Reponse reponse) throws Echec, JsonProcessingException;
    }

    private record Openai() implements Format {
        private static final Map<String, String> FINS =
                Map.of("stop", "complet", "length", "longueur", "content_filter", "refus");

        public String chemin() {
            return "/chat/completions";
        }

        public Map<String, String> entetes(String cle) {
            return cle.isEmpty() ? Map.of() : Map.of("Authorization", "Bearer " + cle);
        }

        public ObjectNode corps(String modele, int maximum, String question, JsonNode schema) {
            var corps = JSON.createObjectNode().put("model", modele).put("max_completion_tokens", maximum)
                    .put("stream", true);
            corps.putObject("stream_options").put("include_usage", true);
            var messages = corps.putArray("messages");
            if (schema != null) {
                messages.addObject().put("role", "system").put("content", CONSIGNE);
                corps.putObject("response_format").put("type", "json_schema").putObject("json_schema")
                        .put("name", "sortie").put("strict", true).set("schema", schema);
            }
            messages.addObject().put("role", "user").put("content", question);
            var effort = variable("LLM_REASONING_EFFORT", "");
            return effort.isEmpty() ? corps : corps.put("reasoning_effort", effort);
        }

        public String lire(String donnees, Reponse reponse) throws Echec, JsonProcessingException {
            if (donnees.equals("[DONE]")) {
                reponse.terminee = true;
                return "";
            }
            var bloc = JSON.readTree(donnees);
            if (bloc.hasNonNull("error")) throw new Echec("erreur signalée dans le flux", false, 0);
            if (bloc.hasNonNull("usage")) {
                reponse.entree = bloc.at("/usage/prompt_tokens").asInt();
                reponse.sortie = bloc.at("/usage/completion_tokens").asInt();
            }
            var choix = bloc.at("/choices/0"); // Absent du bloc de consommation : « at » rend alors un nœud vide.
            var raison = choix.path("finish_reason").asText("");
            if (choix.hasNonNull("finish_reason") && !reponse.fin.equals("refus")) {
                reponse.fin = FINS.getOrDefault(raison, "inconnue");
            }
            if (!texte(choix.at("/delta/refusal")).isEmpty()) reponse.fin = "refus";
            return texte(choix.at("/delta/content"));
        }
    }

    private record Anthropic() implements Format {
        private static final Map<String, String> FINS = Map.of("end_turn", "complet",
                "stop_sequence", "complet", "max_tokens", "longueur", "refusal", "refus");

        public String chemin() {
            return "/messages";
        }

        public Map<String, String> entetes(String cle) {
            return cle.isEmpty() ? Map.of("anthropic-version", "2026-10-21")
                    : Map.of("anthropic-version", "2026-10-21", "x-api-key", cle);
        }

        public ObjectNode corps(String modele, int maximum, String question, JsonNode schema) {
            var corps = JSON.createObjectNode().put("model", modele).put("max_tokens", maximum).put("stream", true);
            corps.putArray("messages").addObject().put("role", "user").put("content", question);
            if (schema != null) {
                corps.put("system", CONSIGNE);
                corps.putObject("output_config").putObject("format").put("type", "json_schema").set("schema", schema);
            }
            return corps;
        }

        public String lire(String donnees, Reponse reponse) throws Echec, JsonProcessingException {
            var bloc = JSON.readTree(donnees);
            switch (bloc.path("type").asText()) {
                case "error" -> throw new Echec("erreur signalée dans le flux", false, 0);
                case "message_start" -> { // Les jetons relus dans le cache sont comptés à part.
                    var usage = bloc.at("/message/usage");
                    reponse.entree = usage.path("input_tokens").asInt()
                            + usage.path("cache_read_input_tokens").asInt()
                            + usage.path("cache_creation_input_tokens").asInt();
                }
                case "content_block_delta" -> {
                    return texte(bloc.at("/delta/text"));
                }
                case "message_delta" -> {
                    reponse.fin = FINS.getOrDefault(bloc.at("/delta/stop_reason").asText(), "inconnue");
                    reponse.sortie = bloc.at("/usage/output_tokens").asInt();
                }
                case "message_stop" -> reponse.terminee = true;
                default -> { } // « ping » et les types inconnus sont ignorés.
            }
            return "";
        }
    }

    private record Incident(String service, String gravite, String hote, Integer port) {
        /** Transforme le texte en incident. Le schéma du serveur ne suffit pas. */
        static Incident valider(String texte) throws JsonProcessingException {
            var objet = JSON.readTree(texte);
            if (!objet.isObject() || objet.size() != 4
                    || !Set.of("service", "gravite", "hote", "port").stream().allMatch(objet::has)) {
                throw new IllegalArgumentException("les quatre champs attendus, et eux seuls, doivent être présents");
            }
            JsonNode service = objet.get("service"), hote = objet.get("hote"), port = objet.get("port");
            if (!service.isTextual() || service.asText().isBlank()) {
                throw new IllegalArgumentException("service : texte non vide attendu");
            }
            if (!List.of("basse", "moyenne", "haute").contains(texte(objet.get("gravite")))) {
                throw new IllegalArgumentException("gravite : valeur inconnue");
            }
            if (!hote.isNull() && !hote.isTextual()) {
                throw new IllegalArgumentException("hote : texte ou null attendu");
            }
            if (!port.isNull() && !(port.isInt() && port.asInt() >= 1 && port.asInt() <= 65535)) {
                throw new IllegalArgumentException("port : entier de 1 à 65535 ou null attendu");
            }
            return new Incident(service.asText(), objet.get("gravite").asText(),
                    hote.isNull() ? null : hote.asText(), port.isNull() ? null : port.asInt());
        }
    }

    /** Le texte d'un nœud, ou une chaîne vide s'il est absent, nul ou d'un autre type. */
    private static String texte(JsonNode noeud) {
        return noeud.isTextual() ? noeud.asText() : "";
    }

    private static String variable(String nom, String defaut) {
        var valeur = System.getenv(nom);
        return valeur == null || valeur.isEmpty() ? defaut : valeur;
    }

    private static int reglage(String nom, int defaut) {
        return Integer.parseInt(variable(nom, String.valueOf(defaut)));
    }

    /** Un seul essai. Remplit « reponse » au fil du flux. */
    private static void essayer(HttpClient http, Format format, byte[] corps, boolean afficher, Reponse reponse)
            throws Echec, InterruptedException {
        var delai = Duration.ofSeconds(reglage("DELAI_S", 120));
        var requete = HttpRequest.newBuilder(URI.create(System.getenv("LLM_BASE_URL") + format.chemin()))
                .timeout(delai).header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofByteArray(corps));
        format.entetes(variable("LLM_API_KEY", "")).forEach(requete::header);
        Thread gardien = null;
        try {
            var recue = http.send(requete.build(), HttpResponse.BodyHandlers.ofInputStream());
            InputStream flux = recue.body();
            // « timeout » ne couvre que les en-têtes : un gardien ferme le flux s'il dure trop.
            gardien = Thread.startVirtualThread(() -> {
                try {
                    Thread.sleep(delai);
                    flux.close();
                } catch (InterruptedException | IOException fini) {
                    // Le flux s'est terminé à temps.
                }
            });
            try (var lecteur = new BufferedReader(new InputStreamReader(flux, StandardCharsets.UTF_8))) {
                int code = recue.statusCode();
                if (code != 200) {
                    var attente = recue.headers().firstValue("Retry-After").filter(v -> v.matches("\\d{1,6}"));
                    boolean interdit = recue.headers().firstValue("x-should-retry").orElse("").equals("false");
                    throw new Echec("HTTP " + code, interdit || (code != 429 && code < 500),
                            attente.map(Long::parseLong).orElse(0L) * 1000);
                }
                lireFlux(lecteur, format, afficher, reponse);
            }
            if (!reponse.terminee) throw new Echec("flux interrompu", false, 0);
        } catch (IOException erreur) {
            throw new Echec("flux illisible ou coupé (" + erreur.getClass().getSimpleName() + ")", false, 0);
        } finally {
            if (gardien != null) gardien.interrupt();
        }
    }

    /** Assemble les événements SSE : une ligne vide termine chacun, le reste incomplet est jeté. */
    private static void lireFlux(BufferedReader lecteur, Format format, boolean afficher, Reponse reponse)
            throws IOException, Echec {
        StringBuilder donnees = null;
        for (String ligne; !reponse.terminee && (ligne = lecteur.readLine()) != null; ) {
            if (ligne.startsWith("data:")) {
                donnees = donnees == null ? new StringBuilder() : donnees.append('\n');
                donnees.append(ligne, ligne.startsWith("data: ") ? 6 : 5, ligne.length());
            } else if (ligne.isEmpty() && donnees != null) {
                var morceau = format.lire(donnees.toString(), reponse);
                reponse.texte.append(morceau);
                if (afficher && !morceau.isEmpty()) {
                    SORTIE.print(morceau);
                    SORTIE.flush();
                }
                donnees = null;
            }
        }
    }

    private static int principal(String[] args) throws IOException, InterruptedException {
        Format format = switch (variable("LLM_API", "openai")) {
            case "openai" -> new Openai();
            case "anthropic" -> new Anthropic();
            default -> null;
        };
        boolean extraire = args.length == 2 && args[0].equals("extraire");
        boolean discuter = args.length == 1 && args[0].equals("discuter");
        if (!(extraire || discuter) || format == null || variable("LLM_BASE_URL", "").isEmpty()) {
            ERREUR.println("erreur : usage : LLM_BASE_URL=… client discuter | extraire schema.json");
            return 2;
        }
        var schema = extraire ? JSON.readTree(Files.readString(Path.of(args[1]))) : null;
        var question = new String(System.in.readAllBytes(), StandardCharsets.UTF_8).strip();
        var corps = JSON.writeValueAsBytes(format.corps(variable("LLM_MODEL", "faux-llm-1"),
                reglage("LLM_MAX_JETONS", 4096), question, schema));
        // HTTP/1.1 explicite : sinon, Java propose HTTP/2 et certains serveurs locaux s'y perdent.
        var http = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();
        int essais = reglage("ESSAIS", 3);
        Reponse reponse;
        for (int essai = 1; ; essai++) {
            reponse = new Reponse();
            try {
                essayer(http, format, corps, discuter, reponse);
                break;
            } catch (Echec echec) {
                if (discuter && !reponse.texte.isEmpty()) { // Un texte déjà lu par quelqu'un ne se rejoue pas.
                    ERREUR.println("\nerreur : réponse interrompue, " + echec.getMessage());
                    return 3;
                }
                if (echec.definitif || essai >= essais) {
                    ERREUR.println("erreur : " + echec.getMessage());
                    return 1;
                }
                double plein = reglage("ATTENTE_MS", 500) * Math.pow(2, essai - 1);
                Thread.sleep(Math.max(echec.minimum,
                        (long) (plein * ThreadLocalRandom.current().nextDouble(0.5, 1))));
            }
        }
        ERREUR.printf("fin=%s entree=%d sortie=%d%n", reponse.fin, reponse.entree, reponse.sortie);
        if (discuter) {
            SORTIE.println();
            return reponse.fin.equals("refus") ? 4 : 0;
        }
        if (!reponse.fin.equals("complet")) {
            ERREUR.println("erreur : réponse incomplète ou refusée");
            return 4;
        }
        try {
            SORTIE.println(JSON.writeValueAsString(Incident.valider(reponse.texte.toString())));
        } catch (JsonProcessingException | IllegalArgumentException erreur) {
            ERREUR.println("erreur : sortie invalide, " + erreur.getMessage().lines().findFirst().orElse(""));
            return 4;
        }
        return 0;
    }

    public static void main(String[] args) throws Exception {
        System.exit(principal(args));
    }
}
