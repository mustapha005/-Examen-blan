package com.sdia.common;

import java.math.BigDecimal;
import java.math.RoundingMode;

public final class Rules {
    private Rules() {}
    public static void require(boolean valid, String message) {
        if (!valid) throw new IllegalArgumentException(message);
    }
    public static String text(String value, String name) {
        require(value != null && !value.isBlank(), name + " is required");
        require(value.length() <= 255, name + " is too long");
        return value;
    }
    public static BigDecimal money(BigDecimal amount) {
        require(amount != null && amount.signum() >= 0, "Amount must be non-negative");
        require(amount.precision() - amount.scale() <= 12, "Amount is too large");
        return amount.setScale(2, RoundingMode.HALF_UP);
    }
    public static BigDecimal lineTotal(int quantity, BigDecimal price, BigDecimal discount) {
        require(quantity > 0 && quantity <= 1000000, "Quantity must be between 1 and 1000000");
        require(discount != null && discount.signum() >= 0 && discount.compareTo(BigDecimal.ONE) < 0,
                "Discount must be a rate in [0, 1)");
        return money(money(price).multiply(BigDecimal.valueOf(quantity)).multiply(BigDecimal.ONE.subtract(discount)));
    }
}

