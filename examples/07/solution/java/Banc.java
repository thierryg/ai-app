import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.io.IOException;
import java.io.PrintStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Duration;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Banc d'essai de prompts : évaluer une version sur des cas, comparer deux versions, décider. */
public final class Banc {
    private static final ObjectMapper JSON = new ObjectMapper();
    private static final Pattern VARIABLE = Pattern.compile("\\{\\{(\\w+)\\}\\}");
    private static final Pattern BALISE = Pattern.compile("<(/?message>)", Pattern.CASE_INSENSITIVE);
    private static final Pattern BORDS = Pattern.compile("^[.*\"'`«»\\s]+|[.*\"'`«»\\s]+$");
    private static final HttpClient HTTP = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();

    /** La demande est incorrecte : rien ne doit partir vers le modèle. */
    private static final class Usage extends Exception {
        Usage(String message) {
            super(message);
        }
    }

    private record Exemple(String id, String entree, String attendu) {}

    private record Resultat(ObjectNode ligne, int jetons) {}

    private record Prompt(String consigne, List<String> etiquettes, List<Exemple> exemples, String empreinte) {
        static Prompt charger(Path dossier) throws IOException, Usage {
            MessageDigest hache;
            try {
                hache = MessageDigest.getInstance("SHA-256");
            } catch (NoSuchAlgorithmException impossible) {
                throw new IllegalStateException(impossible); // SHA-256 est exigé de toute machine Java.
            }
            for (String nom : List.of("consigne.md", "exemples.jsonl", "etiquettes.txt")) {
                Path fichier = dossier.resolve(nom);
                if (Files.exists(fichier)) {
                    byte[] octets = Files.readAllBytes(fichier);
                    hache.update((nom + "\n" + octets.length + "\n").getBytes(StandardCharsets.UTF_8));
                    hache.update(octets);
                }
            }
            List<String> etiquettes = List.of(Files.readString(dossier.resolve("etiquettes.txt")).strip().split("\\s+"));
            Matcher trouve = VARIABLE.matcher(Files.readString(dossier.resolve("consigne.md")));
            var consigne = new StringBuilder();
            while (trouve.find()) {
                if (!trouve.group(1).equals("etiquettes")) {
                    throw new Usage("variable inconnue dans la consigne : " + trouve.group(1));
                }
                // quoteReplacement : sinon, « $ » et « \ » auraient un sens spécial dans le texte inséré.
                trouve.appendReplacement(consigne, Matcher.quoteReplacement(String.join(", ", etiquettes)));
            }
            trouve.appendTail(consigne);
            Path exemples = dossier.resolve("exemples.jsonl");
            return new Prompt(consigne.toString().strip(), etiquettes,
                    Files.exists(exemples) ? lireJsonl(exemples) : List.of(),
                    HexFormat.of().formatHex(hache.digest()).substring(0, 12));
        }

        List<Map<String, String>> messages(String entree) {
            var liste = new ArrayList<Map<String, String>>();
            liste.add(Map.of("role", "system", "content", consigne));
            for (Exemple e : exemples) {
                liste.add(Map.of("role", "user", "content", encadrer(e.entree())));
                liste.add(Map.of("role", "assistant", "content", e.attendu()));
            }
            liste.add(Map.of("role", "user", "content", encadrer(entree)));
            return liste;
        }

        /** Ramène la réponse à une étiquette connue, ou null. */
        String interpreter(String texte) {
            String mot = BORDS.matcher(texte).replaceAll("").toLowerCase(java.util.Locale.ROOT);
            var sans = new StringBuilder();
            for (char c : mot.toCharArray()) {
                int rang = "éèêàùûôîç".indexOf(c);
                sans.append(rang < 0 ? c : "eeeauuoic".charAt(rang));
            }
            return etiquettes.contains(sans.toString()) ? sans.toString() : null;
        }
    }

    /** Entoure les données de balises qu'elles ne peuvent pas refermer elles-mêmes. */
    private static String encadrer(String donnees) {
        return "<message>\n" + BALISE.matcher(donnees).replaceAll("&lt;$1") + "\n</message>";
    }

    private static List<Exemple> lireJsonl(Path chemin) throws IOException {
        var cas = new ArrayList<Exemple>();
        for (String ligne : Files.readAllLines(chemin)) {
            if (!ligne.isBlank()) {
                JsonNode n = JSON.readTree(ligne);
                cas.add(new Exemple(n.path("id").asText(), n.required("entree").asText(), n.required("attendu").asText()));
            }
        }
        return cas;
    }

    private static String ou(String nom, String defaut) {
        String valeur = System.getenv(nom);
        return valeur == null || valeur.isEmpty() ? defaut : valeur;
    }

