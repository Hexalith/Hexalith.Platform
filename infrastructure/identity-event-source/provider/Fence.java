package hx;

import java.lang.instrument.ClassFileTransformer;
import java.lang.instrument.Instrumentation;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.ProtectionDomain;
import java.sql.DriverManager;
import java.util.HexFormat;
import java.util.Map;
import org.objectweb.asm.*;
import static org.objectweb.asm.Opcodes.*;

/** Disposable instrumentation of the exact 26.6.4 methods. No server replacement or listener. */
public final class Fence implements ClassFileTransformer {
    private static final String OIDC = "org/keycloak/protocol/oidc/endpoints/";
    private static final Map<String, Map<String, String>> hooks = Map.of(
        "org/keycloak/services/resources/admin/AdminRoot", Map.of("getRealmsAdmin", "authorize"),
        "org/keycloak/services/resources/admin/AdminEventBuilder", Map.of("send", "dispatch"),
        "org/keycloak/services/resources/admin/UserResource",
            Map.of("removeMembership", "removal", "joinGroup", "witnessed-re-add"),
        OIDC + "AuthorizationEndpoint", Map.of("buildGet", "login"),
        "org/keycloak/services/resources/LoginActionsService", Map.of("authenticateForm", "login-post"),
        OIDC + "LogoutEndpoint", Map.of("logout", "logout", "logoutConfirmAction", "logout-post"),
        "org/keycloak/events/jpa/JpaEventStoreProvider", Map.of("onEvent", "retain"));

    public static void premain(String args, Instrumentation inst) throws Exception {
        var path = Path.of(Fence.class.getProtectionDomain().getCodeSource().getLocation().toURI());
        System.out.println("HX-LOADED " + sha256(Files.readAllBytes(path)));
        Class.forName("org.postgresql.Driver");
        inst.addTransformer(new Fence());
    }

