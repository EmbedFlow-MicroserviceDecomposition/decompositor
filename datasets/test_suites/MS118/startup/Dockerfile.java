# Same steps as each service's Dockerfile at 357ca2d; only the base image differs,
# because openjdk:21-slim-buster no longer exists.
FROM eclipse-temurin:21-jdk AS build
WORKDIR /app
COPY .mvn .mvn
COPY mvnw pom.xml ./
RUN ./mvnw -B -q dependency:go-offline
COPY src src
RUN ./mvnw -B -q package -DskipTests && cp target/*-SNAPSHOT.jar /app/app.jar

FROM eclipse-temurin:21-jre
COPY --from=build /app/app.jar /app.jar
ENTRYPOINT ["java", "-Xmx384m", "-jar", "/app.jar"]
