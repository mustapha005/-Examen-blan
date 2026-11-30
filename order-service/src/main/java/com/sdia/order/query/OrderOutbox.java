package com.sdia.order.query;
import jakarta.persistence.*;
import java.time.Instant;
import lombok.*;
@Entity @Table(name="order_outbox") @Getter @Setter @NoArgsConstructor
public class OrderOutbox {
    @Id private String eventId;
    @Lob @Column(nullable=false,columnDefinition="LONGTEXT") private String payload;
    private Instant createdAt;
    private boolean published;
}

