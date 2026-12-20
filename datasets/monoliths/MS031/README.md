# MS031 monolith
Build: `mvn -q -DskipTests package` (JDK 21, Maven 3.9.9)
Start: `java -jar target/ms031-monolith-1.0.jar` (listens on 127.0.0.1:24080)
Endpoints keep gateway prefixes: /employee/**, /department/**, /organization/**.
