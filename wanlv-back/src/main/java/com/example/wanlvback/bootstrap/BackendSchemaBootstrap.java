package com.example.wanlvback.bootstrap;

import lombok.extern.slf4j.Slf4j;
import org.springframework.core.io.ClassPathResource;
import org.yaml.snakeyaml.Yaml;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * 在 Spring 上下文启动前初始化后端业务库，避免数据库不存在时直接启动失败。
 */
@Slf4j
public final class BackendSchemaBootstrap {

    private BackendSchemaBootstrap() {
    }

    public static void initialize() {
        try {
            BackendDbConfig config = loadConfig();
            if (config == null || !config.autoInitEnabled()) {
                log.info("[backend schema bootstrap] auto init disabled or config missing");
                return;
            }

            Class.forName("com.mysql.cj.jdbc.Driver");
            ensureDatabaseExists(config);
            ensureTablesExist(config);
            log.info("[backend schema bootstrap] backend schema ensured successfully, database={}", config.databaseName());
        } catch (Exception ex) {
            throw new IllegalStateException("Failed to initialize backend schema before application startup", ex);
        }
    }

    private static BackendDbConfig loadConfig() throws IOException {
        ClassPathResource resource = new ClassPathResource("application.yml");
        if (!resource.exists()) {
            return null;
        }

        try (InputStream inputStream = resource.getInputStream()) {
            Yaml yaml = new Yaml();
            Map<String, Object> root = yaml.load(inputStream);
            if (root == null) {
                return null;
            }

            Map<String, Object> spring = getMap(root, "spring");
            Map<String, Object> datasource = getMap(spring, "datasource");
            Map<String, Object> wanlv = getMap(root, "wanlv");
            Map<String, Object> schema = getMap(wanlv, "schema");

            String jdbcUrl = getString(datasource, "url");
            String username = getString(datasource, "username");
            String password = getString(datasource, "password");
            boolean autoInit = schema == null || !"false".equalsIgnoreCase(getString(schema, "auto-init"));

            return BackendDbConfig.from(jdbcUrl, username, password, autoInit);
        }
    }

    private static void ensureDatabaseExists(BackendDbConfig config) throws SQLException {
        try (Connection connection = DriverManager.getConnection(config.serverJdbcUrl(), config.username(), config.password());
             Statement statement = connection.createStatement()) {
            statement.execute(
                    "CREATE DATABASE IF NOT EXISTS `" + config.databaseName() + "` " +
                            "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci"
            );
        }
    }

    private static void ensureTablesExist(BackendDbConfig config) throws IOException, SQLException {
        String sqlText = readResourceText("sql/wanlv.sql");
        List<String> statements = splitSqlStatements(sqlText);

        try (Connection connection = DriverManager.getConnection(config.jdbcUrl(), config.username(), config.password());
             Statement statement = connection.createStatement()) {
            for (String rawStatement : statements) {
                String normalized = normalizeCreateStatement(rawStatement);
                if (normalized == null || normalized.isBlank()) {
                    continue;
                }
                statement.execute(normalized);
            }
            ensureAgentAuditColumns(connection);
        }
    }

    private static String readResourceText(String path) throws IOException {
        ClassPathResource resource = new ClassPathResource(path);
        try (InputStream inputStream = resource.getInputStream()) {
            return new String(inputStream.readAllBytes(), StandardCharsets.UTF_8);
        }
    }

    private static List<String> splitSqlStatements(String sqlText) {
        List<String> statements = new ArrayList<>();
        StringBuilder current = new StringBuilder();

        for (String line : sqlText.split("\\R")) {
            String trimmed = line.trim();
            if (trimmed.isEmpty() || trimmed.startsWith("--")) {
                continue;
            }

            current.append(line).append('\n');
            if (trimmed.endsWith(";")) {
                statements.add(current.toString().trim());
                current.setLength(0);
            }
        }

        if (!current.isEmpty()) {
            statements.add(current.toString().trim());
        }
        return statements;
    }

    private static String normalizeCreateStatement(String statement) {
        String trimmed = statement.trim();
        if (trimmed.isEmpty()) {
            return null;
        }

        if (trimmed.regionMatches(true, 0, "SET ", 0, 4)) {
            return trimmed;
        }
        if (trimmed.regionMatches(true, 0, "DROP TABLE", 0, 10)) {
            return null;
        }
        if (trimmed.regionMatches(true, 0, "INSERT INTO ", 0, 12)) {
            return null;
        }
        if (trimmed.regionMatches(true, 0, "ALTER TABLE ", 0, 12)) {
            return null;
        }
        if (trimmed.regionMatches(true, 0, "CREATE TABLE ", 0, 13)
                && !trimmed.regionMatches(true, 0, "CREATE TABLE IF NOT EXISTS", 0, 27)) {
            return trimmed.replaceFirst("(?i)CREATE\\s+TABLE\\s+", "CREATE TABLE IF NOT EXISTS ");
        }
        return trimmed;
    }

