package com.sdia.order.query;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
public interface OrderRepository extends JpaRepository<OrderView,String> {
    List<OrderView> findByCustomerIdOrderByOrderDateDesc(String customerId);
    List<OrderView> findAllByOrderByOrderDateDesc();
}

