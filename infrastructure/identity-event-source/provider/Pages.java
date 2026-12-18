package reader;

import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceConfiguration;
import jakarta.persistence.PersistenceUnitTransactionType;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.Objects;
import org.hibernate.jpa.HibernatePersistenceProvider;

/** Read native JPA keys inside the PostgreSQL snapshot exported by the witness. */
public final class Pages {
    public static void main(String[] args) throws Exception {
        var input = new BufferedReader(new InputStreamReader(System.in));
        int port = Integer.parseInt(args[0]);
        var config = new PersistenceConfiguration("fixture")
            .transactionType(PersistenceUnitTransactionType.RESOURCE_LOCAL)
            .property(PersistenceConfiguration.JDBC_URL, "jdbc:postgresql://127.0.0.1:" + port + "/kc")
            .property(PersistenceConfiguration.JDBC_USER, "witness")
            .property(PersistenceConfiguration.JDBC_PASSWORD, input.readLine())
            .property("hibernate.connection.pool_size", 1);
        try (var factory = new HibernatePersistenceProvider().createEntityManagerFactory(config)) {
            String snapshot;
            while ((snapshot = input.readLine()) != null) {
                if (!snapshot.matches("[A-Fa-f0-9]+-[A-Fa-f0-9]+-[0-9]+"))
                    throw new IllegalArgumentException("snapshot");
                try (var em = factory.createEntityManager()) {
                    em.getTransaction().begin();
                    em.createNativeQuery("set transaction isolation level repeatable read read only").executeUpdate();
                    em.createNativeQuery("set transaction snapshot '" + snapshot + "'").executeUpdate();
                    read(em, args[1], "admin_event_entity", "admin_event_time", input);
                    read(em, args[1], "event_entity", "event_time", input);
                    em.getTransaction().commit();
                }
            }
        }
    }

    private static void read(EntityManager em, String realm, String table, String stamp,
                             BufferedReader input) throws Exception {
        var sql = """
            select %1$s, id from %2$s where realm_id=?1
              and (%1$s, id collate "C") > (?2, ?3)
            order by %1$s, id collate "C"
            """.formatted(stamp, table);
        long time = -1;
        String id = "";
        while ("next".equals(Objects.requireNonNull(input.readLine()))) {
            var rows = em.createNativeQuery(sql, Object[].class)
                .setParameter(1, realm).setParameter(2, time).setParameter(3, id)
                .setMaxResults(2).getResultList();
            var keys = new StringBuilder("page");
            for (var row : rows) {
                Object[] values = (Object[]) row;
                time = ((Number) values[0]).longValue();
                id = (String) values[1];
                keys.append(' ').append(time).append(':').append(java.util.Base64.getEncoder().encodeToString(
                    id.getBytes(java.nio.charset.StandardCharsets.UTF_8)));
            }
            System.out.println(keys);
            if (rows.isEmpty()) return;
        }
        throw new IllegalArgumentException("continuation");
    }
}
