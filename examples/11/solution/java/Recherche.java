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
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.text.Normalizer;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import java.util.function.IntPredicate;
import java.util.regex.MatchResult;
import java.util.regex.Pattern;

/** Moteur de recherche hybride : exacte par le sens, BM25 par les mots, fusion RRF, et Qdrant pour passer à l'échelle. */
public final class Recherche {
    static final double K1 = 1.2, B = 0.75;
    static final int RRF = 60, PROFONDEUR = 20;
    static final ObjectMapper JSON = new ObjectMapper();
    static final Pattern MOT = Pattern.compile("[a-z0-9]+");

    static final class Erreur extends Exception {
        Erreur(String nom) { super(nom); }
    }

    record Note(int fragment, double score) {}

    /** Minuscules, sans accents, suites de lettres et de chiffres. La même fonction pour le corpus et la question. */
    static List<String> mots(String texte) {
        String plat = Normalizer.normalize(texte.toLowerCase(Locale.ROOT).replace("œ", "oe").replace("æ", "ae"), Normalizer.Form.NFD)
            .replaceAll("\\p{M}", "");
        return MOT.matcher(plat).results().map(MatchResult::group).toList();
    }

    static double[] normaliser(double[] vecteur) throws Erreur {
        double somme = 0;
        for (double x : vecteur) somme += x * x;
        double longueur = Math.sqrt(somme);
        if (longueur == 0 || !Double.isFinite(longueur)) throw new Erreur("vecteur");
        double[] resultat = new double[vecteur.length];
        for (int i = 0; i < vecteur.length; i++) resultat[i] = vecteur[i] / longueur;
        return resultat;
    }

    final List<JsonNode> fragments = new ArrayList<>();
    final List<double[]> vecteurs = new ArrayList<>();
    final Map<String, Map<Integer, Integer>> index = new HashMap<>(); // mot : fragment : occurrences
    final double[] normes;
    final int dimension;

    Recherche(Path dossier) throws IOException, Erreur {
        for (String ligne : Files.readAllLines(dossier.resolve("corpus.jsonl"))) fragments.add(JSON.readTree(ligne));
        byte[] octets = Files.readAllBytes(dossier.resolve("corpus.f32"));
        // Java lit en gros-boutiste par défaut : sans cette précision, tous les nombres seraient faux.
        ByteBuffer nombres = ByteBuffer.wrap(octets).order(ByteOrder.LITTLE_ENDIAN);
        dimension = octets.length / 4 / fragments.size();
        double[] tailles = new double[fragments.size()];
        double total = 0;
        for (int i = 0; i < fragments.size(); i++) {
            double[] vecteur = new double[dimension];
            for (int j = 0; j < dimension; j++) vecteur[j] = nombres.getFloat();
            vecteurs.add(normaliser(vecteur));
            List<String> liste = mots(fragments.get(i).get("titre").asText() + "\n" + fragments.get(i).get("texte").asText());
            for (String mot : liste) index.computeIfAbsent(mot, m -> new HashMap<>()).merge(i, 1, Integer::sum);
            tailles[i] = liste.size();
            total += liste.size();
        }
        normes = new double[tailles.length];
        for (int i = 0; i < tailles.length; i++) normes[i] = K1 * (1 - B + B * tailles[i] / (total / tailles.length));
    }

    String id(int fragment) { return fragments.get(fragment).get("id").asText(); }

    /** À score égal, l'identifiant décide : l'ordre ne dépend pas du hasard. */
    List<Note> classer(Map<Integer, Double> notes, int k) {
        return notes.entrySet().stream().map(e -> new Note(e.getKey(), e.getValue()))
            .sorted(Comparator.comparingDouble(Note::score).reversed().thenComparing(n -> id(n.fragment()))).limit(k).toList();
    }

    IntPredicate permis(JsonNode filtre) {
        return i -> filtre.properties().stream().allMatch(c -> c.getValue().equals(fragments.get(i).get(c.getKey())));
    }

