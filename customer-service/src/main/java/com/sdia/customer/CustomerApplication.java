package com.sdia.customer;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
@SpringBootApplication(scanBasePackages = {"com.sdia.customer", "com.sdia.common"})
@io.swagger.v3.oas.annotations.OpenAPIDefinition(security = @io.swagger.v3.oas.annotations.security.SecurityRequirement(name="bearerAuth"))
@io.swagger.v3.oas.annotations.security.SecurityScheme(name="bearerAuth", type=io.swagger.v3.oas.annotations.enums.SecuritySchemeType.HTTP, scheme="bearer", bearerFormat="JWT")
public class CustomerApplication {
    public static void main(String[] args) { SpringApplication.run(CustomerApplication.class, args); }
}