    private static Resultat traiter(Prompt prompt, Exemple cas) throws IOException, InterruptedException {
        byte[] corps = JSON.writeValueAsBytes(Map.of("model", ou("LLM_MODEL", "faux-llm-1"),
                "messages", prompt.messages(cas.entree()), "temperature", 0, "max_completion_tokens", 16));
        var requete = HttpRequest.newBuilder(URI.create(ou("LLM_BASE_URL", "") + "/chat/completions"))
                .timeout(Duration.ofSeconds(60)).header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofByteArray(corps));
        if (!ou("LLM_API_KEY", "").isEmpty()) {
            requete.header("Authorization", "Bearer " + ou("LLM_API_KEY", ""));
        }
        int essais = Integer.parseInt(ou("ESSAIS", "3"));
        long attente = Long.parseLong(ou("ATTENTE_MS", "500"));
        for (int essai = 1; ; essai++) {
            IOException panne;
            try {
                var recue = HTTP.send(requete.build(), HttpResponse.BodyHandlers.ofByteArray());
                int code = recue.statusCode();
                if (code == 200) {
                    JsonNode recu = JSON.readTree(recue.body());
                    String obtenu = prompt.interpreter(recu.required("choices").required(0).required("message")
                            .path("content").asText(""));
                    return new Resultat(JSON.createObjectNode().put("id", cas.id()).put("attendu", cas.attendu())
                            .put("obtenu", obtenu).put("juste", cas.attendu().equals(obtenu)),
                            recu.required("usage").required("total_tokens").asInt());
                }
                panne = new IOException("HTTP " + code);
                if (code != 429 && code < 500) {
                    throw new IllegalStateException(panne);
                }
            } catch (IOException erreur) {
                panne = erreur;
            }
            if (essai == essais) {
                throw panne;
            }
            Thread.sleep(attente << (essai - 1));
        }
    }

    private static ObjectNode evaluer(Prompt prompt, List<Exemple> cas) throws InterruptedException, ExecutionException {
        var taches = cas.stream().map(c -> (Callable<Resultat>) () -> traiter(prompt, c)).toList();
        var lignes = JSON.createArrayNode();
        int reussis = 0;
        int horsFormat = 0;
        int jetons = 0;
        try (var groupe = Executors.newFixedThreadPool(Integer.parseInt(ou("PARALLELE", "4")))) {
            for (Future<Resultat> futur : groupe.invokeAll(taches)) { // invokeAll garde l'ordre des tâches.
                Resultat r = futur.get(); // Une seule panne interrompt tout : pas de rapport partiel.
                lignes.add(r.ligne());
                reussis += r.ligne().get("juste").asBoolean() ? 1 : 0;
                horsFormat += r.ligne().get("obtenu").isNull() ? 1 : 0;
                jetons += r.jetons();
            }
        }
        ObjectNode rapport = JSON.createObjectNode().put("version", prompt.empreinte()).put("reussis", reussis)
                .put("total", cas.size()).put("hors_format", horsFormat).put("jetons", jetons);
        rapport.set("cas", lignes);
        return rapport;
    }

    /** Test des signes. Les logarithmes évitent le dépassement de C(n, k) quand n est grand. */
    private static double probabilite(int gagnes, int perdus) {
        int n = gagnes + perdus;
        double terme = -n * Math.log(2);
        double total = 0;
        for (int k = 0; k <= Math.min(gagnes, perdus); k++) {
            total += Math.exp(terme);
            terme += Math.log(n - k) - Math.log(k + 1);
        }
        return Math.min(1, 2 * total);
    }

    private static TreeMap<String, JsonNode> lireRapport(String chemin) throws IOException {
        var cas = new TreeMap<String, JsonNode>();
        for (JsonNode c : JSON.readTree(Path.of(chemin).toFile()).required("cas")) {
            cas.put(c.required("id").asText(), c);
        }
        return cas;
    }

    private static ObjectNode comparer(TreeMap<String, JsonNode> avant, TreeMap<String, JsonNode> apres, double seuil)
            throws Usage {
        if (avant.isEmpty() || !avant.keySet().equals(apres.keySet())) {
            throw new Usage("les deux rapports ne portent pas sur les mêmes cas");
        }
        var gagnes = JSON.createArrayNode();
        var perdus = JSON.createArrayNode();
        for (var paire : avant.entrySet()) {
            JsonNode a = paire.getValue();
            JsonNode b = apres.get(paire.getKey());
            if (!a.required("attendu").equals(b.required("attendu"))) {
                throw new Usage("les deux rapports ne portent pas sur les mêmes cas");
            }
            boolean etait = a.required("juste").asBoolean();
            boolean est = b.required("juste").asBoolean();
            if (est != etait) {
                (est ? gagnes : perdus).add(paire.getKey());
            }
        }
        double p = probabilite(gagnes.size(), perdus.size());
        String decision = perdus.size() > gagnes.size() ? "refuser"
                : gagnes.size() > perdus.size() && p <= seuil ? "accepter" : "indecis";
        ObjectNode r = JSON.createObjectNode();
        r.set("gagnes", gagnes);
        r.set("perdus", perdus);
        return r.put("p", Math.rint(p * 1e4) / 1e4).put("decision", decision);
    }

    private static int principal(String[] arguments, PrintStream sortie) throws Exception {
        String commande = arguments.length == 3 ? arguments[0] : "";
        if (commande.equals("evaluer") && !ou("LLM_BASE_URL", "").isEmpty()) {
            sortie.println(evaluer(Prompt.charger(Path.of(arguments[1])), lireJsonl(Path.of(arguments[2]))));
            return 0;
        }
        if (commande.equals("comparer")) {
            ObjectNode r = comparer(lireRapport(arguments[1]), lireRapport(arguments[2]),
                    Double.parseDouble(ou("SEUIL", "0.05")));
            sortie.println(r);
            return Map.of("accepter", 0, "refuser", 3, "indecis", 4).get(r.get("decision").asText());
        }
        throw new Usage("usage : LLM_BASE_URL=… banc evaluer DOSSIER cas.jsonl | banc comparer a.json b.json");
    }

    public static void main(String[] arguments) {
        var erreurs = new PrintStream(System.err, true, StandardCharsets.UTF_8);
        int code;
        try {
            code = principal(arguments, new PrintStream(System.out, true, StandardCharsets.UTF_8));
        } catch (ExecutionException panne) {
            erreurs.println("erreur : évaluation incomplète, " + panne.getCause().getMessage());
            code = 1;
        } catch (Usage | IOException | IllegalArgumentException demande) {
            erreurs.println("erreur : " + demande.getMessage());
            code = 2;
        } catch (Exception autre) {
            erreurs.println("erreur : " + autre);
            code = 1;
        }
        System.exit(code);
    }
}
