import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.Executors;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Console d'un agent : le flux AG-UI 1.0, les accords, et le registre des décisions.   java Console PORT */
public final class Console {
    static final String VERSION = "1.0", LETTRES = "[A-Za-z0-9_-]{1,64}";
    static final int TOURS_MAX = 8, CORPS_MAX = 200_000;
    static final Pattern FIL = Pattern.compile("/fils/([^/]+)(/annuler)?");
    static final ObjectMapper JSON = new ObjectMapper(), TRIE = new ObjectMapper().configure(SerializationFeature.ORDER_MAP_ENTRIES_BY_KEYS, true);
    static final HttpClient HTTP = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).connectTimeout(Duration.ofSeconds(10)).build();
    static final String CONSIGNE = "Vous aidez l'équipe d'exploitation. Lisez avant de proposer. Appelez les outils pour agir : une personne "
            + "donnera son accord si nécessaire. Un refus est définitif : ne reproposez pas la même action. Répondez en deux phrases.";
    static final JsonNode DECISION = lire("""
            {"type": "object", "properties": {"approved": {"type": "boolean"}, "empreinte": {"type": "string"},
             "motif": {"type": "string"}, "editedArgs": {"type": "object"}}, "required": ["approved"]}""");

    static final class Refus extends RuntimeException {
        final int code;

        Refus(int code, String raison) {
            super(raison);
            this.code = code;
        }
    }

    static final class Annule extends RuntimeException {}

    record Qui(String nom, Set<String> droits) {
        void exiger(String droit) {
            if (!droits.contains(droit)) throw new Refus(403, "droit nécessaire : " + droit);
        }
    }

    record Apercu(JsonNode vu, String empreinte) {}

    record Decision(ObjectNode a, boolean accord, JsonNode args, String motif, String empreinte) {}

    static JsonNode lire(String texte) {
        try {
            return JSON.readTree(texte);
        } catch (JsonProcessingException e) {
            throw new Refus(400, "JSON illisible");
        }
    }

    static ObjectNode objet(Object... paires) {
        ObjectNode o = JSON.createObjectNode();
        for (int i = 0; i < paires.length; i += 2) o.set((String) paires[i], JSON.valueToTree(paires[i + 1]));
        return o;
    }

    static String canon(JsonNode n) { // Un arbre Jackson garde l'ordre d'arrivée : on passe par des Map pour trier les clés.
        try {
            return TRIE.writeValueAsString(TRIE.treeToValue(n, Object.class));
        } catch (JsonProcessingException e) {
            throw new IllegalStateException(e);
        }
    }

    static String sha256(byte[] octets) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(octets));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    static String numero() {
        return UUID.randomUUID().toString().replace("-", "");
    }

    static boolean vide(String s) {
        return s == null || s.isEmpty();
    }

    /** Le monde : les outils, les aperçus, les actions. */
    static final class Monde {
        final String base;
        final Map<String, Boolean> effet = new HashMap<>();
        final ArrayNode outils = JSON.createArrayNode();

        Monde(String base) throws IOException, InterruptedException {
            this.base = base;
            for (JsonNode c : lire(HTTP.send(HttpRequest.newBuilder(URI.create(base + "/outils")).build(), HttpResponse.BodyHandlers.ofString()).body())) {
                effet.put(c.at("/function/name").asText(), c.get("effet").asBoolean());
                outils.add(objet("type", "function", "function", c.get("function")));
            }
        }

        HttpResponse<String> poster(String chemin, JsonNode corps, String... entetes) throws IOException, InterruptedException {
            HttpRequest.Builder d = HttpRequest.newBuilder(URI.create(base + chemin)).timeout(Duration.ofSeconds(30))
                    .header("Content-Type", "application/json").POST(HttpRequest.BodyPublishers.ofString(corps.toString()));
            if (entetes.length > 0) d.headers(entetes);
            return HTTP.send(d.build(), HttpResponse.BodyHandlers.ofString());
        }

        /** Ce qui va se passer, et l'empreinte de ce que la personne aura sous les yeux. */
        Apercu apercu(String outil, JsonNode args) throws IOException, InterruptedException {
            HttpResponse<String> r = poster("/apercu", objet("outil", outil, "arguments", args));
            JsonNode vu = lire(r.body());
            if (r.statusCode() != 200) throw new Refus(422, vu.path("erreur").asText());
            return new Apercu(vu, sha256(canon(JSON.createArrayNode().add(outil).add(args).add(vu)).getBytes(StandardCharsets.UTF_8)));
        }
    }

    /** Un fichier où l'on ajoute seulement. Chaque ligne contient l'empreinte de la précédente. */
    static final class Registre {
        final Path chemin;
        private String precedent = "0".repeat(64);

        Registre(Path chemin) throws IOException {
            this.chemin = chemin;
            if (Files.exists(chemin)) for (String ligne : Files.readAllLines(chemin)) precedent = sha256(ligne.getBytes(StandardCharsets.UTF_8));
        }

        synchronized void noter(ObjectNode faits) throws IOException {
            faits.put("le", Instant.now().toString()).put("precedent", precedent);
            byte[] ligne = canon(faits).getBytes(StandardCharsets.UTF_8);
            try (FileChannel f = FileChannel.open(chemin, StandardOpenOption.CREATE, StandardOpenOption.APPEND)) {
                ByteBuffer tampon = ByteBuffer.allocate(ligne.length + 1).put(ligne).put((byte) '\n').flip();
                while (tampon.hasRemaining()) f.write(tampon);
                f.force(true); // La décision survit à une coupure, avant toute action.
            }
            precedent = sha256(ligne);
        }
    }

    /** Une conversation. Une seule exécution à la fois. Son verrou est l'objet lui-même. */
    static final class Fil {
        final String ident;
        final Path fichier;
        final Deque<ObjectNode> ouverts = new ArrayDeque<>();
        ArrayNode messages = JSON.createArrayNode();
        ObjectNode etat = objet("tour", 0, "lectures", List.of(), "actions", List.of()), attente = objet(), usage;
        List<JsonNode> evenements = new ArrayList<>();
        String reprise = "", par = "";
        boolean actif;
        volatile boolean stop;
        private InputStream flux; // La réponse du modèle, pour pouvoir la couper.
        private Thread ouvrier;

        Fil(String ident, Path dossier) throws IOException {
            this.ident = ident;
            this.fichier = dossier.resolve(ident + ".json");
            if (!Files.exists(fichier)) return;
            JsonNode garde = JSON.readTree(fichier.toFile());
            messages = (ArrayNode) garde.get("messages");
            etat = (ObjectNode) garde.get("etat");
            attente = (ObjectNode) garde.get("attente");
            garde.get("evenements").forEach(evenements::add);
            reprise = garde.get("reprise").asText();
        }

        void garder() throws IOException {
            Path brouillon = fichier.resolveSibling(ident + ".tmp");
            JSON.writeValue(brouillon.toFile(), objet("messages", messages, "etat", etat, "attente", attente, "evenements", evenements, "reprise", reprise));
            Files.move(brouillon, fichier, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
        }

        synchronized void emettre(String type, ObjectNode champs) {
            ObjectNode e = objet("type", type, "timestamp", System.currentTimeMillis());
            e.setAll(champs);
            e.set("metadata", objet("seq", evenements.size()));
            evenements.add(e);
            notifyAll();
        }

        void ouvrir(String type, String fin, ObjectNode champs) {
            emettre(type, champs);
            ouverts.push(champs.deepCopy().retain("messageId", "toolCallId", "stepName").put("fin", fin));
        }

        void fermer() {
            ObjectNode champs = ouverts.pop();
            String fin = champs.remove("fin").asText();
            emettre(fin, champs);
        }

        void modifier(String op, String chemin, Object valeur) {
            String cle = chemin.split("/")[1];
            JsonNode v = JSON.valueToTree(valeur);
            if (op.equals("add")) ((ArrayNode) etat.get(cle)).add(v);
            else etat.set(cle, v);
            emettre("STATE_DELTA", objet("delta", List.of(objet("op", op, "path", chemin, "value", v))));
        }

        ObjectNode rendre(String appel, JsonNode contenu) {
            ObjectNode m = objet("id", numero(), "role", "tool", "toolCallId", appel, "content", canon(contenu));
            messages.add(m);
            emettre("TOOL_CALL_RESULT", objet("messageId", m.get("id"), "toolCallId", appel, "content", m.get("content"), "role", "tool"));
            return null; // Rien à demander à la personne.
        }

        /** Un appel sans résultat rendrait la conversation illisible pour le modèle. */
        void solder() {
            attente = objet();
            Set<String> faits = new HashSet<>();
            List<String> appels = new ArrayList<>();
            for (JsonNode m : messages) {
                if (m.has("toolCallId")) faits.add(m.get("toolCallId").asText());
                m.path("toolCalls").forEach(a -> appels.add(a.get("id").asText()));
            }
            for (String id : appels) {
                if (!faits.contains(id)) messages.add(objet("id", numero(), "role", "tool", "toolCallId", id, "content", "arrêté avant la fin, résultat inconnu"));
            }
        }

        synchronized void brancher(InputStream flux, Thread ouvrier) throws IOException {
            this.flux = flux;
            this.ouvrier = ouvrier;
            if (stop && ouvrier != null) throw new Annule();
        }

        synchronized void annuler() throws IOException {
            if (!actif) throw new Refus(409, "aucune exécution en cours");
            stop = true;
            if (flux != null) flux.close(); // Fermer la connexion arrête aussi le calcul du modèle.
            else if (ouvrier != null) ouvrier.interrupt();
        }
    }

    final Path dossier, page;
    final Monde monde;
    final Registre registre;
    final Map<String, Fil> fils = new HashMap<>();
    final Map<String, Qui> jetons = new HashMap<>();
    final long delai;
    final int seuil;
    final String modele, nom, cle;

    Console(Map<String, String> env) throws IOException, InterruptedException {
        dossier = Files.createDirectories(Path.of(env.get("DOSSIER")));
        page = vide(env.get("PAGE")) ? null : Path.of(env.get("PAGE"));
        monde = new Monde(env.get("MONDE_URL"));
        registre = new Registre(dossier.resolve("audit.jsonl"));
        for (Map.Entry<String, JsonNode> j : lire(env.get("JETONS")).properties()) {
            Set<String> droits = new HashSet<>();
            j.getValue().get("droits").forEach(d -> droits.add(d.asText()));
            jetons.put(j.getKey(), new Qui(j.getValue().get("nom").asText(), droits));
        }
        delai = (long) (Double.parseDouble(env.getOrDefault("DELAI_ACCORD", "900")) * 1000);
        seuil = Integer.parseInt(env.getOrDefault("SEUIL", "0"));
        modele = env.get("LLM_BASE_URL");
        nom = env.getOrDefault("LLM_MODEL", "modele");
        cle = env.getOrDefault("LLM_API_KEY", "");
    }

    synchronized Fil fil(String ident, boolean creer) throws IOException {
        if (ident == null || !ident.matches(LETTRES)) throw new Refus(400, "threadId : lettres, chiffres, - et _, 64 au plus");
        Fil f = fils.get(ident);
        if (f == null) {
            if (!creer && !Files.exists(dossier.resolve(ident + ".json"))) throw new Refus(404, "conversation inconnue");
            fils.put(ident, f = new Fil(ident, dossier));
        }
        return f;
    }

    // Recevoir une demande

    Fil demander(JsonNode entree, Qui qui) throws IOException {
        String run = entree.path("runId").textValue();
        if (!entree.path("messages").isArray() || run == null || !run.matches(LETTRES)) throw new Refus(400, "threadId, runId et messages sont obligatoires");
        JsonNode reprise = entree.path("resume");
        if (!reprise.isMissingNode() && !reprise.isArray()) throw new Refus(400, "resume : une liste d'objets");
        for (JsonNode r : reprise) if (!r.isObject()) throw new Refus(400, "resume : une liste d'objets");
        boolean repond = !reprise.isEmpty();
        qui.exiger(repond ? "approuver" : "demander");
        String question = repond ? null : derniereQuestion(entree.get("messages"));
        Fil f = fil(entree.path("threadId").textValue(), true);
        List<Decision> decisions = List.of();
        synchronized (f) { // Un seul des deux clics passera cette porte.
            if (repond) {
                if (canon(reprise).equals(f.reprise)) return f; // Le même envoi, une seconde fois : on montre l'exécution déjà lancée.
                if (f.attente.isEmpty() || f.actif) throw new Refus(409, "rien à décider : une décision a déjà été prise");
                decisions = lireDecisions(f, reprise);
                f.reprise = canon(reprise);
            } else if (f.actif || !f.attente.isEmpty()) {
                throw new Refus(409, f.actif ? "une exécution est en cours" : "une décision est attendue");
            }
            f.actif = true;
            f.stop = false;
            f.evenements = new ArrayList<>();
            f.ouverts.clear();
        }
        List<Decision> prises = decisions;
        Thread.startVirtualThread(() -> derouler(f, run, question, prises, qui.nom()));
        return f;
    }

    /** Le client envoie tout l'historique. On n'en croit que la dernière phrase : le reste est déjà chez nous. */
    static String derniereQuestion(JsonNode messages) {
        JsonNode dernier = messages.path(messages.size() - 1);
        String texte = dernier.path("content").isTextual() ? dernier.get("content").asText().strip() : "";
        if (!dernier.path("role").asText().equals("user") || texte.isEmpty() || texte.length() > 4000) {
            throw new Refus(400, "le dernier message doit être une question, 4000 caractères au plus");
        }
        return texte;
    }

    static List<Decision> lireDecisions(Fil f, JsonNode reprise) {
        Map<String, JsonNode> connues = new LinkedHashMap<>();
        for (JsonNode r : reprise) connues.put(r.path("interruptId").asText(), r);
        List<Decision> decisions = new ArrayList<>();
        for (JsonNode n : f.attente) {
            ObjectNode a = (ObjectNode) n;
            JsonNode r = connues.get(a.get("id").asText());
            if (r == null) throw new Refus(422, "sans réponse : " + a.get("id").asText());
            JsonNode p = r.path("payload"), edite = p.path("editedArgs"), motif = p.path("motif");
            String statut = r.path("status").asText();
            if (statut.equals("cancelled")) {
                decisions.add(new Decision(a, false, a.get("arguments"), "abandon", null));
                continue;
            }
            if (System.currentTimeMillis() >= a.get("expire").asLong()) throw new Refus(410, "cette demande a expiré : abandonnez-la");
            if (!statut.equals("resolved") || !p.path("approved").isBoolean() || !(motif.isMissingNode() || motif.isTextual())
                    || !(edite.isMissingNode() || edite.isObject())) {
                throw new Refus(422, "réponse attendue : approved, et selon le cas empreinte, motif, editedArgs");
            }
            boolean accord = p.get("approved").asBoolean();
            if (accord && !p.path("empreinte").isTextual()) throw new Refus(422, "un accord porte l'empreinte de l'aperçu affiché");
            String texte = motif.asText("");
            decisions.add(new Decision(a, accord, edite.isObject() ? edite : a.get("arguments"),
                    texte.substring(0, Math.min(300, texte.length())), p.path("empreinte").asText()));
        }
        return decisions;
    }

    // Dérouler une exécution

    void derouler(Fil f, String run, String question, List<Decision> decisions, String qui) {
        ObjectNode fin = objet("threadId", f.ident, "runId", run);
        if (question != null) f.messages.add(objet("id", numero(), "role", "user", "content", question));
        f.par = qui;
        f.usage = objet("inputTokens", 0, "outputTokens", 0, "totalTokens", 0);
        f.emettre("RUN_STARTED", fin.deepCopy().put("protocolVersion", VERSION));
        f.emettre("MESSAGES_SNAPSHOT", objet("messages", f.messages.deepCopy()));
        f.emettre("STATE_SNAPSHOT", objet("snapshot", f.etat.deepCopy()));
        try {
            for (Decision d : decisions) { // D'abord écrire toutes les décisions. Ensuite agir.
                ObjectNode a = d.a();
                registre.noter(objet("genre", "décision", "fil", f.ident, "appel", a.get("appel"), "outil", a.get("outil"), "propose", a.get("arguments"),
                        "arguments", d.args(), "accord", d.accord(), "motif", d.motif(), "par", qui, "vu", a.at("/apercu/resume")));
            }
            List<ObjectNode> attente = boucler(f, decisions);
            ArrayNode demandes = JSON.createArrayNode();
            f.attente = objet();
            for (ObjectNode a : attente) {
                f.attente.set(a.get("id").asText(), a);
                demandes.add(interruption(a));
            }
            ObjectNode issue = attente.isEmpty() ? objet("type", "success") : objet("type", "interrupt", "interrupts", demandes);
            f.emettre("RUN_FINISHED", finir(fin, issue, f));
        } catch (Exception erreur) { // Rien ne doit laisser la page attendre pour toujours.
            while (!f.ouverts.isEmpty()) f.fermer();
            f.solder();
            if (erreur instanceof Annule || f.stop) {
                f.emettre("RUN_FINISHED", finir(fin, objet("type", "cancelled"), f));
            } else {
                System.err.println("exécution en échec : " + erreur);
                f.emettre("RUN_ERROR", objet("message", erreur instanceof Refus ? erreur.getMessage() : "le modèle ou un outil ne répond pas", "code", "execution"));
            }
        }
        Thread.interrupted(); // Une annulation tardive ne doit pas empêcher d'enregistrer.
        try {
            f.garder();
        } catch (IOException erreur) {
            System.err.println("conversation non enregistrée : " + erreur);
        } finally {
            synchronized (f) {
                f.actif = false;
                f.notifyAll();
            }
        }
    }

    static ObjectNode finir(ObjectNode fin, ObjectNode issue, Fil f) {
        ObjectNode o = fin.deepCopy();
        o.set("outcome", issue);
        o.set("usage", JSON.createArrayNode().add(f.usage));
        return o;
    }

    List<ObjectNode> boucler(Fil f, List<Decision> decisions) throws IOException, InterruptedException {
        List<ObjectNode> attente = new ArrayList<>();
        if (!decisions.isEmpty()) {
            f.ouvrir("STEP_STARTED", "STEP_FINISHED", objet("stepName", "décisions"));
            boolean refus = false;
            for (Decision d : decisions) { // Dans l'ordre voulu par l'agent : la suite dépend peut-être du début.
                ObjectNode a = refus && d.accord() ? demande(d.a(), "Une action prévue juste avant a été refusée. ") : appliquer(f, d);
                if (a != null) attente.add(a);
                refus |= !d.accord();
            }
            f.fermer();
        }
        for (int i = 0; attente.isEmpty(); i++) {
            if (i == TOURS_MAX) throw new Refus(500, "arrêt après " + TOURS_MAX + " tours");
            f.modifier("replace", "/tour", f.etat.get("tour").asInt() + 1);
            f.ouvrir("STEP_STARTED", "STEP_FINISHED", objet("stepName", "réflexion"));
            List<ObjectNode> appels = interroger(f);
            f.fermer();
            if (appels.isEmpty()) break;
            f.ouvrir("STEP_STARTED", "STEP_FINISHED", objet("stepName", "outils"));
            for (ObjectNode appel : appels) {
                ObjectNode a = traiter(f, appel);
                if (a != null) attente.add(a);
            }
            f.fermer();
        }
        return attente;
    }

    /** Lit, agit selon la règle, ou rend une demande d'accord. */
    ObjectNode traiter(Fil f, ObjectNode appel) throws IOException, InterruptedException {
        if (f.stop) throw new Annule();
        String id = appel.get("id").asText(), outil = appel.at("/function/name").asText();
        JsonNode args;
        Apercu vu;
        try {
            args = lire(appel.at("/function/arguments").asText());
            if (!args.isObject() || !monde.effet.containsKey(outil)) throw new Refus(422, "outil ou arguments inconnus");
            if (!monde.effet.get(outil)) {
                StringBuilder trace = new StringBuilder(outil);
                args.forEach(v -> trace.append(' ').append(v.asText()));
                f.modifier("add", "/lectures/-", trace.toString());
                return f.rendre(id, lire(monde.poster("/outils/" + outil, args).body()));
            }
            vu = monde.apercu(outil, args);
        } catch (Refus erreur) {
            return f.rendre(id, objet("erreur", erreur.getMessage()));
        }
        ObjectNode a = objet("appel", id, "outil", outil, "arguments", args, "apercu", vu.vu(), "empreinte", vu.empreinte());
        if (vu.vu().get("reversible").asBoolean() && vu.vu().get("touches").asInt() <= seuil) {
            registre.noter(objet("genre", "décision", "fil", f.ident, "appel", id, "outil", outil, "propose", args, "arguments", args,
                    "accord", true, "motif", "réversible, personne n'est touché", "par", "règle", "vu", vu.vu().get("resume")));
            return agir(f, a, args, vu);
        }
        return demande(a, "");
    }

    ObjectNode demande(ObjectNode a, String prevenir) {
        return a.deepCopy().put("id", numero()).put("expire", System.currentTimeMillis() + delai).put("prevenir", prevenir);
    }

    ObjectNode redemander(ObjectNode a, JsonNode args, Apercu vu) {
        ObjectNode b = a.deepCopy().put("empreinte", vu.empreinte());
        b.set("arguments", args);
        b.set("apercu", vu.vu());
        return demande(b, "La situation a changé. ");
    }

    static ObjectNode interruption(ObjectNode a) {
        return objet("id", a.get("id"), "reason", "tool_call", "message", a.get("prevenir").asText() + a.at("/apercu/resume").asText(),
                "toolCallId", a.get("appel"), "responseSchema", DECISION, "expiresAt", Instant.ofEpochMilli(a.get("expire").asLong()).toString(),
                "metadata", objet("ag-ui:tool-execution", "server", "outil", a.get("outil"), "arguments", a.get("arguments"),
                        "touches", a.at("/apercu/touches"), "reversible", a.at("/apercu/reversible"), "empreinte", a.get("empreinte")));
    }

    ObjectNode appliquer(Fil f, Decision d) throws IOException, InterruptedException {
        if (f.stop) throw new Annule();
        ObjectNode a = d.a();
        String outil = a.get("outil").asText();
        if (!d.accord()) {
            f.modifier("add", "/actions/-", objet("outil", outil, "issue", "refusée"));
            return f.rendre(a.get("appel").asText(), objet("refuse_par", f.par, "motif", d.motif(), "conseil", "Rien n'a été fait. Ne reproposez pas cette action."));
        }
        Apercu vu;
        try {
            vu = monde.apercu(outil, d.args());
        } catch (Refus erreur) {
            return demande(a, "Modification impossible : " + erreur.getMessage() + ". ");
        }
        // Une empreinte différente : la personne a dit oui à autre chose que ce qui se passerait.
        return vu.empreinte().equals(d.empreinte()) ? agir(f, a, d.args(), vu) : redemander(a, d.args(), vu);
    }

    ObjectNode agir(Fil f, ObjectNode a, JsonNode args, Apercu vu) throws IOException, InterruptedException {
        String appel = a.get("appel").asText(), outil = a.get("outil").asText();
        HttpResponse<String> r = null;
        for (int essai = 1; r == null; essai++) { // Réponse perdue : la même clé rend la même réponse, sans agir deux fois.
            try {
                r = monde.poster("/actions", objet("outil", outil, "arguments", args, "version", vu.vu().get("version")), "Idempotency-Key", appel);
            } catch (IOException erreur) {
                if (essai < 2) continue;
                registre.noter(objet("genre", "inconnu", "fil", f.ident, "appel", appel, "outil", outil));
                throw new Refus(502, outil + " : résultat inconnu, vérifiez avant de recommencer");
            }
        }
        if (r.statusCode() == 409) return redemander(a, args, monde.apercu(outil, args));
        ObjectNode resultat = (ObjectNode) lire(r.body());
        registre.noter(objet("genre", "résultat", "fil", f.ident, "appel", appel, "outil", outil, "resultat", resultat));
        f.modifier("add", "/actions/-", objet("outil", outil, "issue", r.statusCode() == 200 ? "faite" : "en échec"));
        if (!args.equals(a.get("arguments"))) resultat.set("modifie_par_la_personne", args);
        return f.rendre(appel, resultat);
    }

    // Parler au modèle

    static ObjectNode pourModele(JsonNode m) {
        if (m.get("role").asText().equals("tool")) return objet("role", "tool", "tool_call_id", m.get("toolCallId"), "content", m.get("content"));
        ObjectNode o = objet("role", m.get("role"), "content", m.get("content"));
        if (m.has("toolCalls")) o.set("tool_calls", m.get("toolCalls"));
        return o;
    }

    /** La réponse du modèle, relayée morceau par morceau. */
    static final class Reponse {
        final Fil f;
        final String ident = numero();
        final StringBuilder texte = new StringBuilder();
        final Map<Integer, ObjectNode> appels = new LinkedHashMap<>();

        Reponse(Fil f) {
            this.f = f;
        }

        void recevoir(JsonNode morceau) {
            if (morceau.path("usage").isObject()) {
                int entree = f.usage.get("inputTokens").asInt() + morceau.at("/usage/prompt_tokens").asInt();
                int sortie = f.usage.get("outputTokens").asInt() + morceau.at("/usage/completion_tokens").asInt();
                f.usage.put("inputTokens", entree).put("outputTokens", sortie).put("totalTokens", entree + sortie);
            }
            JsonNode delta = morceau.at("/choices/0/delta");
            String mot = delta.path("content").textValue();
            if (!vide(mot)) {
                if (texte.isEmpty()) f.ouvrir("TEXT_MESSAGE_START", "TEXT_MESSAGE_END", objet("messageId", ident, "role", "assistant"));
                texte.append(mot);
                f.emettre("TEXT_MESSAGE_CONTENT", objet("messageId", ident, "delta", mot));
            }
            for (JsonNode partie : delta.path("tool_calls")) {
                int index = partie.get("index").asInt();
                if (!appels.containsKey(index)) {
                    if (!texte.isEmpty() || !appels.isEmpty()) f.fermer(); // On ferme ce qui précède avant d'ouvrir autre chose.
                    String nom = partie.at("/function/name").asText();
                    appels.put(index, objet("id", numero(), "type", "function", "function", objet("name", nom, "arguments", "")));
                    f.ouvrir("TOOL_CALL_START", "TOOL_CALL_END", objet("toolCallId", appels.get(index).get("id"), "toolCallName", nom, "parentMessageId", ident));
                }
                String bout = partie.at("/function/arguments").textValue();
                if (!vide(bout)) {
                    ObjectNode fonction = (ObjectNode) appels.get(index).get("function");
                    fonction.put("arguments", fonction.get("arguments").asText() + bout);
                    f.emettre("TOOL_CALL_ARGS", objet("toolCallId", appels.get(index).get("id"), "delta", bout));
                }
            }
        }
    }

    List<ObjectNode> interroger(Fil f) throws IOException, InterruptedException {
        ArrayNode messages = JSON.createArrayNode().add(objet("role", "system", "content", CONSIGNE));
        f.messages.forEach(m -> messages.add(pourModele(m)));
        ObjectNode corps = objet("model", nom, "temperature", 0, "stream", true, "stream_options", objet("include_usage", true), "tools", monde.outils, "messages", messages);
        Reponse r = new Reponse(f);
        boolean complet = false;
        f.brancher(null, Thread.currentThread()); // Tant que le modèle n'a rien dit, annuler interrompt ce fil d'exécution.
        try {
            HttpResponse<InputStream> reponse = HTTP.send(HttpRequest.newBuilder(URI.create(modele + "/chat/completions"))
                    .header("Content-Type", "application/json").header("Authorization", "Bearer " + cle)
                    .POST(HttpRequest.BodyPublishers.ofString(corps.toString())).build(), HttpResponse.BodyHandlers.ofInputStream());
            try (InputStream flux = reponse.body(); BufferedReader lignes = new BufferedReader(new InputStreamReader(flux, StandardCharsets.UTF_8))) {
                f.brancher(flux, Thread.currentThread());
                if (reponse.statusCode() != 200) throw new IOException("modèle : code " + reponse.statusCode());
                boolean fini = false;
                for (String ligne; !fini && (ligne = lignes.readLine()) != null; ) {
                    if (!ligne.startsWith("data:")) continue;
                    String donnee = ligne.substring(5).strip();
                    if (donnee.equals("[DONE]")) fini = true;
                    else r.recevoir(lire(donnee));
                }
                if (f.stop) throw new Annule();
                if (!fini) throw new IOException("réponse du modèle coupée");
            }
            if (!r.texte.isEmpty() || !r.appels.isEmpty()) f.fermer();
            complet = true;
        } finally {
            f.brancher(null, null);
            ObjectNode m = objet("id", r.ident, "role", "assistant", "content", r.texte.toString());
            if (complet && !r.appels.isEmpty()) m.set("toolCalls", JSON.valueToTree(r.appels.values())); // Un appel coupé en deux ne sera jamais exécuté.
            if (!r.texte.isEmpty() || m.has("toolCalls")) f.messages.add(m);
        }
        return List.copyOf(r.appels.values());
    }

    // Servir en HTTP

    static final Map<String, List<String>> FICHIERS = Map.of("/", List.of("page.html", "text/html; charset=utf-8"),
            "/page.mjs", List.of("page.mjs", "text/javascript"), "/vue.mjs", List.of("vue.mjs", "text/javascript"));

    static void repondre(HttpExchange x, int code, byte[] corps, String genre) throws IOException {
        x.getResponseHeaders().set("Content-Type", genre);
        x.getResponseHeaders().set("X-Content-Type-Options", "nosniff");
        x.getResponseHeaders().set("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'");
        x.sendResponseHeaders(code, corps.length == 0 ? -1 : corps.length);
        if (corps.length > 0) x.getResponseBody().write(corps);
    }

    static void repondre(HttpExchange x, int code, JsonNode corps) throws IOException {
        repondre(x, code, corps.toString().getBytes(StandardCharsets.UTF_8), "application/json");
    }

    static JsonNode lireCorps(HttpExchange x) throws IOException {
        byte[] octets = x.getRequestBody().readNBytes(CORPS_MAX + 1);
        if (octets.length > CORPS_MAX) throw new Refus(413, "corps supérieur à " + CORPS_MAX + " octets");
        return lire(new String(octets, StandardCharsets.UTF_8));
    }

    void router(HttpExchange x) throws IOException, InterruptedException {
        String chemin = x.getRequestURI().getRawPath(), route = x.getRequestMethod() + " " + chemin;
        if (page != null && x.getRequestMethod().equals("GET") && FICHIERS.containsKey(chemin)) {
            repondre(x, 200, Files.readAllBytes(page.resolve(FICHIERS.get(chemin).get(0))), FICHIERS.get(chemin).get(1));
            return;
        }
        if (route.equals("GET /sante")) {
            repondre(x, 200, objet("etat", "ok"));
            return;
        }
        JsonNode corps = x.getRequestMethod().equals("POST") ? lireCorps(x) : null;
        String entete = x.getRequestHeaders().getFirst("Authorization");
        Qui qui = entete == null ? null : jetons.get(entete.replaceFirst("^Bearer ", ""));
        if (qui == null) throw new Refus(401, "jeton absent ou inconnu");
        qui.exiger("lire");
        Matcher m = FIL.matcher(chemin);
        if (route.equals("GET /audit")) {
            repondre(x, 200, Files.exists(registre.chemin) ? Files.readAllBytes(registre.chemin) : new byte[0], "application/x-ndjson");
        } else if (route.equals("POST /agent")) {
            diffuser(x, demander(corps, qui));
        } else if (route.equals("POST /apercu")) {
            qui.exiger("approuver");
            if (!corps.path("arguments").isObject() || !monde.effet.getOrDefault(corps.path("outil").asText(), false)) throw new Refus(400, "attendu : outil, arguments");
            Apercu vu = monde.apercu(corps.get("outil").asText(), corps.get("arguments"));
            repondre(x, 200, ((ObjectNode) vu.vu()).put("empreinte", vu.empreinte()));
        } else if (m.matches() && corps == null && m.group(2) == null) {
            diffuser(x, fil(m.group(1), false));
        } else if (m.matches() && corps != null && m.group(2) != null) {
            qui.exiger("demander");
            fil(m.group(1), false).annuler();
            repondre(x, 202, objet("etat", "arrêt demandé"));
        } else {
            throw new Refus(404, "adresse inconnue");
        }
    }

    /** Tout depuis le début de l'exécution, puis la suite. Un retardataire voit exactement la même chose que les autres. */
    static void diffuser(HttpExchange x, Fil f) throws IOException, InterruptedException {
        List<JsonNode> evenements;
        synchronized (f) {
            evenements = f.evenements; // Cette exécution-là, même si une autre commence ensuite.
        }
        x.getResponseHeaders().set("Content-Type", "text/event-stream");
        x.getResponseHeaders().set("Cache-Control", "no-store");
        x.getResponseHeaders().set("X-Accel-Buffering", "no");
        x.sendResponseHeaders(200, 0);
        for (int rang = 0; ; ) {
            List<JsonNode> nouveaux;
            boolean fini;
            synchronized (f) {
                if (rang == evenements.size() && f.evenements == evenements && f.actif) f.wait(15_000);
                nouveaux = List.copyOf(evenements.subList(rang, evenements.size()));
                fini = f.evenements != evenements || !f.actif;
            }
            if (nouveaux.isEmpty() && fini) return;
            StringBuilder bloc = new StringBuilder(nouveaux.isEmpty() ? ": toujours la\n\n" : "");
            nouveaux.forEach(e -> bloc.append("data: ").append(e).append("\n\n"));
            x.getResponseBody().write(bloc.toString().getBytes(StandardCharsets.UTF_8));
            x.getResponseBody().flush();
            rang += nouveaux.size();
        }
    }

    void traiter(HttpExchange x) {
        try (x) {
            try {
                router(x);
            } catch (Refus refus) {
                repondre(x, refus.code, objet("erreur", refus.getMessage()));
            } catch (InterruptedException erreur) {
                Thread.currentThread().interrupt();
            }
        } catch (IOException parti) {
            // Le lecteur est parti. L'exécution, elle, continue.
        }
    }

    public static void main(String[] args) throws Exception {
        Console console = new Console(System.getenv());
        HttpServer serveur = HttpServer.create(new InetSocketAddress(System.getenv().getOrDefault("ADRESSE", "127.0.0.1"), Integer.parseInt(args[0])), 64);
        serveur.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        serveur.createContext("/", console::traiter);
        serveur.start();
        System.out.println("console prête sur le port " + serveur.getAddress().getPort());
    }
}
