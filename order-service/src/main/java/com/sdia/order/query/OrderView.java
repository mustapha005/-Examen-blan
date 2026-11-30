package com.sdia.order.query;
import com.sdia.common.Contracts.OrderStatus;
import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.*;
import java.util.ArrayList;
import java.util.List;
import lombok.*;
@Entity @Table(name="order_view") @Getter @Setter @NoArgsConstructor
public class OrderView {
    @Id private String id;
    @Column(nullable=false) private String customerId;
    private Instant orderDate;
    private LocalDate deliveryDate;
    @Column(nullable=false) private String deliveryAddress;
    @Enumerated(EnumType.STRING) @Column(nullable=false) private OrderStatus status;
    private boolean activationPending;
    private String activationFailure;
    @Column(precision=14,scale=2,nullable=false) private BigDecimal total;
    @ElementCollection(fetch=FetchType.EAGER)
    @CollectionTable(name="order_line_view",joinColumns=@JoinColumn(name="order_id"))
    @OrderColumn(name="line_position")
    private List<OrderLineView> lines = new ArrayList<>();
}

