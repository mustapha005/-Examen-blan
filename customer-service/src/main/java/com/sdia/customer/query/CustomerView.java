package com.sdia.customer.query;
import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
@Entity
@Table(name = "customer_view", indexes = @Index(name = "customer_owner_idx", columnList = "ownerSubject", unique = true))
@Getter @Setter @NoArgsConstructor
public class CustomerView {
    @Id private String id;
    @Column(nullable = false) private String name;
    @Column(nullable = false) private String address;
    @Column(nullable = false) private String email;
    @Column(nullable = false) private String phone;
    private String ownerSubject;
}

