FROM maven:3.8.6-eclipse-temurin-8 AS build
WORKDIR /app
COPY pom.xml .
COPY src src
RUN mvn -B -q package

FROM eclipse-temurin:8-jre
COPY --from=build /app/target/app.jar /app.jar
ENTRYPOINT ["java", "-Xms64m", "-Xmx128m", "-Xss512k", "-XX:+TieredCompilation", "-XX:TieredStopAtLevel=1", "-XX:+UseSerialGC", "-jar", "/app.jar"]
