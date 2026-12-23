import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.io.PrintStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Pose une question à un modèle par l'API « Chat Completions » et affiche la réponse. */
public final class Client {
    private static final int USAGE = 2, RESEAU = 3, HTTP = 4, REPONSE = 5;
    private static final ObjectMapper JSON = new ObjectMapper();

    private static final class Echec extends Exception {
        final int code;

        Echec(int code, String message) {
            super(message);
            this.code = code;
        }
    }

    private record Reponse(String texte, int entree, int sortie) {}

    private static Reponse demander(String base, String modele, String cle, String question)
            throws Echec, InterruptedException, JsonProcessingException {
        var requeteJson = new HashMap<String, Object>(Map.of(
                "model", modele,
                "messages", List.of(Map.of("role", "user", "content", question))));
        var effort = System.getenv("LLM_REASONING_EFFORT");
        if (effort != null && !effort.isEmpty()) requeteJson.put("reasoning_effort", effort);
        var corps = JSON.writeValueAsString(requeteJson);
        HttpResponse<String> reponse;
        // HttpClient se ferme depuis Java 21 : try-with-resources libère ses threads.
        try (var client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1)
                .connectTimeout(Duration.ofSeconds(10)).build()) {
            var requete = HttpRequest.newBuilder(URI.create(base + "/chat/completions"))
                    .timeout(Duration.ofSeconds(30))
                    .header("Content-Type", "application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(corps));
            if (cle != null && !cle.isEmpty()) requete.header("Authorization", "Bearer " + cle);
            reponse = client.send(requete.build(), HttpResponse.BodyHandlers.ofString());
        } catch (IOException | IllegalArgumentException erreur) {
            throw new Echec(RESEAU, "serveur injoignable : " + erreur);
        }
        if (reponse.statusCode() != 200) {
            throw new Echec(HTTP, "le serveur a répondu HTTP " + reponse.statusCode());
        }
        try {
            // at() renvoie un nœud « manquant » au lieu de null : pas de NullPointerException.
            JsonNode objet = JSON.readTree(reponse.body());
            JsonNode texte = objet.at("/choices/0/message/content");
            JsonNode usage = objet.at("/usage");
            if (texte.isTextual() && usage.isObject()) {
                return new Reponse(texte.asText(), usage.path("prompt_tokens").asInt(),
                        usage.path("completion_tokens").asInt());
            }
        } catch (JsonProcessingException erreur) {
            // Même traitement que pour un champ absent.
        }
        throw new Echec(REPONSE, "réponse inattendue du serveur");
    }

    public static void main(String[] args) throws Exception {
        // Sorties en UTF-8, quelle que soit la configuration du terminal.
        var sortie = new PrintStream(System.out, true, StandardCharsets.UTF_8);
        var erreurs = new PrintStream(System.err, true, StandardCharsets.UTF_8);
        try {
            var base = System.getenv("LLM_BASE_URL");
            if (args.length != 1 || base == null || base.isEmpty()) {
                throw new Echec(USAGE, "usage : LLM_BASE_URL=http://hôte/v1 client \"question\"");
            }
            var modele = System.getenv().getOrDefault("LLM_MODEL", "faux-llm-1");
            var reponse = demander(base, modele, System.getenv("LLM_API_KEY"), args[0]);
            sortie.println(reponse.texte());
            erreurs.printf("jetons : %d en entrée, %d en sortie%n", reponse.entree(), reponse.sortie());
        } catch (Echec echec) {
            erreurs.println("erreur : " + echec.getMessage());
            System.exit(echec.code);
        }
    }
}
