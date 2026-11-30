package com.sdia.analytics;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.sdia.common.Contracts.OrderCreatedMessage;
import java.math.BigDecimal;
import java.time.Duration;
import org.apache.kafka.common.serialization.*;
import org.apache.kafka.common.errors.SerializationException;
import org.apache.kafka.streams.*;
import org.apache.kafka.streams.kstream.*;
import org.apache.kafka.streams.processor.ProcessorContext;
import org.apache.kafka.streams.state.*;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.kafka.config.TopicBuilder;
import org.apache.kafka.clients.admin.NewTopic;

@Configuration
public class OrderTopology {
    public static final String TOPIC = "orders.created.v1";
    public static final String WINDOWS = "order-windows";
    public static final String SEEN = "seen-order-events";
    public record Totals(long count, BigDecimal total) {}
    public record WindowResult(long start, long end, long count, BigDecimal total, boolean provisional) {}

    @Bean NewTopic orderTopic() {
        return TopicBuilder.name(TOPIC).partitions(1).replicas(1).config("retention.ms","604800000").build();
    }
    @Bean KTable<Windowed<String>, Totals> topology(StreamsBuilder builder, ObjectMapper json) {
        return build(builder, json);
    }
    public static KTable<Windowed<String>, Totals> build(StreamsBuilder builder, ObjectMapper json) {
        builder.addStateStore(Stores.keyValueStoreBuilder(Stores.persistentKeyValueStore(SEEN),Serdes.String(),Serdes.Long()));
        KStream<String, OrderCreatedMessage> input = builder.stream(TOPIC, Consumed.with(Serdes.String(),Serdes.String())
                .withTimestampExtractor((record, partitionTime) -> read(json, (String)record.value(), OrderCreatedMessage.class).occurredAt().toEpochMilli()))
                .mapValues(value -> read(json,value,OrderCreatedMessage.class));
        return input.transform(Deduplicate::new,SEEN)
                .groupByKey(Grouped.with(Serdes.String(),serde(json,OrderCreatedMessage.class)))
                .windowedBy(TimeWindows.ofSizeAndGrace(Duration.ofSeconds(5),Duration.ofDays(1)))
                .aggregate(() -> new Totals(0,new BigDecimal("0.00")),
                        (key,event,total) -> new Totals(total.count()+1,total.total().add(event.total())),
                        Materialized.<String, Totals, WindowStore<org.apache.kafka.common.utils.Bytes,byte[]>>as(WINDOWS)
                                .withKeySerde(Serdes.String()).withValueSerde(serde(json,Totals.class))
                                .withRetention(Duration.ofDays(2)).withCachingDisabled());
    }
    static final class Deduplicate implements Transformer<String,OrderCreatedMessage,KeyValue<String,OrderCreatedMessage>> {
        private KeyValueStore<String,Long> seen;
        @SuppressWarnings("unchecked")
        @Override public void init(ProcessorContext context) { seen = (KeyValueStore<String,Long>) context.getStateStore(SEEN); }
        @Override public KeyValue<String,OrderCreatedMessage> transform(String key, OrderCreatedMessage event) {
            if (event == null || event.eventId() == null || event.occurredAt() == null || event.total() == null || event.total().signum() < 0)
                throw new IllegalArgumentException("Invalid order event");
            if (seen.get(event.eventId()) != null) return null;
            seen.put(event.eventId(),event.occurredAt().toEpochMilli());
            return KeyValue.pair("all",event);
        }
        @Override public void close() {}
    }
    public static <T> Serde<T> serde(ObjectMapper json, Class<T> type) {
        return Serdes.serdeFrom((topic,value) -> {
            try { return value == null ? null : json.writeValueAsBytes(value); }
            catch (Exception error) { throw new SerializationException(error); }
        }, (topic,value) -> {
            try { return value == null ? null : json.readValue(value,type); }
            catch (Exception error) { throw new SerializationException(error); }
        });
    }
    private static <T> T read(ObjectMapper json,String value,Class<T> type) {
        try { return json.readValue(value,type); }
        catch (Exception error) { throw new SerializationException("Invalid " + type.getSimpleName(),error); }
    }
}

