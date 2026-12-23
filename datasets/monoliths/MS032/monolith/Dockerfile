FROM maven:3.9.9-eclipse-temurin-17 AS build
WORKDIR /build
COPY pom.xml .
RUN mvn -q -B dependency:go-offline
COPY src ./src
RUN mvn -q -B -DskipTests package

FROM eclipse-temurin:17-jre
ENV TZ=UTC
WORKDIR /opt/app
COPY --from=build /build/target/social-network-monolith.jar app.jar
EXPOSE 20330
ENTRYPOINT ["java", "-Duser.timezone=UTC", "-jar", "/opt/app/app.jar"]
