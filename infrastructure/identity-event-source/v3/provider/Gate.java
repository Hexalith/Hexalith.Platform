package fixture;

import jakarta.ws.rs.ForbiddenException;
import java.sql.DriverManager;
import java.sql.Connection;
import java.util.UUID;
import org.keycloak.sessions.AuthenticationSessionModel;
import org.keycloak.services.managers.AuthenticationSessionManager;
import org.keycloak.util.JsonSerialization;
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

    private static Connection open() throws Exception {
        return DriverManager.getConnection(System.getenv("KC_DB_URL"),
            System.getenv("KC_DB_USERNAME"), System.getenv("KC_DB_PASSWORD"));
    }

    private static jakarta.persistence.EntityManager manager(KeycloakSession s) {
        return s.getProvider(JpaConnectionProvider.class).getEntityManager();
    }

    public static void authorize(KeycloakSession session) throws Exception {
        var ctx = session.getContext();
        if (ctx.getHttpRequest() == null || ctx.getRequestHeaders() == null) throw new ForbiddenException();
        String verb = ctx.getHttpRequest().getHttpMethod();
        String permit = ctx.getRequestHeaders().getHeaderString("X-Fixture-Permit");
        if (permit == null) throw new ForbiddenException();
        try (var db = open(); var use = db.prepareStatement("""
                delete from hx_permit using hx_scope where secret=? and verb=? and route=?
                """)) {
            use.setString(1, permit);
            use.setString(2, verb);
            use.setString(3, ctx.getUri().getRequestUri().getRawPath());
            if (use.executeUpdate() != 1) throw new ForbiddenException();
        }
        if ("GET".equals(verb)) {
            // The one-use recovery permit starts only the outbox worker.
            // Never route it through a second membership command.
            worker(session.getKeycloakSessionFactory(), "retry");
            throw new jakarta.ws.rs.WebApplicationException(jakarta.ws.rs.core.Response.noContent().build());
        }
        if (!"DELETE".equals(verb) && !"PUT".equals(verb)) throw new ForbiddenException();
    }

    private static String binding(AuthenticationSessionModel auth, String path) throws Exception {
        String code = auth.getAuthNote("active_code");
        if (code == null || code.isEmpty()) throw new ForbiddenException();
        String state = String.join("\n", auth.getRealm().getId(), path, auth.getParentSession().getId(),
            auth.getClient().getId(), auth.getTabId(), code);
        return java.util.HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256")
            .digest(state.getBytes(java.nio.charset.StandardCharsets.UTF_8)));
    }

    private static String one(jakarta.ws.rs.core.MultivaluedMap<String,String> params, String name) {
        if (params.get(name) == null || params.get(name).size() != 1) throw new ForbiddenException();
        return params.getFirst(name);
    }

    // Use Keycloak's verified cookie, exact client, tab and active code.
    // The browser receives no fixture identifier and cannot nominate a generation.
    private static String recover(KeycloakSession session, String path) throws Exception {
        var ctx = session.getContext();
        var query = ctx.getUri().getQueryParameters();
        var realm = ctx.getRealm();
        var client = session.clients().getClientByClientId(realm, one(query, "client_id"));
        if (client == null) throw new ForbiddenException();
        var auth = new AuthenticationSessionManager(session)
            .getCurrentAuthenticationSession(realm, client, one(query, "tab_id"));
        var fields = path.equals("login-post") ? query : ctx.getHttpRequest().getDecodedFormParameters();
        if (auth == null || !one(fields, "session_code").equals(auth.getAuthNote("active_code")))
            throw new ForbiddenException();
        String proof = binding(auth, path);
        if (!proof.equals(auth.getAuthNote("hx-proof"))) throw new ForbiddenException();
        return proof;
    }

    public static void issue(KeycloakSession session) throws Exception {
        var auth = session.getContext().getAuthenticationSession();
        if (auth == null) return; // A rejected RP request issues no continuation.
        String path = session.getAttribute("hx-path", String.class);
        String proof = binding(auth, path + "-post");
        auth.setAuthNote("hx-proof", proof);
        if (manager(session).createNativeQuery("""
                with bound as (
                  update hx_request set binding=?1 where ticket=?2 and binding is null and released returning op
                ) insert into hx_continuation(op,binding,generation,started,issued)
                  select op,?1,generation,started,txid_current() from bound join hx_op using(op)
                """).setParameter(1, proof).setParameter(2, active(session)).executeUpdate() != 1)
            throw new ForbiddenException();
    }

    // Nested error transactions inherit only the same active HTTP request.
    private static final java.util.Map<Object,String> requests = java.util.Collections.synchronizedMap(
        new java.util.IdentityHashMap<>());

    private static String active(KeycloakSession session) {
        String key = session.getAttribute("hx", String.class);
        return key != null ? key : requests.get(session.getContext().getRequestHeaders());
    }

    private static void receipt(KeycloakSession session, String key, String phase) throws Exception {
        manager(session).createNativeQuery("select hx_receipt(?1,?2)")
            .setParameter(1,key).setParameter(2,phase).getSingleResult();
    }

    public static void enter(KeycloakSession session, String path) throws Exception {
        String key = UUID.randomUUID().toString();
        var ctx = session.getContext();
        String realmId = ctx.getRealm() == null ? null : ctx.getRealm().getId();
        if (realmId == null) throw new IllegalStateException("unknown-realm");
        try (var db = open();
             var scope = db.prepareStatement("select 1 from hx_fence where realm=?");
             var call = db.prepareStatement("select hx_enter(?,?,?,?)");
             var wait = db.prepareStatement("""
                select coalesce(mode,'normal') from hx_request left join hx_fault using(op)
                where ticket=? and released
                """)) {
            scope.setString(1, realmId);
            try (var found = scope.executeQuery()) {
                if (!found.next()) throw new IllegalStateException("unknown-realm");
            }
            try {
                call.setString(1, key);
                call.setString(2, path);
                call.setString(3, realmId);
                call.setString(4, path.endsWith("-post") ? recover(session, path) : null);
                call.execute();
            } catch (ForbiddenException failure) {
                if (!path.endsWith("-post")) throw failure;
                db.createStatement().execute("insert into hx_refusal values(txid_current())");
                throw failure;
            } catch (java.sql.SQLException failure) {
                if (!path.endsWith("-post") || !"P0002".equals(failure.getSQLState())) throw failure;
                db.createStatement().execute("insert into hx_refusal values(txid_current())");
                throw new ForbiddenException();
            }
            wait.setString(1, key);
            String mode = null;
            for (int i = 0; i < 1500; i++) {
                try (var rows = wait.executeQuery()) {
                    if (rows.next()) { mode = rows.getString(1); break; }
                }
                try { Thread.sleep(20); }
                catch (InterruptedException e) { Thread.currentThread().interrupt(); throw e; }
            }
            if (mode == null) throw new IllegalStateException("entry-timeout");
            var headers = ctx.getRequestHeaders();
            if (headers == null || requests.putIfAbsent(headers, key) != null) throw new ForbiddenException();
            try {
                session.getTransactionManager().enlistAfterCompletion(new AbstractKeycloakTransaction() {
                    @Override protected void commitImpl() { requests.remove(headers); }
                    @Override protected void rollbackImpl() { requests.remove(headers); }
                });
            } catch (RuntimeException failure) {
                requests.remove(headers);
                throw failure;
            }
            session.setAttribute("hx", key);
            session.setAttribute("hx-path", path);
            session.setAttribute("hx-mode", mode);
            receipt(session, key, "request");
            if ("deny".equals(mode)) {
                session.getTransactionManager().setRollbackOnly();
                throw new ForbiddenException();
            }
        }
    }

    public static void retain(KeycloakSession session, String id, String realm, String stream) throws Exception {
        String key = active(session);
        if (key == null) return; // The inventory still sees and refuses unjoined records.
        receipt(session, key, session.getAttributeOrDefault("hx-worker", "event"));
        if (manager(session).createNativeQuery("""
            insert into hx_join(native,op,tx,realm,stream)
            select ?1,op,txid_current(),realm,?4 from hx_request,hx_fence
            where ticket=?2 and realm=?3 and released and
              ((?4='admin' and path in ('removal','witnessed-re-add'))
                or (?4='user' and path in ('login-post','logout-post','logout')))
            """).setParameter(1,id).setParameter(2,key).setParameter(3,realm)
                .setParameter(4,stream).executeUpdate() != 1)
            throw new IllegalStateException("unregistered");
    }

    public static void dispatch(EventStoreProvider store, AdminEvent event, boolean details,
                                KeycloakSession session) throws Exception {
        String mode = session.getAttribute("hx-mode", String.class);
        if (!"pause".equals(mode)) store.onEvent(event, details);
        if (!"pause".equals(mode) && !"secondary".equals(mode)) return;
        if (!details || !session.getContext().getRealm().getId().equals(event.getRealmId()))
            throw new ForbiddenException();
        var saved = new AdminEvent(event);
        if ("secondary".equals(mode)) saved.setId(UUID.randomUUID().toString());
        // Keycloak exposes getResourceId() as a derived, read-only property.
        // Preserve the resource path and only serialize fields it can restore.
        com.fasterxml.jackson.databind.node.ObjectNode payload = JsonSerialization.mapper.valueToTree(saved);
        payload.remove("resourceId");
        manager(session).createNativeQuery("insert into hx_retry values(?1,?2,txid_current(),null)")
            .setParameter(1,active(session)).setParameter(2,JsonSerialization.writeValueAsString(payload))
            .executeUpdate();
        var factory = session.getKeycloakSessionFactory();
        session.getTransactionManager().enlistAfterCompletion(new AbstractKeycloakTransaction() {
            @Override protected void commitImpl() { worker(factory,"delivery"); }
            @Override protected void rollbackImpl() {}
        });
    }

    private static void worker(KeycloakSessionFactory factory, String phase) {
        try (var executor = java.util.concurrent.Executors.newSingleThreadExecutor()) {
            executor.submit(() -> KeycloakModelUtils.runJobInTransaction(factory, next -> {
                var em = manager(next);
                em.createNativeQuery("set local lock_timeout='90s'").executeUpdate();
                var row = (Object[])em.createNativeQuery("""
                    select ticket,payload,realm from hx_retry cross join hx_fence
                    where delivered is null for update of hx_retry
                    """).getSingleResult();
                var realm = next.realms().getRealm((String)row[2]);
                if (realm == null) throw new ForbiddenException();
                next.getContext().setRealm(realm);
                next.setAttribute("hx", row[0]);
                next.setAttribute("hx-worker", phase);
                try {
                    var event = JsonSerialization.readValue((String)row[1], AdminEvent.class);
                    if (!realm.getId().equals(event.getRealmId())) throw new ForbiddenException();
                    next.getProvider(EventStoreProvider.class).onEvent(event, true);
                } catch (java.io.IOException e) {
                    throw new IllegalStateException("payload");
                }
                if (em.createNativeQuery("update hx_retry set delivered=txid_current() where ticket=?1 and delivered is null")
                    .setParameter(1,row[0]).executeUpdate() != 1) throw new IllegalStateException("retry");
            })).get(100, java.util.concurrent.TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("interrupted");
        } catch (Exception failure) {
            throw new IllegalStateException("delivery");
        }
    }
}
