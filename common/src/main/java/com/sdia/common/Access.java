package com.sdia.common;

import java.nio.charset.StandardCharsets;
import java.util.Collection;
import java.util.Map;
import java.util.UUID;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.oauth2.jwt.Jwt;

public final class Access {
    private Access() {}
    public static boolean admin(Jwt jwt) {
        Map<String, Object> realm = jwt.getClaim("realm_access");
        return realm != null && realm.get("roles") instanceof Collection<?> roles && roles.contains("ADMIN");
    }
    public static String customerId(Jwt jwt) {
        return UUID.nameUUIDFromBytes(("customer:" + jwt.getSubject()).getBytes(StandardCharsets.UTF_8)).toString();
    }
    public static void customer(Jwt jwt, String id) {
        if (!admin(jwt) && !customerId(jwt).equals(id)) throw new AccessDeniedException("This customer belongs to another user");
    }
}