    private static void ensureAgentAuditColumns(Connection connection) throws SQLException {
        ensureColumn(
                connection,
                "spot_reservation_order",
                "tenant_id",
                "ALTER TABLE `spot_reservation_order` ADD COLUMN `tenant_id` varchar(64) NULL DEFAULT NULL COMMENT 'Agent租户ID' AFTER `agent_session_code`"
        );
        ensureColumn(
                connection,
                "spot_reservation_order",
                "app_code",
                "ALTER TABLE `spot_reservation_order` ADD COLUMN `app_code` varchar(64) NULL DEFAULT NULL COMMENT 'Agent应用编码' AFTER `tenant_id`"
        );
        ensureColumn(
                connection,
                "spot_reservation_order",
                "assistant_code",
                "ALTER TABLE `spot_reservation_order` ADD COLUMN `assistant_code` varchar(64) NULL DEFAULT NULL COMMENT 'Agent助手编码' AFTER `app_code`"
        );
        ensureColumn(
                connection,
                "spot_reservation_order",
                "channel",
                "ALTER TABLE `spot_reservation_order` ADD COLUMN `channel` varchar(64) NULL DEFAULT NULL COMMENT 'Agent渠道编码' AFTER `assistant_code`"
        );
        ensureColumn(
                connection,
                "spot_reservation_order",
                "end_user_id",
                "ALTER TABLE `spot_reservation_order` ADD COLUMN `end_user_id` varchar(128) NULL DEFAULT NULL COMMENT 'Agent外部用户标识' AFTER `channel`"
        );
        ensureColumn(
                connection,
                "spot_reservation_order",
                "request_context_json",
                "ALTER TABLE `spot_reservation_order` ADD COLUMN `request_context_json` text NULL COMMENT 'Agent请求上下文JSON' AFTER `end_user_id`"
        );

        ensureColumn(
                connection,
                "agent_route_geo",
                "agent_session_code",
                "ALTER TABLE `agent_route_geo` ADD COLUMN `agent_session_code` varchar(191) NULL DEFAULT NULL COMMENT 'Agent会话编号' AFTER `route_name`"
        );
        ensureColumn(
                connection,
                "agent_route_geo",
                "tenant_id",
                "ALTER TABLE `agent_route_geo` ADD COLUMN `tenant_id` varchar(64) NULL DEFAULT NULL COMMENT 'Agent租户ID' AFTER `agent_session_code`"
        );
        ensureColumn(
                connection,
                "agent_route_geo",
                "app_code",
                "ALTER TABLE `agent_route_geo` ADD COLUMN `app_code` varchar(64) NULL DEFAULT NULL COMMENT 'Agent应用编码' AFTER `tenant_id`"
        );
        ensureColumn(
                connection,
                "agent_route_geo",
                "assistant_code",
                "ALTER TABLE `agent_route_geo` ADD COLUMN `assistant_code` varchar(64) NULL DEFAULT NULL COMMENT 'Agent助手编码' AFTER `app_code`"
        );
        ensureColumn(
                connection,
                "agent_route_geo",
                "channel",
                "ALTER TABLE `agent_route_geo` ADD COLUMN `channel` varchar(64) NULL DEFAULT NULL COMMENT 'Agent渠道编码' AFTER `assistant_code`"
        );
        ensureColumn(
                connection,
                "agent_route_geo",
                "end_user_id",
                "ALTER TABLE `agent_route_geo` ADD COLUMN `end_user_id` varchar(128) NULL DEFAULT NULL COMMENT 'Agent外部用户标识' AFTER `channel`"
        );
        ensureColumn(
                connection,
                "agent_route_geo",
                "request_context_json",
                "ALTER TABLE `agent_route_geo` ADD COLUMN `request_context_json` text NULL COMMENT 'Agent请求上下文JSON' AFTER `end_user_id`"
        );
    }

    private static void ensureColumn(Connection connection, String tableName, String columnName, String ddl) throws SQLException {
        if (columnExists(connection, tableName, columnName)) {
            return;
        }
        try (Statement statement = connection.createStatement()) {
            statement.execute(ddl);
        }
    }

    private static boolean columnExists(Connection connection, String tableName, String columnName) throws SQLException {
        String sql = """
                select 1
                from information_schema.columns
                where table_schema = database()
                  and table_name = ?
                  and column_name = ?
                limit 1
                """;
        try (PreparedStatement preparedStatement = connection.prepareStatement(sql)) {
            preparedStatement.setString(1, tableName);
            preparedStatement.setString(2, columnName);
            try (ResultSet resultSet = preparedStatement.executeQuery()) {
                return resultSet.next();
            }
        }
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> getMap(Map<String, Object> root, String key) {
        if (root == null) {
            return null;
        }
        Object value = root.get(key);
        if (value instanceof Map<?, ?> mapValue) {
            return (Map<String, Object>) mapValue;
        }
        return null;
    }

    private static String getString(Map<String, Object> root, String key) {
        if (root == null) {
            return null;
        }
        Object value = root.get(key);
        return value == null ? null : String.valueOf(value);
    }

    private record BackendDbConfig(
            String jdbcUrl,
            String serverJdbcUrl,
            String databaseName,
            String username,
            String password,
            boolean autoInitEnabled
    ) {
        private static BackendDbConfig from(String jdbcUrl, String username, String password, boolean autoInitEnabled) {
            if (jdbcUrl == null || !jdbcUrl.startsWith("jdbc:mysql://")) {
                throw new IllegalArgumentException("Unsupported datasource url: " + jdbcUrl);
            }

            String noPrefix = jdbcUrl.substring("jdbc:mysql://".length());
            int slashIndex = noPrefix.indexOf('/');
            if (slashIndex < 0) {
                throw new IllegalArgumentException("Datasource url must contain database name: " + jdbcUrl);
            }

            String hostPort = noPrefix.substring(0, slashIndex);
            String databaseAndParams = noPrefix.substring(slashIndex + 1);
            int paramsIndex = databaseAndParams.indexOf('?');
            String databaseName = paramsIndex >= 0 ? databaseAndParams.substring(0, paramsIndex) : databaseAndParams;
            String params = paramsIndex >= 0 ? databaseAndParams.substring(paramsIndex) : "";
            String serverJdbcUrl = "jdbc:mysql://" + hostPort + "/" + params;

            return new BackendDbConfig(
                    jdbcUrl,
                    serverJdbcUrl,
                    databaseName,
                    username,
                    password,
                    autoInitEnabled
            );
        }
    }
}
