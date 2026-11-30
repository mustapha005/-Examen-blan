FROM maven:3.9.11-eclipse-temurin-17@sha256:e4a7ace3dc0d645ed97f8d9ad0b0d3f0b14fa8d150138f27f116d7105a639b82 AS build
WORKDIR /workspace
COPY . .
RUN --mount=type=cache,target=/root/.m2,sharing=locked mvn -q -DskipTests package
FROM eclipse-temurin:17-jre@sha256:4faa9eaf440514dd4f7ef71fecb92526e13679aea039bed5d2fc98e885c60dee
WORKDIR /app
COPY --from=build /workspace/analytics-service/target/analytics-service-1.0.0-SNAPSHOT.jar app.jar
RUN mkdir -p /app/.local/kafka-streams && groupadd --system sdia && useradd --system --gid sdia --home-dir /app sdia && chown -R sdia:sdia /app
USER sdia
ENV JAVA_TOOL_OPTIONS="-Xms64m -Xmx256m -XX:ActiveProcessorCount=2"
EXPOSE 8084
HEALTHCHECK --interval=20s --timeout=5s --start-period=120s --retries=30 CMD bash -c 'exec 3<>/dev/tcp/localhost/8084; printf "GET /actuator/health/readiness HTTP/1.1\\r\\nHost: localhost\\r\\nConnection: close\\r\\n\\r\\n" >&3; read -r line <&3; [[ $line == *200* ]]'
ENTRYPOINT ["java","-jar","app.jar"]
