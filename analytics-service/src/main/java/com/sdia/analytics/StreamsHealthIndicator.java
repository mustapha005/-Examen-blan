package com.sdia.analytics;
import lombok.RequiredArgsConstructor;
import org.apache.kafka.streams.KafkaStreams;
import org.springframework.boot.actuate.health.Health;
import org.springframework.boot.actuate.health.HealthIndicator;
import org.springframework.kafka.config.StreamsBuilderFactoryBean;
import org.springframework.stereotype.Component;
@Component @RequiredArgsConstructor
public class StreamsHealthIndicator implements HealthIndicator {
    private final StreamsBuilderFactoryBean factory;
    @Override public Health health() {
        KafkaStreams streams = factory.getKafkaStreams();
        String state = streams == null ? "CREATED" : streams.state().name();
        return (streams != null && streams.state() == KafkaStreams.State.RUNNING ? Health.up() : Health.down())
                .withDetail("state",state).build();
    }
}