    double[] valider(JsonNode vecteur) throws Erreur {
        if (!vecteur.isArray() || vecteur.size() != dimension) throw new Erreur("vecteur");
        double[] resultat = new double[dimension];
        for (int i = 0; i < dimension; i++) {
            if (!vecteur.get(i).isNumber()) throw new Erreur("vecteur");
            resultat[i] = vecteur.get(i).asDouble();
        }
        return normaliser(resultat);
    }

    List<Note> exacte(JsonNode vecteur, IntPredicate permis, int k) throws Erreur {
        double[] requete = valider(vecteur);
        Map<Integer, Double> notes = new HashMap<>();
        for (int i = 0; i < fragments.size(); i++) {
            if (!permis.test(i)) continue;
            double somme = 0;
            for (int j = 0; j < dimension; j++) somme += requete[j] * vecteurs.get(i)[j];
            notes.put(i, somme);
        }
        return classer(notes, k);
    }

    List<Note> bm25(String question, IntPredicate permis, int k) {
        Map<Integer, Double> notes = new HashMap<>();
        for (String mot : new LinkedHashSet<>(mots(question))) { // Chaque mot une seule fois, dans l'ordre.
            Map<Integer, Integer> presents = index.getOrDefault(mot, Map.of());
            double rarete = Math.log(1 + (fragments.size() - presents.size() + 0.5) / (presents.size() + 0.5));
            presents.forEach((i, n) -> {
                if (permis.test(i)) notes.merge(i, rarete * n * (K1 + 1) / (n + normes[i]), Double::sum);
            });
        }
        return classer(notes, k);
    }

    List<Note> hybride(String question, JsonNode vecteur, IntPredicate permis, int k) throws Erreur {
        Map<Integer, Double> notes = new HashMap<>();
        for (List<Note> liste : List.of(exacte(vecteur, permis, PROFONDEUR), bm25(question, permis, PROFONDEUR))) {
            for (int rang = 0; rang < liste.size(); rang++) notes.merge(liste.get(rang).fragment(), 1.0 / (RRF + rang + 1), Double::sum);
        }
        return classer(notes, k);
    }

    // --- Qdrant, par son API HTTP ---

