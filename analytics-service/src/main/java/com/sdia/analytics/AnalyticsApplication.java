package com.sdia.analytics;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.kafka.annotation.EnableKafkaStreams;
import org.springframework.scheduling.annotation.EnableScheduling;
@SpringBootApplication(scanBasePackages = {"com.sdia.analytics", "com.sdia.common"})
@EnableKafkaStreams @EnableScheduling
@io.swagger.v3.oas.annotations.OpenAPIDefinition(security = @io.swagger.v3.oas.annotations.security.SecurityRequirement(name="bearerAuth"))
@io.swagger.v3.oas.annotations.security.SecurityScheme(name="bearerAuth", type=io.swagger.v3.oas.annotations.enums.SecuritySchemeType.HTTP, scheme="bearer", bearerFormat="JWT")
public class AnalyticsApplication {
    public static void main(String[] args) { SpringApplication.run(AnalyticsApplication.class, args); }
}

