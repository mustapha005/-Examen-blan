package com.sdia.order.query;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
public interface OutboxRepository extends JpaRepository<OrderOutbox,String> {
    List<OrderOutbox> findTop100ByPublishedFalseOrderByCreatedAtAsc();
}

