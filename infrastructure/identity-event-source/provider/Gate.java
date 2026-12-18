package fixture;

import jakarta.ws.rs.ForbiddenException;
import org.keycloak.models.*;
import org.keycloak.models.utils.KeycloakModelUtils;
import org.keycloak.events.EventStoreProvider;
import org.keycloak.events.admin.AdminEvent;
import org.keycloak.connections.jpa.JpaConnectionProvider;

/** Loaded by Quarkus. Limit the disposable realm-management client at AdminRoot. */
public final class Gate {
    static {
        try {
            var bytes = java.nio.file.Files.readAllBytes(
                java.nio.file.Path.of(Gate.class.getProtectionDomain().getCodeSource().getLocation().toURI()));
            // Include even lazily resolved hook receipts in the first seal.
            for (String name : new String[] {
                "org.keycloak.services.resources.admin.UserResource",
                "org.keycloak.services.resources.admin.AdminEventBuilder",
                "org.keycloak.services.resources.LoginActionsService",
                "org.keycloak.protocol.oidc.endpoints.LogoutEndpoint",
                "org.keycloak.protocol.oidc.endpoints.AuthorizationEndpoint",
                "org.keycloak.events.jpa.JpaEventStoreProvider"
            }) Class.forName(name, false, Gate.class.getClassLoader());
            var sha = java.security.MessageDigest.getInstance("SHA-256");
            System.out.println("HX-GATE " + java.util.HexFormat.of().formatHex(sha.digest(bytes)));
        } catch (Exception e) {
            throw new ExceptionInInitializerError("gate-receipt");
        }
    }

    public static void authorize(KeycloakSession session) {
        var ctx = session.getContext();
        var request = ctx.getHttpRequest();
        if (request == null || ctx.getRequestHeaders() == null) throw new ForbiddenException();
        String route = ctx.getUri().getRequestUri().getRawPath();
        String ticket = ctx.getRequestHeaders().getHeaderString("X-Fixture-Ticket");
        var em = session.getProvider(JpaConnectionProvider.class).getEntityManager();
        if (ticket == null || em.createNativeQuery("""
            select 1 from hx_request q, hx_scope s where ticket=?1 and entered is null and not finished
              and s.route=?2 and ((q.path='removal' and ?3='DELETE')
              or (q.path='witnessed-re-add' and ?3='PUT'))
            """).setParameter(1, ticket).setParameter(2, route)
                .setParameter(3, request.getHttpMethod()).getResultList().size() != 1)
            throw new ForbiddenException();
    }

    // A nested error transaction may use a different session on the same HTTP
    // request. Never accept a bare header at the retained-write boundary.
    private static final java.util.Map<String, Object> requests = new java.util.concurrent.ConcurrentHashMap<>();

    public static String ticket(KeycloakSession session) {
        var ctx = session.getContext();
        if (ctx.getHttpRequest() == null || ctx.getRequestHeaders() == null) return null;
        return ctx.getRequestHeaders().getHeaderString("X-Fixture-Ticket");
    }

    public static void bind(KeycloakSession session, String path) {
        String key = ticket(session);
        var headers = session.getContext().getRequestHeaders();
        if (key == null || requests.putIfAbsent(key, headers) != null)
            throw new ForbiddenException();
        try {
            session.getTransactionManager().enlistAfterCompletion(new AbstractKeycloakTransaction() {
                @Override protected void commitImpl() { requests.remove(key); }
                @Override protected void rollbackImpl() { requests.remove(key); }
            });
        } catch (RuntimeException failure) {
            requests.remove(key, headers);
            throw failure;
        }
        if (!path.endsWith("-post")) return;
        var em = session.getProvider(JpaConnectionProvider.class).getEntityManager();
        if (em.createNativeQuery("""
            update hx_request set request_tx=txid_current()
            where ticket=?1 and path=?2 and released and not finished and request_tx is null
            """).setParameter(1, key).setParameter(2, path).executeUpdate() != 1)
            throw new IllegalStateException("request-transaction");
    }

    public static String active(KeycloakSession session) {
        String saved = session.getAttribute("hx", String.class);
        if (saved != null) return saved;
        String key = ticket(session);
        return key != null && requests.get(key) == session.getContext().getRequestHeaders() ? key : null;
    }

    /** Exercise a separate JPA write after a successful authoritative commit. */
    public static void dispatch(EventStoreProvider store, AdminEvent event, boolean details,
                                KeycloakSession session) {
        String key = active(session);
        if (key == null || session.getProvider(JpaConnectionProvider.class).getEntityManager()
                .createNativeQuery("select 1 from hx_request join hx_fault using(op) "
                    + "where ticket=?1 and mode='pause' and released and not finished")
                .setParameter(1, key).getResultList().isEmpty()) {
            store.onEvent(event, details);
            return;
        }
        var factory = session.getKeycloakSessionFactory();
        var realmId = event.getRealmId();
        if (realmId == null || session.getContext().getRealm() == null
                || !realmId.equals(session.getContext().getRealm().getId())) throw new ForbiddenException();
        session.getTransactionManager().enlistAfterCompletion(new AbstractKeycloakTransaction() {
            @Override protected void commitImpl() {
                // Wait for the worker so teardown and the request outcome include the write.
                var worker = java.util.concurrent.Executors.newSingleThreadExecutor();
                try {
                    worker.submit(() -> KeycloakModelUtils.runJobInTransaction(factory, next -> {
                        next.getProvider(JpaConnectionProvider.class).getEntityManager()
                            .createNativeQuery("set local lock_timeout='30s'").executeUpdate();
                        var realm = next.realms().getRealm(realmId);
                        if (realm == null) throw new ForbiddenException();
                        next.getContext().setRealm(realm);
                        next.setAttribute("hx", key);
                        next.getProvider(EventStoreProvider.class).onEvent(event, details);
                    })).get(35, java.util.concurrent.TimeUnit.SECONDS);
                } catch (InterruptedException interrupted) {
                    Thread.currentThread().interrupt();
                    throw new IllegalStateException("interrupted");
                } catch (java.util.concurrent.ExecutionException | java.util.concurrent.TimeoutException failure) {
                    throw new IllegalStateException("dispatch");
                } finally {
                    worker.shutdownNow();
                    worker.close(); // Java 21 waits for termination and restores interruptions.
                }
            }
            @Override protected void rollbackImpl() {}
        });
    }
}