    private static String sha256(byte[] bytes) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
    }

    @Override public byte[] transform(ClassLoader loader, String owner, Class<?> old,
                                      ProtectionDomain domain, byte[] bytes) {
        if (owner == null || !hooks.containsKey(owner)) return null;
        var writer = new ClassWriter(ClassWriter.COMPUTE_MAXS);
        new ClassReader(bytes).accept(new ClassVisitor(ASM9, writer) {
            @Override public MethodVisitor visitMethod(int flags, String name, String desc,
                                                        String signature, String[] errors) {
                var method = super.visitMethod(flags, name, desc, signature, errors);
                String path = hooks.get(owner).get(name);
                if ("dispatch".equals(path)) {
                    return new MethodVisitor(ASM9, method) {
                        @Override public void visitMethodInsn(int opcode, String target, String called,
                                                              String signature, boolean iface) {
                            if (target.equals("org/keycloak/events/EventStoreProvider") && called.equals("onEvent")) {
                                visitVarInsn(ALOAD, 0);
                                visitFieldInsn(GETFIELD, owner, "session", "Lorg/keycloak/models/KeycloakSession;");
                                super.visitMethodInsn(INVOKESTATIC, "fixture/Gate", "dispatch",
                                    "(Lorg/keycloak/events/EventStoreProvider;Lorg/keycloak/events/admin/AdminEvent;"
                                    + "ZLorg/keycloak/models/KeycloakSession;)V", false);
                            } else super.visitMethodInsn(opcode, target, called, signature, iface);
                        }
                    };
                }
                if (path == null || (flags & ACC_PUBLIC) == 0
                        || (name.equals("logout") && desc.startsWith("()"))) return method;
                return new MethodVisitor(ASM9, method) {
                    @Override public void visitCode() {
                        super.visitCode();
                        visitVarInsn(ALOAD, 0);
                        visitFieldInsn(GETFIELD, owner, "session", "Lorg/keycloak/models/KeycloakSession;");
                        if (path.equals("authorize")) {
                            visitMethodInsn(INVOKESTATIC, "fixture/Gate", "authorize",
                                "(Lorg/keycloak/models/KeycloakSession;)V", false);
                            return;
                        }
                        visitMethodInsn(INVOKESTATIC, "fixture/Gate", path.equals("retain") ? "active" : "ticket",
                            "(Lorg/keycloak/models/KeycloakSession;)Ljava/lang/String;", false);
                        if (path.equals("retain")) {
                            visitVarInsn(ALOAD, 1);
                            String event = Type.getArgumentTypes(desc)[0].getInternalName();
                            visitMethodInsn(INVOKEVIRTUAL, event, "getId", "()Ljava/lang/String;", false);
                            visitVarInsn(ALOAD, 1);
                            visitMethodInsn(INVOKEVIRTUAL, event, "getRealmId", "()Ljava/lang/String;", false);
                            visitLdcInsn(event.endsWith("/AdminEvent") ? "admin" : "user");
                            visitVarInsn(ALOAD, 0);
                            visitFieldInsn(GETFIELD, owner, "em", "Ljakarta/persistence/EntityManager;");
                            visitMethodInsn(INVOKESTATIC, "hx/Fence", "retain",
                                "(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/Object;)V", false);
                        } else {
                            visitLdcInsn(path);
                            visitMethodInsn(INVOKESTATIC, "hx/Fence", "enter",
                                "(Ljava/lang/String;Ljava/lang/String;)V", false);
                            visitVarInsn(ALOAD, 0);
                            visitFieldInsn(GETFIELD, owner, "session", "Lorg/keycloak/models/KeycloakSession;");
                            visitLdcInsn(path);
                            visitMethodInsn(INVOKESTATIC, "fixture/Gate", "bind",
                                "(Lorg/keycloak/models/KeycloakSession;Ljava/lang/String;)V", false);
                        }
                    }
                };
            }
        }, 0);
        byte[] result = writer.toByteArray();
        try {
            System.out.println("HX-HOOK " + owner + " " + sha256(bytes) + " " + sha256(result));
        } catch (Exception e) { throw new IllegalStateException(); }
        return result;
    }

    public static void enter(String ticket, String path) throws Exception {
        try (var db = DriverManager.getConnection(System.getenv("KC_DB_URL"),
                    System.getenv("KC_DB_USERNAME"),
                    System.getenv("KC_DB_PASSWORD"));
             var call = db.prepareStatement("select hx_enter(?, ?)");
             var wait = db.prepareStatement("select released from hx_request where ticket=?")) {
            call.setString(1, ticket);
            call.setString(2, path);
            call.execute(); // autocommit before any effect, including on continuation
            wait.setString(1, ticket);
            for (int i = 0; i < 1500; i++) {
                try (var rows = wait.executeQuery()) {
                    if (rows.next() && rows.getBoolean(1)) return;
                }
                try { Thread.sleep(20); }
                catch (InterruptedException interrupted) {
                    Thread.currentThread().interrupt();
                    throw interrupted;
                }
            }
            throw new IllegalStateException("entry-timeout");
        }
    }

    public static void retain(String ticket, String id, String realm, String stream, Object em) throws Exception {
        if (ticket == null) return; // uncovered writes remain visible in the full inventory
        var loader = em.getClass().getClassLoader();
        var manager = loader.loadClass("jakarta.persistence.EntityManager");
        var query = loader.loadClass("jakarta.persistence.Query");
        var stmt = manager.getMethod("createNativeQuery", String.class).invoke(em,
            "insert into hx_join(native,op,tx,realm,stream) select ?1,op,txid_current(),realm,?4 from hx_request, hx_fence "
            + "where ticket=?2 and realm=?3 and entered is not null and released and not finished "
            + "and ((?4='admin' and path in ('removal','witnessed-re-add')) "
            + "or (?4='user' and path in ('login-post','logout-post')))");
        var set = query.getMethod("setParameter", int.class, Object.class);
        set.invoke(stmt, 1, id);
        set.invoke(stmt, 2, ticket);
        set.invoke(stmt, 3, realm);
        set.invoke(stmt, 4, stream);
        if (!Integer.valueOf(1).equals(query.getMethod("executeUpdate").invoke(stmt)))
            throw new IllegalStateException("missing-registration");
    }
}
