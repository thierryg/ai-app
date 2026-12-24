import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.nio.ByteBuffer;
import java.nio.CharBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Base64;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

/** Ingestion documentaire rejouable. La sortie est une fonction de l'entrée : mêmes octets, même résultat. */
public final class Ingerer {
    static final String CHAINE = "1"; // À changer dès qu'une règle change.
    static final int MOTS_MAX = Integer.parseInt(System.getenv().getOrDefault("MOTS_MAX", "120"));
    static final int MOTS_MIN = 20;
    static final double SEUIL = 0.8;
    static final ObjectMapper JSON = new ObjectMapper();
    static final Charset CP1252 = Charset.forName("windows-1252");
    static final List<Pattern> SECRETS = List.of(
        Pattern.compile("(?i)(mot de passe|password|api[_ -]?key|jeton|token)\\s*[:=]\\s*\\S{8,}"),
        Pattern.compile("-----BEGIN [A-Z ]*PRIVATE KEY-----"));
    static final Pattern TITRE = Pattern.compile("(#{1,6}) (.*)");

    static final class Refus extends Exception {
        final String detail;
        Refus(String motif, String detail) { super(motif); this.detail = detail; }
    }

    record Document(String source, String empreinte, List<String> corrections, String titre, String date, String equipe, String texte) {}
    record Rejet(String source, String empreinte, String motif, String detail) {}
    record Bloc(String nature, int debut, int fin) {}
    record Bilan(Set<String> refus, int documents, int fragments) {}
    record Depot(int version, String action, String contenu) {}

