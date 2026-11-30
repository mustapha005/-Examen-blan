package com.sdia.order.query;
import java.util.concurrent.TimeUnit;
import lombok.RequiredArgsConstructor;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

@Component @RequiredArgsConstructor
public class OutboxPublisher {
    private static final Logger log = LoggerFactory.getLogger(OutboxPublisher.class);
    private final OutboxRepository outbox;
    private final KafkaTemplate<String, String> kafka;
    @Scheduled(fixedDelayString = "${outbox.interval-ms:1000}")
    @Transactional
    public void publish() {
        for (OrderOutbox row : outbox.findTop100ByPublishedFalseOrderByCreatedAtAsc()) {
            try {
                kafka.send("orders.created.v1", row.getEventId(), row.getPayload()).get(10, TimeUnit.SECONDS);
                row.setPublished(true); outbox.save(row);
            } catch (Exception error) {
                log.warn("Outbox publication will retry for event {}", row.getEventId());
                if (error instanceof InterruptedException) Thread.currentThread().interrupt();
                break;
            }
        }
    }
}

