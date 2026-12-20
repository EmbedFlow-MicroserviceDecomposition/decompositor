FROM maven:3.9.9-eclipse-temurin-11 AS build
WORKDIR /build
COPY pom.xml .
RUN mvn -B -q dependency:go-offline
COPY src src
RUN mvn -B -q package

FROM tomcat:10.0.27-jdk11-temurin
RUN rm /usr/local/tomcat/lib/websocket-api.jar /usr/local/tomcat/lib/tomcat-websocket.jar
COPY docker/context.xml /usr/local/tomcat/conf/context.xml
COPY docker/server.xml /usr/local/tomcat/conf/server.xml
COPY --from=build /build/target/tools.descartes.teastore.webui.war /usr/local/tomcat/webapps/
RUN mkdir -p /usr/local/tomcat/webapps/ROOT \
 && echo '<% response.sendRedirect("/tools.descartes.teastore.webui/"); %>' > /usr/local/tomcat/webapps/ROOT/index.jsp
ENV CATALINA_OPTS="-Xms64m -Xmx512m -Djava.security.egd=file:/dev/urandom"
EXPOSE 8080
CMD ["catalina.sh", "run"]