    static String empreinte(byte[] octets) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(octets));
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException(impossible);
        }
    }

    static int compter(String texte) {
        String propre = texte.strip();
        return propre.isEmpty() ? 0 : propre.split("(?U)\\s+").length;
    }

    // --- Des octets au texte propre ---

    static String utf8(byte[] octets) throws CharacterCodingException {
        // « new String » remplacerait les octets invalides sans prévenir. Ce décodeur-ci signale l'erreur.
        return StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(octets)).toString();
    }

    static String decoder(byte[] octets, List<String> corrections) {
        String texte;
        try {
            texte = utf8(octets);
        } catch (CharacterCodingException pasUtf8) {
            corrections.add("windows-1252");
            return new String(octets, CP1252);
        }
        texte = texte.startsWith("\ufeff") ? texte.substring(1) : texte;
        try {
            ByteBuffer tampon = CP1252.newEncoder().encode(CharBuffer.wrap(texte));
            String repare = utf8(Arrays.copyOf(tampon.array(), tampon.limit()));
            if (!repare.equals(texte)) {
                corrections.add("double-encodage");
                return repare;
            }
        } catch (CharacterCodingException texteCorrect) {
            // Le chemin inverse est impossible : le texte n'a pas été encodé deux fois.
        }
        return texte;
    }

    // Java n'a pas de décodeur d'entités HTML. Cette table suffit au français ; une page quelconque demande une bibliothèque.
    static final Map<String, String> ENTITES = new HashMap<>();
    static {
        String[] table = ("amp & lt < gt > quot \" apos ' laquo « raquo » hellip … rsquo ’ euro € deg ° agrave à acirc â ccedil ç "
            + "eacute é egrave è ecirc ê euml ë icirc î iuml ï ocirc ô ugrave ù ucirc û uuml ü oelig œ Agrave À Acirc Â Ccedil Ç "
            + "Eacute É Egrave È Ecirc Ê Icirc Î Ocirc Ô Ucirc Û OElig Œ nbsp \u00a0").split(" ");
        for (int i = 0; i < table.length; i += 2) ENTITES.put(table[i], table[i + 1]);
    }

    static String entites(String texte) {
        return Pattern.compile("(?i)&(#x?[0-9a-f]+|\\w+);").matcher(texte).replaceAll(m -> {
            String nom = m.group(1);
            String valeur = ENTITES.getOrDefault(nom, m.group());
            if (nom.startsWith("#")) {
                try {
                    boolean hexa = nom.length() > 1 && Character.toLowerCase(nom.charAt(1)) == 'x';
                    valeur = Character.toString(hexa ? Integer.parseInt(nom.substring(2), 16) : Integer.parseInt(nom.substring(1)));
                } catch (IllegalArgumentException horsLimites) {
                    valeur = "\ufffd";
                }
            }
            return Matcher.quoteReplacement(valeur);
        });
    }

    static String extraireHtml(String source, Map<String, String> metas) {
        Matcher meta = Pattern.compile("<meta name=\"(date|equipe)\" content=\"([^\"]*)\"").matcher(source);
        while (meta.find()) metas.put(meta.group(1), entites(meta.group(2)));
        String texte = source.replaceAll("(?s)<!--.*?-->", "")
            .replaceAll("(?is)<(script|style|nav|header|footer|aside|form|noscript|template|head)\\b.*?</\\1\\s*>", "")
            .replaceAll("\\s+", " ");
        texte = Pattern.compile("(?i)<h([1-6])\\b[^>]*>(.*?)</h\\1>").matcher(texte).replaceAll(m ->
            "\n\n" + "#".repeat(Integer.parseInt(m.group(1))) + " " + Matcher.quoteReplacement(m.group(2)) + "\n\n");
        return entites(texte.replaceAll("(?i)<li\\b[^>]*>", "\n- ")
            .replaceAll("(?i)<tr\\b[^>]*>", "\n|").replaceAll("(?i)<t[dh]\\b[^>]*>", " ").replaceAll("(?i)</t[dh]>", " |")
            .replaceAll("(?i)</?(p|div|ul|ol|table|br|section|main|article|pre)\\b[^>]*>", "\n\n")
            .replaceAll("<[^>]+>", ""));
    }

    static String sansLignesVides(String texte) {
        return texte.replaceAll("^\n+|\n+$", "");
    }

    static String normaliser(String texte) {
        return sansLignesVides(Normalizer.normalize(texte, Normalizer.Form.NFC).replaceAll("\r\n?", "\n")
            .replaceAll("[\u200b\u200c\u200d\u2060\ufeff\u00ad]", "").replaceAll("[\u00a0\u202f\u2009]", " ")
            .replaceAll("[ \t]+(?=\n|$)", "").replaceAll("\n{3,}", "\n\n"));
    }

    static String entete(String texte, Map<String, String> metas) {
        List<String> lignes = List.of(texte.split("\n", -1));
        int fin = lignes.size() < 2 ? -1 : lignes.subList(1, lignes.size()).indexOf("---") + 1;
        if (!lignes.getFirst().equals("---") || fin < 1) return texte;
        for (String ligne : lignes.subList(1, fin)) {
            String[] paire = ligne.split(":\\s*", 2);
            if (paire.length == 2) metas.put(paire[0], paire[1]);
        }
        return sansLignesVides(String.join("\n", lignes.subList(fin + 1, lignes.size())));
    }

    static void controler(String texte) throws Refus {
        long perdus = texte.chars().filter(c -> c == '\ufffd').count();
        if (perdus > 0) throw new Refus("illisible", perdus + " caractères perdus");
        if (compter(texte) < MOTS_MIN) throw new Refus("trop_court", compter(texte) + " mots");
        for (Pattern motif : SECRETS) {
            Matcher m = motif.matcher(texte);
            if (m.find()) throw new Refus("secret", "ligne " + texte.substring(0, m.start()).split("\n", -1).length);
        }
    }

    static Document preparer(String source, byte[] octets) throws Refus {
        if (new String(octets, StandardCharsets.ISO_8859_1).isBlank()) throw new Refus("vide", "0 octet utile");
        int point = source.lastIndexOf('.');
        String extension = point > 0 ? source.substring(point).toLowerCase(Locale.ROOT) : "";
        if (!List.of(".md", ".txt", ".html").contains(extension)) {
            throw new Refus("format", (extension.isEmpty() ? "sans extension" : extension) + " : extraction nécessaire");
        }
        List<String> corrections = new ArrayList<>();
        Map<String, String> metas = new HashMap<>();
        String texte = decoder(octets, corrections);
        if (extension.equals(".html")) {
            texte = extraireHtml(texte, metas).lines().map(l -> l.replaceAll(" {2,}", " ").strip()).collect(Collectors.joining("\n"));
        }
        texte = entete(normaliser(texte), metas);
        controler(texte);
        Matcher titre = Pattern.compile("(?m)^# (.+)$").matcher(texte);
        return new Document(source, empreinte(octets), corrections, titre.find() ? titre.group(1) : source,
            metas.getOrDefault("date", ""), metas.getOrDefault("equipe", ""), texte);
    }

    // --- Doublons ---

    static Set<String> bardeaux(String texte) {
        List<String> mots = Pattern.compile("[\\p{L}\\p{N}]+").matcher(texte.toLowerCase(Locale.ROOT)).results().map(m -> m.group()).toList();
        Set<String> ensemble = new HashSet<>();
        for (int i = 0; i < Math.max(1, mots.size() - 4); i++) {
            ensemble.add(String.join(" ", mots.subList(i, Math.min(i + 5, mots.size()))));
        }
        return ensemble;
    }

    static List<Document> separerDoublons(List<Document> documents, List<Rejet> quarantaine) {
        List<Document> ordre = new ArrayList<>(documents);
        ordre.sort(Comparator.comparing(Document::date).reversed()
            .thenComparing(d -> d.source().length()).thenComparing(Document::source));
        Map<Document, Set<String>> gardes = new LinkedHashMap<>();
        suivant:
        for (Document document : ordre) {
            Set<String> ensemble = bardeaux(document.texte());
            for (var garde : gardes.entrySet()) {
                Document autre = garde.getKey();
                long communs = ensemble.stream().filter(garde.getValue()::contains).count();
                double ressemblance = (double) communs / (ensemble.size() + garde.getValue().size() - communs);
                if (ressemblance >= SEUIL) {
                    String motif = document.texte().equals(autre.texte()) ? "doublon" : "quasi_doublon";
                    quarantaine.add(new Rejet(document.source(), document.empreinte(), motif,
                        autre.source() + " à " + (int) (ressemblance * 100) + " %"));
                    continue suivant;
                }
            }
            gardes.put(document, ensemble);
        }
        return new ArrayList<>(gardes.keySet());
    }

    // --- Découpage ---

    static List<Bloc> blocs(String[] lignes) {
        List<Bloc> resultat = new ArrayList<>();
        int i = 0;
        while (i < lignes.length) {
            int debut = i;
            if (lignes[i].isBlank()) {
                i++;
            } else if (TITRE.matcher(lignes[i]).matches()) {
                resultat.add(new Bloc("titre", debut + 1, ++i));
            } else if (lignes[i].startsWith("```")) {
                do i++; while (i < lignes.length && !lignes[i].startsWith("```"));
                i = Math.min(i + 1, lignes.length);
                resultat.add(new Bloc("code", debut + 1, i));
            } else {
                while (i < lignes.length && !lignes[i].isBlank() && !TITRE.matcher(lignes[i]).matches() && !lignes[i].startsWith("```")) i++;
                resultat.add(new Bloc("texte", debut + 1, i));
            }
        }
        return resultat;
    }

    static final class Decoupeur {
        final Document document;
        final String[] lignes;
        final TreeMap<Integer, String> chemin = new TreeMap<>();
        final Map<String, Integer> dejaVus = new HashMap<>();
        final List<Map<String, Object>> fragments = new ArrayList<>();
        int debut, fin, mots;

        Decoupeur(Document document) {
            this.document = document;
            lignes = document.texte().split("\n", -1);
        }

        void fermer() {
            if (mots == 0) return;
            String titre = String.join(" > ", chemin.values());
            String texte = String.join("\n", Arrays.copyOfRange(lignes, debut - 1, fin));
            int rang = dejaVus.merge(titre + "\n" + texte, 1, Integer::sum);
            String identite = String.join("\n", document.source(), titre, String.valueOf(rang), texte);
            Map<String, Object> f = new LinkedHashMap<>();
            f.put("id", empreinte(identite.getBytes(StandardCharsets.UTF_8)).substring(0, 16));
            f.put("source", document.source());
            f.put("empreinte", document.empreinte());
            f.put("chaine", CHAINE);
            f.put("titre", titre);
            f.put("debut", debut);
            f.put("fin", fin);
            f.put("mots", mots);
            f.put("date", document.date());
            f.put("equipe", document.equipe());
            f.put("texte", texte);
            fragments.add(f);
            mots = 0;
        }

        List<Map<String, Object>> decouper() {
            for (Bloc bloc : blocs(lignes)) {
                if (bloc.nature().equals("titre")) {
                    fermer();
                    Matcher m = TITRE.matcher(lignes[bloc.debut() - 1]);
                    m.matches();
                    chemin.tailMap(m.group(1).length(), true).clear();
                    chemin.put(m.group(1).length(), m.group(2).strip());
                    continue;
                }
                int total = compter(String.join(" ", Arrays.copyOfRange(lignes, bloc.debut() - 1, bloc.fin())));
                if (mots > 0 && mots + total > MOTS_MAX) fermer();
                if (mots == 0) debut = bloc.debut();
                fin = bloc.fin();
                mots += total;
            }
            fermer();
            return fragments;
        }
    }

    // --- Sorties ---

    static void ecrire(Path chemin, String contenu) throws IOException {
        Path provisoire = chemin.resolveSibling(chemin.getFileName() + ".tmp");
        Files.writeString(provisoire, contenu);
        Files.move(provisoire, chemin, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
    }

    static void ecrireLignes(Path chemin, List<?> elements) throws IOException {
        StringBuilder contenu = new StringBuilder();
        for (Object element : elements) contenu.append(JSON.writeValueAsString(element)).append('\n');
        ecrire(chemin, contenu.toString());
    }

    static Bilan ingerer(Map<String, byte[]> entrees, Path sortie) throws IOException {
        List<Document> documents = new ArrayList<>();
        List<Rejet> quarantaine = new ArrayList<>();
        for (var entree : entrees.entrySet()) {
            try {
                documents.add(preparer(entree.getKey(), entree.getValue()));
            } catch (Refus refus) {
                quarantaine.add(new Rejet(entree.getKey(), empreinte(entree.getValue()), refus.getMessage(), refus.detail));
            }
        }
        List<Document> gardes = separerDoublons(documents, quarantaine);
        gardes.sort(Comparator.comparing(Document::source));
        quarantaine.sort(Comparator.comparing(Rejet::source));

        Path textes = Files.createDirectories(sortie.resolve("textes"));
        List<Object> fragments = new ArrayList<>(), lignages = new ArrayList<>();
        for (Document d : gardes) {
            var nouveaux = new Decoupeur(d).decouper();
            fragments.addAll(nouveaux);
            ecrire(textes.resolve(d.source()), d.texte());
            Map<String, Object> lignage = new LinkedHashMap<>();
            lignage.put("source", d.source());
            lignage.put("empreinte", d.empreinte());
            lignage.put("chaine", CHAINE);
            lignage.put("corrections", d.corrections());
            lignage.put("titre", d.titre());
            lignage.put("date", d.date());
            lignage.put("equipe", d.equipe());
            lignage.put("mots", compter(d.texte()));
            lignage.put("fragments", nouveaux.size());
            lignages.add(lignage);
        }
        Set<String> attendus = gardes.stream().map(Document::source).collect(Collectors.toSet());
        try (var fichiers = Files.list(textes)) {
            for (Path f : fichiers.toList()) if (!attendus.contains(f.getFileName().toString())) Files.delete(f);
        }
        ecrireLignes(sortie.resolve("documents.jsonl"), lignages);
        ecrireLignes(sortie.resolve("quarantaine.jsonl"), quarantaine);
        ecrireLignes(sortie.resolve("fragments.jsonl"), fragments);
        return new Bilan(quarantaine.stream().map(Rejet::source).collect(Collectors.toSet()), gardes.size(), fragments.size());
    }

    // --- Au fil de l'eau ---

    static boolean valide(JsonNode m) {
        if (m == null || !m.path("id").isTextual() || !m.path("version").isInt() || !m.path("source").isTextual()
            || !m.get("source").asText().matches("[A-Za-z0-9][A-Za-z0-9._-]*")) return false;
        String action = m.path("action").asText();
        if (action.equals("suppression")) return true;
        try {
            Base64.getDecoder().decode(m.path("contenu").asText());
            return action.equals("depot") && m.path("contenu").isTextual();
        } catch (IllegalArgumentException base64) {
            return false;
        }
    }

    static Bilan recalculer(Map<String, Depot> depot, Path sortie) throws IOException {
        Map<String, byte[]> entrees = new LinkedHashMap<>();
        depot.forEach((source, d) -> {
            if (d.action().equals("depot")) entrees.put(source, Base64.getDecoder().decode(d.contenu()));
        });
        return ingerer(entrees, sortie);
    }

    static void suivre(Path sortie, PrintStream ecran) throws IOException {
        Files.createDirectories(sortie);
        Path chemin = sortie.resolve("depot.json");
        Map<String, Depot> depot = new TreeMap<>();
        if (Files.exists(chemin)) {
            JSON.readTree(Files.readString(chemin)).properties().forEach(e -> depot.put(e.getKey(), new Depot(
                e.getValue().get("version").asInt(), e.getValue().get("action").asText(), e.getValue().get("contenu").asText())));
        }
        recalculer(depot, sortie); // Répare une sortie laissée incomplète par un arrêt brutal.
        BufferedReader flux = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        for (String ligne = flux.readLine(); ligne != null; ligne = flux.readLine()) {
            JsonNode m;
            try {
                m = JSON.readTree(ligne);
            } catch (IOException pasDuJson) {
                m = null;
            }
            Map<String, Object> reponse = new LinkedHashMap<>();
            if (!valide(m)) {
                reponse.put("id", null);
                reponse.put("resultat", "invalide");
            } else {
                String source = m.get("source").asText(), action = m.get("action").asText();
                int version = m.get("version").asInt();
                int connue = depot.containsKey(source) ? depot.get(source).version() : -1;
                String resultat = version < connue ? "ancien" : "deja_vu";
                if (version > connue) {
                    depot.put(source, new Depot(version, action, m.path("contenu").asText()));
                    ecrire(chemin, JSON.writeValueAsString(depot));
                    Bilan bilan = recalculer(depot, sortie);
                    resultat = action.equals("suppression") ? "supprime" : bilan.refus().contains(source) ? "quarantaine" : "ingere";
                }
                reponse.put("id", m.get("id").asText());
                reponse.put("resultat", resultat);
            }
            ecran.println(JSON.writeValueAsString(reponse));
        }
    }

    public static void main(String[] arguments) throws IOException {
        PrintStream ecran = new PrintStream(System.out, true, StandardCharsets.UTF_8);
        if (arguments.length >= 3 && arguments[0].equals("dossier")) {
            Map<String, byte[]> entrees = new TreeMap<>();
            for (int i = 2; i < arguments.length; i++) {
                try (var fichiers = Files.list(Path.of(arguments[i]))) {
                    for (Path f : fichiers.filter(Files::isRegularFile).toList()) entrees.put(f.getFileName().toString(), Files.readAllBytes(f));
                }
            }
            Bilan bilan = ingerer(entrees, Path.of(arguments[1]));
            ecran.printf("{\"documents\": %d, \"fragments\": %d, \"quarantaine\": %d}%n", bilan.documents(), bilan.fragments(), bilan.refus().size());
        } else if (arguments.length == 2 && arguments[0].equals("messages")) {
            suivre(Path.of(arguments[1]), ecran);
        } else {
            System.err.println("Usage : ingerer dossier <sortie> <entrée>... | ingerer messages <sortie>");
            System.exit(1);
        }
    }
}
