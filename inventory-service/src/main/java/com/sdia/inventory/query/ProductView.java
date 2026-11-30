package com.sdia.inventory.query;
import com.sdia.common.Contracts.ProductState;
import jakarta.persistence.*;
import java.math.BigDecimal;
import lombok.*;
@Entity @Table(name="product_view") @Getter @Setter @NoArgsConstructor
public class ProductView {
    @Id private String id;
    @Column(nullable=false) private String name;
    @Column(nullable=false,precision=14,scale=2) private BigDecimal price;
    private int stockQuantity;
    @Enumerated(EnumType.STRING) @Column(nullable=false) private ProductState state;
    @Column(nullable=false) private String categoryId;
}

