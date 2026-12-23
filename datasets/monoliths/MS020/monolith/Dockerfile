FROM maven:3.9-eclipse-temurin-17 AS build
WORKDIR /build
COPY pom.xml .
RUN mvn -q -B dependency:go-offline
COPY src ./src
RUN mvn -q -B -DskipTests package

FROM eclipse-temurin:17-jre
WORKDIR /app
COPY --from=build /build/target/piggymetrics-monolith.jar /app/piggymetrics-monolith.jar
ENV TZ=UTC
EXPOSE 20420
# The original services ran on Java 8: UTC, and NullPointerExceptions without "helpful" messages
ENTRYPOINT ["java", "-Duser.timezone=UTC", "-XX:-ShowCodeDetailsInExceptionMessages", "-jar", "/app/piggymetrics-monolith.jar"]
