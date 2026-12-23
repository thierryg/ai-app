import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Executors;
import java.util.concurrent.Semaphore;
import java.util.concurrent.ThreadLocalRandom;
import java.util.concurrent.atomic.AtomicInteger;

/** Client résilient : délai, reprise avec attente dispersée, disjoncteur et concurrence limitée. */
public final class Client {
    private static final long ATTENTE_MAXIMALE = 5000;
    private static final ObjectMapper JSON = new ObjectMapper();

    private enum Resultat { REUSSIE, ECHOUEE, REFUSEE }

    private record Reponse(int code, long minimum) {}

    /** Fermé : tout passe. Ouvert : rien ne passe. Après le repos, un seul essai décide de la suite. */
    private static final class Disjoncteur {
        private final int seuil;
        private final long repos;
        private int echecs;
        private boolean ouvert;
        private boolean essai;
        private long depuis;

        Disjoncteur(int seuil, long reposMs) {
            this.seuil = seuil;
            this.repos = Duration.ofMillis(reposMs).toNanos();
        }

        synchronized boolean autoriser() {
            if (!ouvert) return true;
            if (essai || System.nanoTime() - depuis < repos) return false;
            essai = true;
            return true;
        }

        synchronized void signaler(boolean succes) {
            if (succes) {
                echecs = 0;
                ouvert = false;
            } else {
                echecs++;
                if (essai || (!ouvert && echecs >= seuil)) {
                    ouvert = true;
                    depuis = System.nanoTime();
                }
            }
            essai = false;
        }
    }

    // Sans exécuteur explicite, HttpClient crée ses propres threads système, un par réponse simultanée.
    private final HttpClient http = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1)
            .executor(Executors.newVirtualThreadPerTaskExecutor()).build();
    private final String base = System.getenv("LLM_BASE_URL");
    private final int essais = reglage("ESSAIS", 3);
    private final long attente = reglage("ATTENTE_MS", 100);
    private final Duration delai = Duration.ofMillis(reglage("DELAI_MS", 10000));
    private final Disjoncteur disjoncteur = new Disjoncteur(reglage("SEUIL", 5), reglage("REPOS_MS", 1000));
    private final AtomicInteger tentatives = new AtomicInteger();

    private static int reglage(String nom, int defaut) {
        var valeur = System.getenv(nom);
        return valeur == null || valeur.isEmpty() ? defaut : Integer.parseInt(valeur);
    }

    private static boolean passagere(int code) {
        return code == 0 || code == 429 || code >= 500;
    }

    /** Un seul essai. Le code 0 signifie que le serveur n'a pas répondu. */
    private Reponse appeler(String question) throws InterruptedException {
        try {
            var modele = System.getenv().getOrDefault("LLM_MODEL", "faux-llm-1");
            var corps = JSON.writeValueAsString(Map.of("model", modele,
                    "messages", List.of(Map.of("role", "user", "content", question))));
            var requete = HttpRequest.newBuilder(URI.create(base + "/chat/completions")).timeout(delai)
                    .header("Content-Type", "application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(corps, StandardCharsets.UTF_8));
            var cle = System.getenv("LLM_API_KEY");
            if (cle != null && !cle.isEmpty()) requete.header("Authorization", "Bearer " + cle);
            var reponse = http.send(requete.build(), HttpResponse.BodyHandlers.discarding());
            var minimum = reponse.headers().firstValue("Retry-After")
                    .filter(v -> v.matches("\\d{1,6}")).map(Long::parseLong).orElse(0L);
            return new Reponse(reponse.statusCode(), minimum * 1000);
        } catch (IOException erreur) {
            return new Reponse(0, 0);
        }
    }

    private Resultat demander(String question) throws InterruptedException {
        for (int essai = 1; ; essai++) {
            if (!disjoncteur.autoriser()) return Resultat.REFUSEE;
            tentatives.incrementAndGet();
            var reponse = appeler(question);
            disjoncteur.signaler(!passagere(reponse.code()));
            if (reponse.code() == 200) return Resultat.REUSSIE;
            if (!passagere(reponse.code()) || essai >= essais) return Resultat.ECHOUEE;
            double plein = Math.min(attente * Math.pow(2, essai - 1), ATTENTE_MAXIMALE);
            long dispersee = (long) Math.ceil(plein * ThreadLocalRandom.current().nextDouble(0.5, 1));
            Thread.sleep(Math.max(reponse.minimum(), dispersee));
        }
    }

    public static void main(String[] args) throws Exception {
        int nombre = args.length == 1 && args[0].matches("\\d{1,9}") ? Integer.parseInt(args[0]) : 0;
        var base = System.getenv("LLM_BASE_URL");
        if (base == null || base.isEmpty() || nombre < 1) {
            System.err.println("erreur : usage : LLM_BASE_URL=http://hote/v1 client nombre");
            System.exit(2);
        }
        var client = new Client();
        var bilan = new EnumMap<Resultat, AtomicInteger>(Resultat.class);
        for (var r : Resultat.values()) bilan.put(r, new AtomicInteger());
        long debut = System.nanoTime();
        long intervalle = Duration.ofMillis(reglage("INTERVALLE_MS", 0)).toNanos();
        // Un thread virtuel par requête, presque gratuit. Le sémaphore, équitable, fixe la concurrence.
        var places = new Semaphore(reglage("CONCURRENCE", 4), true);
        try (var executeur = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int rang = 0; rang < nombre; rang++) {
                places.acquire();
                long reste = debut + rang * intervalle - System.nanoTime();
                if (reste > 0) Thread.sleep(Duration.ofNanos(reste));
                var question = "requête " + (rang + 1);
                executeur.submit(() -> {
                    try {
                        return bilan.get(client.demander(question)).incrementAndGet();
                    } finally {
                        places.release();
                    }
                });
            }
        }
        System.out.printf("reussies=%s echouees=%s refusees=%s tentatives=%s%n", bilan.get(Resultat.REUSSIE),
                bilan.get(Resultat.ECHOUEE), bilan.get(Resultat.REFUSEE), client.tentatives);
        System.exit(bilan.get(Resultat.REUSSIE).get() == nombre ? 0 : 1);
    }
}
