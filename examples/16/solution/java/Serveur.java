import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.JsonNodeFactory;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Arrays;
import java.util.Base64;
import java.util.HexFormat;
import java.util.List;
import java.util.TreeSet;
import java.util.concurrent.Executors;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/** Serveur MCP, révision 2026-07-28. Sans argument : entrée et sortie standard. « http PORT » : Streamable HTTP. */
public final class Serveur {
    static final String VERSION = "2026-07-28", P = "io.modelcontextprotocol/";
    static final int OCTETS_MAX = 1 << 20, FIN_JOURNAL = 4000;
    static final ObjectMapper JSON = new ObjectMapper().enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);
    static final Object VERROU = new Object();

    /** Une erreur de protocole : la demande elle-même est mauvaise. */
    static final class Erreur extends Exception {
        final int code;
        final transient JsonNode data;

        Erreur(int code, String message, JsonNode data) {
            super(message);
            this.code = code;
            this.data = data;
        }
    }

    static final class DroitManquant extends Exception {
        DroitManquant(String droit) {
            super(droit);
        }
    }

    record Identite(String nom, List<String> droits) {}

    record Reponse(int statut, ObjectNode corps) {}

    static ObjectNode objet() {
        return JsonNodeFactory.instance.objectNode();
    }

    static JsonNode json(String texte) {
        try {
            return JSON.readTree(texte);
        } catch (JsonProcessingException e) {
            throw new IllegalArgumentException(e);
        }
    }

    static String env(String nom, String defaut) {
        return System.getenv().getOrDefault(nom, defaut);
    }

    // ---- Jetons signés : la même fonction sert au jeton d'accès et à l'état confié au client ----

    static byte[] signature(String texte, String cle) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(cle.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
            return mac.doFinal(texte.getBytes(StandardCharsets.UTF_8));
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }

    static String b64(byte[] octets) {
        return Base64.getUrlEncoder().withoutPadding().encodeToString(octets);
    }

    static String signer(ObjectNode charge, String cle) {
        String texte = b64("{\"alg\":\"HS256\",\"typ\":\"JWT\"}".getBytes(StandardCharsets.UTF_8)) + "." + b64(charge.toString().getBytes(StandardCharsets.UTF_8));
        return texte + "." + b64(signature(texte, cle));
    }

    /** Rend la charge, ou null. L'algorithme est imposé ici : celui que propose le jeton ne nous engage pas. */
    static JsonNode ouvrir(String jeton, String cle) {
        String[] p = jeton.split("\\.", -1);
        if (p.length != 3) return null;
        try {
            Base64.Decoder d = Base64.getUrlDecoder();
            if (!JSON.readTree(d.decode(p[0])).path("alg").asText().equals("HS256")) return null;
            if (!MessageDigest.isEqual(d.decode(p[2]), signature(p[0] + "." + p[1], cle))) return null;
            JsonNode charge = JSON.readTree(d.decode(p[1]));
            return charge.path("exp").isNumber() && charge.path("exp").asDouble() > System.currentTimeMillis() / 1000.0 ? charge : null;
        } catch (IOException | IllegalArgumentException e) {
            return null;
        }
    }

    // ---- Le métier ----

    static Path donnees(String nom) {
        return Path.of(System.getenv("DONNEES"), nom);
    }

    /** Le numéro rend l'action unique, même si la demande est rejouée. */
    static String redemarrer(String service, String qui, String numero) throws IOException {
        Path chemin = donnees("actions.jsonl");
        synchronized (VERROU) {
            if (Files.exists(chemin))
                for (String ligne : Files.readAllLines(chemin))
                    if (JSON.readTree(ligne).path("numero").asText().equals(numero)) return service + " : redémarrage déjà fait";
            String ligne = objet().put("service", service).put("qui", qui).put("numero", numero) + "\n";
            Files.writeString(chemin, ligne, StandardOpenOption.CREATE, StandardOpenOption.APPEND);
        }
        return service + " : redémarrage demandé";
    }

    static final String SCHEMA = """
        {"type": "object", "required": ["service"], "additionalProperties": false,
         "properties": {"service": {"type": "string", "description": "Nom du service, par exemple atlas"}}}""";
    static final JsonNode OUTILS = json("""
        [{"name": "etat_service", "title": "État d'un service", "description": "Donne l'état d'un service. Ne change rien.",
          "inputSchema": %1$s, "annotations": {"readOnlyHint": true}},
         {"name": "redemarrer_service", "title": "Redémarrer un service", "description": "Redémarre un service, après l'accord d'une personne.",
          "inputSchema": %1$s, "annotations": {"readOnlyHint": false, "destructiveHint": true}}]""".formatted(SCHEMA));

    static String droit(String outil) {
        return switch (outil) {
            case "etat_service" -> "lire";
            case "redemarrer_service" -> "agir";
            default -> null;
        };
    }

    static ObjectNode texte(String message, boolean erreur) {
        ObjectNode r = objet();
        r.putArray("content").addObject().put("type", "text").put("text", message);
        return r.put("isError", erreur);
    }

    static ObjectNode appeler(JsonNode params, JsonNode client, Identite qui) throws Erreur, DroitManquant, IOException {
        String nom = params.path("name").asText(), droit = droit(nom);
        if (droit == null) throw new Erreur(-32602, "outil inconnu", null);
        if (!qui.droits().contains(droit)) throw new DroitManquant(droit);
        JsonNode connus = JSON.readTree(donnees("services.json").toFile()), arguments = params.path("arguments");
        String service = arguments.path("service").asText();
        if (arguments.size() != 1 || !arguments.path("service").isTextual() || !connus.has(service)) {
            TreeSet<String> noms = new TreeSet<>();
            connus.fieldNames().forEachRemaining(noms::add);
            return texte("Service inconnu. Services : " + String.join(", ", noms), true);           // Le modèle peut se corriger.
        }
        if (nom.equals("etat_service")) return texte(service + " : " + connus.get(service).asText(), false);
        String cle = System.getenv("SECRET_ETAT");
        if (!params.has("requestState")) {                                                          // Premier passage : demander.
            if (!client.has("elicitation"))
                throw new Erreur(-32021, "ce client ne sait pas interroger une personne", json("{\"requiredCapabilities\": {\"elicitation\": {}}}"));
            byte[] hasard = new byte[8];
            new SecureRandom().nextBytes(hasard);
            ObjectNode etat = objet().put("qui", qui.nom()).put("service", service).put("numero", HexFormat.of().formatHex(hasard))
                .put("exp", System.currentTimeMillis() / 1000.0 + Double.parseDouble(env("DUREE_ETAT", "300")));
            ObjectNode r = objet().put("resultType", "input_required").put("requestState", signer(etat, cle));
            ObjectNode question = r.putObject("inputRequests").putObject("accord").put("method", "elicitation/create").putObject("params");
            question.put("mode", "form").put("message", "Redémarrer " + service + " ?").set("requestedSchema", json("""
                {"type": "object", "properties": {"confirmer": {"type": "boolean", "title": "Je confirme"}}, "required": ["confirmer"]}"""));
            return r;
        }
        JsonNode etat = ouvrir(params.get("requestState").asText(), cle);                           // Second passage : l'état revient du client.
        if (etat == null || !etat.path("qui").asText().equals(qui.nom()) || !etat.path("service").asText().equals(service))
            throw new Erreur(-32602, "état refusé : falsifié, périmé, ou émis pour une autre demande", null);
        JsonNode accord = params.path("inputResponses").path("accord"), oui = accord.path("content").path("confirmer");
        if (!accord.path("action").asText().equals("accept") || !oui.isBoolean() || !oui.booleanValue())
            return texte(service + " : annulé, la personne n'a pas confirmé", false);
        return texte(redemarrer(service, qui.nom(), etat.path("numero").asText()), false);
    }

    static List<String> journaux() throws IOException {
        try (var fichiers = Files.list(donnees("journaux"))) {
            return fichiers.filter(f -> Files.isRegularFile(f, LinkOption.NOFOLLOW_LINKS)).map(f -> f.getFileName().toString())
                .filter(n -> n.endsWith(".log")).sorted().toList();
        }
    }

    static ObjectNode lire(String uri) throws Erreur, IOException {
        for (String nom : journaux()) {                             // On cherche dans une liste : aucun chemin n'est construit avec l'URI.
            if (!uri.equals("journal:///" + nom)) continue;
            byte[] octets = Files.readAllBytes(donnees("journaux").resolve(nom));
            int debut = Math.max(0, octets.length - FIN_JOURNAL);
            if (debut > 0) while (octets[debut++] != '\n') { }
            ObjectNode r = objet();
            r.putArray("contents").addObject().put("uri", uri).put("mimeType", "text/plain")
                .put("text", new String(octets, debut, octets.length - debut, StandardCharsets.UTF_8));
            return r;
        }
        throw new Erreur(-32602, "ressource inconnue", objet().put("uri", uri));
    }

    // ---- Le protocole : une demande entre, une réponse sort, rien n'est retenu entre les deux ----

    static ObjectNode cache(ObjectNode resultat, String portee) {
        return resultat.put("ttlMs", 60000).put("cacheScope", portee);
    }

    static ObjectNode repondre(String methode, JsonNode params, JsonNode client, Identite qui) throws Erreur, DroitManquant, IOException {
        ObjectNode r = objet();
        switch (methode) {
            case "server/discover" -> {
                r.putArray("supportedVersions").add(VERSION);
                r.set("capabilities", json("{\"tools\": {}, \"resources\": {}}"));
                return cache(r.put("instructions", "Supervision des services. Lire l'état avant de redémarrer."), "public");
            }
            case "tools/list" -> {
                var liste = r.putArray("tools");
                for (JsonNode o : OUTILS) if (qui.droits().contains(droit(o.path("name").asText()))) liste.add(o);
                return cache(r, "private");
            }
            case "tools/call" -> {
                return appeler(params, client, qui);
            }
            case "resources/list" -> {
                var liste = r.putArray("resources");
                for (String nom : journaux()) liste.addObject().put("uri", "journal:///" + nom).put("name", nom).put("mimeType", "text/plain");
                return cache(r, "private");
            }
            case "resources/read" -> {
                return cache(lire(params.path("uri").asText()), "private");
            }
            default -> throw new Erreur(-32601, "méthode inconnue en version " + VERSION, null);
        }
    }

    /** Une notification n'a pas de réponse. */
    static Reponse traiter(JsonNode message, Identite qui) {
        long debut = System.nanoTime();
        String methode = null, verdict = "ok";
        JsonNode params = message.path("params");
        ObjectNode reponse = objet().put("jsonrpc", "2.0");
        try {
            if (!message.path("jsonrpc").asText().equals("2.0") || !message.path("method").isTextual()) throw new Erreur(-32600, "message JSON-RPC attendu", null);
            methode = message.get("method").asText();
            JsonNode id = message.get("id");
            if (id == null) return new Reponse(202, null);
            if (!id.isTextual() && !id.isIntegralNumber()) throw new Erreur(-32600, "id doit être un texte ou un entier", null);
            reponse.set("id", id);                                  // Inconnu, il est omis : le schéma n'admet pas null.
            JsonNode version = params.path("_meta").path(P + "protocolVersion"), client = params.path("_meta").path(P + "clientCapabilities");
            if (methode.equals("initialize") && version.isMissingNode() || version.isTextual() && !version.asText().equals(VERSION)) {   // Un client ancien doit comprendre pourquoi.
                ObjectNode data = objet().put("requested", version.isTextual() ? version.asText() : params.path("protocolVersion").asText());
                data.putArray("supported").add(VERSION);
                throw new Erreur(-32022, "version non prise en charge ; ce serveur parle : " + VERSION, data);
            }
            if (!version.isTextual() || !client.isObject()) throw new Erreur(-32602, "_meta doit porter protocolVersion et clientCapabilities", null);
            ObjectNode resultat = repondre(methode, params, client, qui);
            if (resultat.has("resultType")) verdict = "demande";
            else resultat.put("resultType", "complete");
            if (resultat.path("isError").asBoolean()) verdict = "erreur_outil";
            resultat.putObject("_meta").putObject(P + "serverInfo").put("name", "supervision").put("version", "1.0.0");
            reponse.set("result", resultat);
            return new Reponse(200, reponse);
        } catch (Erreur e) {
            verdict = String.valueOf(e.code);
            ObjectNode erreur = reponse.putObject("error").put("code", e.code).put("message", e.getMessage());
            if (e.data != null) erreur.set("data", e.data);
            return new Reponse(e.code == -32601 ? 404 : 400, reponse);
        } catch (DroitManquant e) {
            verdict = "droit_manquant";
            reponse.putObject("error").put("code", 403).put("message", "droit manquant : " + e.getMessage()).putObject("data").put("droit", e.getMessage());
            return new Reponse(403, reponse);
        } catch (IOException | RuntimeException e) {
            System.err.println(e);                                  // Le détail reste chez nous.
            verdict = "interne";
            reponse.putObject("error").put("code", -32603).put("message", "erreur interne");
            return new Reponse(500, reponse);
        } finally {
            ObjectNode audit = objet().put("audit", methode);
            audit.set("cible", params.has("name") ? params.get("name") : params.get("uri"));
            System.err.println(audit.put("qui", qui.nom()).put("verdict", verdict).put("ms", (System.nanoTime() - debut) / 1_000_000));
        }
    }

    static JsonNode analyser(byte[] octets) {
        try {
            JsonNode m = JSON.readTree(StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(octets)).toString());
            return m.isMissingNode() ? null : m;
        } catch (CharacterCodingException | JsonProcessingException e) {
            return null;
        }
    }

    static ObjectNode mauvaisJson() {
        ObjectNode r = objet().put("jsonrpc", "2.0");
        r.putObject("error").put("code", -32700).put("message", "JSON illisible");
        return r;
    }

    static List<String> mots(String texte) {
        return Arrays.stream(texte.split(" ")).filter(m -> !m.isEmpty()).toList();
    }

    static void stdio() throws IOException {
        Identite qui = new Identite("local", mots(env("DROITS", "lire")));      // Pas de jeton : le poste a lancé ce programme.
        var entree = new java.io.BufferedInputStream(System.in);
        var ligne = new java.io.ByteArrayOutputStream();
        for (int o; (o = entree.read()) >= 0; ) {
            if (o != '\n') {
                ligne.write(o);
                continue;
            }
            JsonNode message = analyser(ligne.toByteArray());
            ligne.reset();
            ObjectNode reponse = message == null ? mauvaisJson() : traiter(message, qui).corps();
            if (reponse != null) {
                System.out.write((reponse + "\n").getBytes(StandardCharsets.UTF_8));
                System.out.flush();
            }
        }
    }

    // ---- Le transport HTTP ----

    static String enteteMcp(String valeur) {
        if (valeur == null || !valeur.startsWith("=?base64?") || !valeur.endsWith("?=")) return valeur;
        try {
            return new String(Base64.getDecoder().decode(valeur.substring(9, valeur.length() - 2)), StandardCharsets.UTF_8);
        } catch (IllegalArgumentException e) {
            return null;
        }
    }

    /** L'en-tête sert aux intermédiaires, le corps sert au serveur : ils doivent dire la même chose. */
    static String ecart(JsonNode message, HttpExchange e) {
        String methode = message.path("method").asText();
        if (!message.has("id") || methode.equals("initialize")) return null;
        JsonNode params = message.path("params"), nom = switch (methode) {
            case "tools/call", "prompts/get" -> params.path("name");
            case "resources/read" -> params.path("uri");
            default -> objet().path("rien");
        };
        var recus = e.getRequestHeaders();
        String[] noms = {"MCP-Protocol-Version", "Mcp-Method", "Mcp-Name"};
        String[] valeurs = {recus.getFirst(noms[0]), recus.getFirst(noms[1]), enteteMcp(recus.getFirst(noms[2]))};
        JsonNode[] attendues = {params.path("_meta").path(P + "protocolVersion"), message.path("method"), nom};
        for (int i = 0; i < 3; i++)
            if (attendues[i].isTextual() && !attendues[i].asText().equals(valeurs[i])) return "l'en-tête " + noms[i] + " manque ou contredit le corps";
        return null;
    }

    /** RFC 6750 et 9728 : le refus dit où obtenir un jeton, et avec quels droits. */
    static void defi(HttpExchange e, String droits, String erreur) {
        URI u = URI.create(System.getenv("RESSOURCE"));
        e.getResponseHeaders().set("WWW-Authenticate", "Bearer resource_metadata=\"" + u.getScheme() + "://" + u.getAuthority()
            + "/.well-known/oauth-protected-resource/mcp\", scope=\"" + droits + "\"" + (erreur == null ? "" : ", error=\"" + erreur + "\""));
    }

    static Identite identifier(String autorisation) {
        if (autorisation == null || !autorisation.regionMatches(true, 0, "Bearer ", 0, 7)) return null;
        JsonNode c = ouvrir(autorisation.substring(7).strip(), System.getenv("SECRET_JETONS"));
        if (c == null || !c.path("sub").isTextual() || !c.path("iss").asText().equals(System.getenv("EMETTEUR"))
            || !c.path("aud").asText().equals(System.getenv("RESSOURCE"))) return null;             // Destiné à un autre service, il ne vaut rien ici.
        return new Identite(c.get("sub").asText(), mots(c.path("scope").asText()));
    }

    static void rendre(HttpExchange e, int statut, JsonNode corps) throws IOException {
        byte[] octets = corps == null ? new byte[0] : corps.toString().getBytes(StandardCharsets.UTF_8);
        if (corps != null) e.getResponseHeaders().set("Content-Type", "application/json");
        e.sendResponseHeaders(statut, octets.length == 0 ? -1 : octets.length);
        if (octets.length > 0) e.getResponseBody().write(octets);
    }

    static void mcp(HttpExchange e) throws IOException {
        var recus = e.getRequestHeaders();
        String origine = recus.getFirst("Origin"), autorisation = recus.getFirst("Authorization"), taille = recus.getFirst("Content-Length");
        if (!e.getRequestMethod().equals("POST")) {
            e.getResponseHeaders().set("Allow", "POST");
            rendre(e, 405, null);
            return;
        }
        if (origine != null && !List.of(env("ORIGINES", "").split(",")).contains(origine)) {        // Une page web hostile, dans le navigateur d'un collègue.
            rendre(e, 403, null);
            return;
        }
        Identite qui = identifier(autorisation);
        if (qui == null) {
            defi(e, "lire", autorisation == null ? null : "invalid_token");
            rendre(e, 401, null);
            return;
        }
        if (taille != null && Long.parseLong(taille) > OCTETS_MAX) {
            rendre(e, 413, null);
            return;
        }
        byte[] octets = e.getRequestBody().readNBytes(OCTETS_MAX + 1);
        JsonNode message = octets.length > OCTETS_MAX ? null : analyser(octets);
        if (message == null) {
            rendre(e, octets.length > OCTETS_MAX ? 413 : 400, mauvaisJson());
            return;
        }
        String faute = ecart(message, e);
        if (faute != null) {
            ObjectNode r = objet().put("jsonrpc", "2.0");
            r.set("id", message.get("id"));
            r.putObject("error").put("code", -32020).put("message", faute);
            rendre(e, 400, r);
            return;
        }
        Reponse r = traiter(message, qui);
        if (r.statut() == 403) {
            var droits = new TreeSet<>(qui.droits());
            droits.add(r.corps().path("error").path("data").path("droit").asText());
            defi(e, String.join(" ", droits), "insufficient_scope");
        }
        rendre(e, r.statut(), r.corps());
    }

    interface Action {
        void faire(HttpExchange e) throws IOException;
    }

    static void route(HttpServer serveur, String chemin, Action action) {
        serveur.createContext(chemin, e -> {
            try (e) {
                if (e.getRequestURI().getPath().equals(chemin)) action.faire(e);
                else rendre(e, 404, null);
            }
        });
    }

    public static void main(String[] args) throws IOException {
        if (args.length != 2 || !args[0].equals("http")) {
            stdio();
            return;
        }
        System.setProperty("sun.net.httpserver.maxReqTime", "10");
        HttpServer serveur = HttpServer.create(new InetSocketAddress(env("ADRESSE", "127.0.0.1"), Integer.parseInt(args[1])), 0);
        serveur.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        ObjectNode description = objet().put("resource", System.getenv("RESSOURCE"));
        description.putArray("authorization_servers").add(System.getenv("EMETTEUR"));
        description.putArray("scopes_supported").add("lire");
        description.putArray("bearer_methods_supported").add("header");
        route(serveur, "/.well-known/oauth-protected-resource/mcp", e -> rendre(e, 200, description));
        route(serveur, "/mcp", Serveur::mcp);
        serveur.start();
        System.err.println("prêt");
    }
}
