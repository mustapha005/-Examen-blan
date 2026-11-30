package com.sdia.inventory.query;
import jakarta.persistence.*;
import lombok.*;
@Entity @Table(name="category_view") @Getter @Setter @NoArgsConstructor
public class CategoryView {
    @Id private String id;
    @Column(nullable=false) private String name;
    @Column(nullable=false) private String description;
}

