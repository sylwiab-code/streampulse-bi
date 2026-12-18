# Liquibase with the Snowflake JDBC driver (ADR-003). Built and run by run.py.
FROM liquibase/liquibase:5.0.5@sha256:215960c6d9530618ebd13d89fdd350df624b99c6f553d91a8ca4656baea2df1f

# Files added from a URL default to mode 600 (root only); the container runs as `liquibase`.
ADD --chmod=644 \
    --checksum=sha256:cb225d78ac10336669797dfef8588cffb7e3dae689f14120935831b1f6ba2709 \
    https://repo1.maven.org/maven2/net/snowflake/snowflake-jdbc/4.4.1/snowflake-jdbc-4.4.1.jar \
    /liquibase/lib/snowflake-jdbc-4.4.1.jar
