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
                java.nio.file.Path.of("/opt/keycloak/providers/gate.jar"));
            var sha = java.security.MessageDigest.getInstance("SHA-256");
            System.out.println("HX-GATE " + java.util.HexFormat.of().formatHex(sha.digest(bytes)));
        } catch (Exception e) {
            throw new ExceptionInInitializerError("gate-receipt");
        }
    }

    public static void authorize(KeycloakSession session) {
        var ctx = session.getContext();
        var request = ctx.getHttpRequest();
        String route = ctx.getUri().getRequestUri().getRawPath();
        String ticket = ctx.getRequestHeaders().getHeaderString("X-Fixture-Ticket");
        var em = session.getProvider(JpaConnectionProvider.class).getEntityManager();
        if (ticket == null || em.createNativeQuery("""
            select 1 from hx_request q, hx_scope s where ticket=?1 and entered is null
              and s.route=?2 and ((q.path='removal' and ?3='DELETE')
              or (q.path='witnessed-re-add' and ?3='PUT'))
            """).setParameter(1, ticket).setParameter(2, route)
                .setParameter(3, request.getHttpMethod()).getResultList().size() != 1)
            throw new ForbiddenException();
    }

    /** Bind the resumed login request to its own JPA transaction before authentication. */
    public static void loginTransaction(KeycloakSession session) {
        var em = session.getProvider(JpaConnectionProvider.class).getEntityManager();
        if (em.createNativeQuery("""
            update hx_request set request_tx=txid_current()
            where ticket=?1 and path='login-post' and released and request_tx is null
            """).setParameter(1, ticket(session)).executeUpdate() != 1)
            throw new IllegalStateException("login-request-transaction");
    }

    public static String ticket(KeycloakSession session) {
        String saved = session.getAttribute("hx", String.class);
        return saved != null ? saved : session.getContext().getRequestHeaders().getHeaderString("X-Fixture-Ticket");
    }

    /** Exercise a separate JPA write after a successful authoritative commit. */
    public static void dispatch(EventStoreProvider store, AdminEvent event, boolean details,
                                KeycloakSession session) {
        String key = ticket(session);
        if (!"split".equals(session.getContext().getRequestHeaders().getHeaderString("X-Fixture-Mode"))) {
            store.onEvent(event, details);
            return;
        }
        var factory = session.getKeycloakSessionFactory();
        var realmId = session.getContext().getRealm().getId();
        session.getTransactionManager().enlistAfterCompletion(new AbstractKeycloakTransaction() {
            @Override protected void commitImpl() {
                // Wait for the worker so teardown and the request outcome include the write.
                try (var worker = java.util.concurrent.Executors.newSingleThreadExecutor()) {
                    worker.submit(() -> KeycloakModelUtils.runJobInTransaction(factory, next -> {
                        next.getContext().setRealm(next.realms().getRealm(realmId));
                        next.setAttribute("hx", key);
                        next.getProvider(EventStoreProvider.class).onEvent(event, details);
                    })).get();
                } catch (InterruptedException interrupted) {
                    Thread.currentThread().interrupt();
                    throw new IllegalStateException("interrupted");
                } catch (java.util.concurrent.ExecutionException failure) {
                    throw new IllegalStateException("dispatch");
                }
            }
            @Override protected void rollbackImpl() {}
        });
    }
}
