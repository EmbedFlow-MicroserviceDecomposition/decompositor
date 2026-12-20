FROM maven:3.8.6-eclipse-temurin-8 AS build
WORKDIR /app
COPY pom.xml .
COPY src src
RUN mvn -B -q package -DskipTests

FROM eclipse-temurin:8-jre
COPY --from=build /app/target/monolith.jar /monolith.jar
EXPOSE 9000
ENTRYPOINT ["java", "-Xms64m", "-Xmx320m", "-XX:+UseSerialGC", "-Djava.security.egd=file:/dev/./urandom", "-jar", "/monolith.jar"]
