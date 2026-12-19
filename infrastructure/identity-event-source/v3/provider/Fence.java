package hx;

import java.lang.instrument.ClassFileTransformer;
import java.lang.instrument.Instrumentation;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.ProtectionDomain;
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
                        if (path.equals("retain")) {
                            String event = Type.getArgumentTypes(desc)[0].getInternalName();
                            for (String field : new String[] {"getId", "getRealmId"}) {
                                visitVarInsn(ALOAD, 1);
                                visitMethodInsn(INVOKEVIRTUAL, event, field, "()Ljava/lang/String;", false);
                            }
                            visitLdcInsn(event.endsWith("/AdminEvent") ? "admin" : "user");
                            visitMethodInsn(INVOKESTATIC, "fixture/Gate", "retain",
                                "(Lorg/keycloak/models/KeycloakSession;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V", false);
                        } else {
                            visitLdcInsn(path);
                            visitMethodInsn(INVOKESTATIC, "fixture/Gate", "enter",
                                "(Lorg/keycloak/models/KeycloakSession;Ljava/lang/String;)V", false);
                        }
                    }

                    @Override public void visitInsn(int opcode) {
                        if (opcode == ARETURN && (path.equals("login") || path.equals("logout"))) {
                            visitVarInsn(ALOAD, 0);
                            visitFieldInsn(GETFIELD, owner, "session", "Lorg/keycloak/models/KeycloakSession;");
                            visitMethodInsn(INVOKESTATIC, "fixture/Gate", "issue",
                                "(Lorg/keycloak/models/KeycloakSession;)V", false);
                        }
                        super.visitInsn(opcode);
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
}