    static final HttpClient CLIENT = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).connectTimeout(Duration.ofSeconds(5)).build();

    static String variable(String nom, String defaut) { return System.getenv().getOrDefault(nom, defaut); }

    static String collection() { return "/collections/" + variable("COLLECTION", "fragments"); }

    static JsonNode qdrant(String methode, String chemin, JsonNode corps) throws Erreur {
        try {
            HttpRequest.Builder requete = HttpRequest.newBuilder(URI.create(variable("QDRANT_URL", "") + chemin)).timeout(Duration.ofSeconds(30))
                .header("Content-Type", "application/json").method(methode, HttpRequest.BodyPublishers.ofString(JSON.writeValueAsString(corps)));
            if (!variable("QDRANT_API_KEY", "").isEmpty()) requete.header("api-key", variable("QDRANT_API_KEY", ""));
            HttpResponse<String> reponse = CLIENT.send(requete.build(), HttpResponse.BodyHandlers.ofString());
            if (methode.equals("PUT") && reponse.statusCode() == 409) return JSON.nullNode(); // La collection existe déjà.
            if (reponse.statusCode() != 200) throw new Erreur("qdrant");
            return JSON.readTree(reponse.body()).path("result");
        } catch (IOException | IllegalArgumentException panne) {
            throw new Erreur("qdrant");
        } catch (InterruptedException arret) {
            Thread.currentThread().interrupt();
            throw new Erreur("qdrant");
        }
    }

    int indexer() throws Erreur {
        qdrant("PUT", collection(), JSON.valueToTree(Map.of("vectors", Map.of("size", dimension, "distance", "Cosine"))));
        // L'index du filtre avant les points : le graphe en tient alors compte.
        qdrant("PUT", collection() + "/index?wait=true", JSON.valueToTree(Map.of("field_name", "equipe", "field_schema", "keyword")));
        for (int debut = 0; debut < fragments.size(); debut += 64) {
            List<Map<String, Object>> lot = new ArrayList<>();
            for (int i = debut; i < Math.min(debut + 64, fragments.size()); i++) {
                // Qdrant veut un UUID. Tiré de l'identifiant, il est stable : réindexer remplace, sans jamais ajouter.
                String numero = UUID.nameUUIDFromBytes(id(i).getBytes(StandardCharsets.UTF_8)).toString();
                lot.add(Map.of("id", numero, "vector", vecteurs.get(i), "payload", fragments.get(i)));
            }
            qdrant("PUT", collection() + "/points?wait=true", JSON.valueToTree(Map.of("points", lot)));
        }
        return fragments.size();
    }

    ArrayNode chercherQdrant(JsonNode requete, int k) throws Erreur {
        ObjectNode corps = JSON.createObjectNode().put("limit", k);
        corps.set("query", JSON.valueToTree(valider(requete.path("vecteur"))));
        corps.putArray("with_payload").add("id");
        if (!requete.path("filtre").isEmpty()) {
            ArrayNode conditions = corps.putObject("filter").putArray("must");
            requete.get("filtre").properties().forEach(c ->
                conditions.addObject().put("key", c.getKey()).putObject("match").set("value", c.getValue()));
        }
        if (requete.has("ef")) corps.putObject("params").set("hnsw_ef", requete.get("ef"));
        JsonNode points = qdrant("POST", collection() + "/points/query", corps).path("points");
        if (!points.isArray()) throw new Erreur("qdrant");
        ArrayNode resultats = JSON.createArrayNode();
        for (JsonNode p : points) resultats.addObject().put("id", p.at("/payload/id").asText()).put("score", p.path("score").asDouble());
        return resultats;
    }

    // --- Une requête par ligne ---

    ArrayNode repondre(String ligne) throws Erreur {
        JsonNode requete;
        try {
            requete = JSON.readTree(ligne);
        } catch (IOException pasDuJson) {
            throw new Erreur("json");
        }
        if (!requete.isObject()) throw new Erreur("json");
        String mode = requete.path("mode").asText();
        if (!List.of("exacte", "bm25", "hybride", "qdrant").contains(mode)) throw new Erreur("mode");
        int k = requete.path("k").asInt(5);
        if (requete.has("k") && !requete.get("k").isInt() || k < 1 || k > 100) throw new Erreur("k");
        if (List.of("bm25", "hybride").contains(mode) && !requete.path("question").isTextual()) throw new Erreur("question");
        String question = requete.path("question").asText();
        IntPredicate permis = permis(requete.path("filtre"));
        List<Note> trouves = switch (mode) {
            case "exacte" -> exacte(requete.path("vecteur"), permis, k);
            case "bm25" -> bm25(question, permis, k);
            case "hybride" -> hybride(question, requete.path("vecteur"), permis, k);
            default -> null;
        };
        if (trouves == null) return chercherQdrant(requete, k);
        ArrayNode resultats = JSON.createArrayNode();
        for (Note n : trouves) resultats.addObject().put("id", id(n.fragment())).put("score", n.score());
        return resultats;
    }

    public static void main(String[] arguments) throws IOException {
        if (arguments.length < 1 || arguments.length > 2 || arguments.length == 2 && !arguments[1].equals("indexer")) {
            System.err.println("Usage : recherche DOSSIER [indexer]");
            System.exit(1);
        }
        PrintStream ecran = new PrintStream(System.out, true, StandardCharsets.UTF_8);
        try {
            Recherche moteur = new Recherche(Path.of(arguments[0]));
            if (arguments.length == 2) {
                ecran.println(JSON.createObjectNode().put("indexes", moteur.indexer()));
                return;
            }
            BufferedReader entree = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
            for (String ligne = entree.readLine(); ligne != null; ligne = entree.readLine()) {
                ObjectNode reponse = JSON.createObjectNode();
                try {
                    reponse.set("resultats", moteur.repondre(ligne));
                } catch (Erreur erreur) {
                    reponse.put("erreur", erreur.getMessage());
                }
                ecran.println(reponse);
            }
        } catch (Erreur erreur) {
            System.err.println("Erreur : " + erreur.getMessage());
            System.exit(1);
        }
    }
}
