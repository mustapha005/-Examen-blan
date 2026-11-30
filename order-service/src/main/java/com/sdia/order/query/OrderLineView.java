package com.sdia.order.query;
import jakarta.persistence.*;
import java.math.BigDecimal;
import lombok.*;
@Embeddable @Getter @Setter @NoArgsConstructor
public class OrderLineView {
    private String id;
    private String productId;
    private String productName;
    private int quantity;
    @Column(precision=14,scale=2) private BigDecimal unitPrice;
    @Column(precision=8,scale=6) private BigDecimal discount;
    @Column(precision=14,scale=2) private BigDecimal lineTotal;
}

