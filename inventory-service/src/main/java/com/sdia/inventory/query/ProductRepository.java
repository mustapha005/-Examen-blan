package com.sdia.inventory.query;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
public interface ProductRepository extends JpaRepository<ProductView,String> {
    List<ProductView> findByCategoryIdOrderByNameAsc(String categoryId);
}

