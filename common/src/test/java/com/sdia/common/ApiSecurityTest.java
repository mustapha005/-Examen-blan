package com.sdia.common;

import com.nimbusds.jose.*;
import com.nimbusds.jose.crypto.RSASSASigner;
import com.nimbusds.jose.jwk.*;
import com.nimbusds.jose.jwk.gen.RSAKeyGenerator;
import com.nimbusds.jwt.*;
import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Date;
import java.util.List;
import org.junit.jupiter.api.*;
import org.springframework.security.oauth2.jwt.*;
import static org.junit.jupiter.api.Assertions.*;

class ApiSecurityTest {
    private static HttpServer server;
    private static RSAKey key;
    private static JwtDecoder decoder;
    @BeforeAll static void setup() throws Exception {
        key = new RSAKeyGenerator(2048).keyID("sdia-test").generate();
        byte[] jwks = new JWKSet(key.toPublicJWK()).toString().getBytes(StandardCharsets.UTF_8);
        server = HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/jwks",exchange -> {
            exchange.getResponseHeaders().add("Content-Type","application/json");
            exchange.sendResponseHeaders(200,jwks.length); exchange.getResponseBody().write(jwks); exchange.close();
        });
        server.start();
        decoder = new ApiSecurity().jwtDecoder("https://issuer.sdia.test","http://127.0.0.1:"+server.getAddress().getPort()+"/jwks");
    }
    @AfterAll static void stop() { if (server != null) server.stop(0); }
    private String signed(String issuer,List<String> audience,Instant expiry,RSAKey signingKey) throws Exception {
        JWTClaimsSet.Builder claims = new JWTClaimsSet.Builder().subject("client").issuer(issuer)
                .issueTime(Date.from(Instant.now().minusSeconds(600))).expirationTime(Date.from(expiry));
        if (audience != null) claims.audience(audience);
        SignedJWT jwt = new SignedJWT(new JWSHeader.Builder(JWSAlgorithm.RS256).keyID("sdia-test").build(),claims.build());
        jwt.sign(new RSASSASigner(signingKey)); return jwt.serialize();
    }
    @Test void acceptsCorrectSignatureIssuerAndAudience() throws Exception {
        assertEquals("client",decoder.decode(signed("https://issuer.sdia.test",List.of("sdia-api"),Instant.now().plusSeconds(300),key)).getSubject());
    }
    @Test void rejectsMissingAudienceWithValidationError() throws Exception {
        String jwt=signed("https://issuer.sdia.test",null,Instant.now().plusSeconds(300),key);
        assertThrows(JwtValidationException.class,() -> decoder.decode(jwt));
    }
    @Test void rejectsWrongAudience() throws Exception {
        String jwt=signed("https://issuer.sdia.test",List.of("account"),Instant.now().plusSeconds(300),key);
        assertThrows(JwtValidationException.class,() -> decoder.decode(jwt));
    }
    @Test void rejectsWrongIssuer() throws Exception {
        String jwt=signed("https://other.sdia.test",List.of("sdia-api"),Instant.now().plusSeconds(300),key);
        assertThrows(JwtValidationException.class,() -> decoder.decode(jwt));
    }
    @Test void rejectsExpiredToken() throws Exception {
        String jwt=signed("https://issuer.sdia.test",List.of("sdia-api"),Instant.now().minusSeconds(300),key);
        assertThrows(JwtValidationException.class,() -> decoder.decode(jwt));
    }
    @Test void rejectsInvalidSignature() throws Exception {
        String jwt=signed("https://issuer.sdia.test",List.of("sdia-api"),Instant.now().plusSeconds(300),new RSAKeyGenerator(2048).keyID("sdia-test").generate());
        assertThrows(JwtException.class,() -> decoder.decode(jwt));
    }
}

