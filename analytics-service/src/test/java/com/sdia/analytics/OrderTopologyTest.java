package com.sdia.analytics;
import static org.junit.jupiter.api.Assertions.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.datatype.jsr310.JavaTimeModule;
import com.sdia.common.Contracts.OrderCreatedMessage;
import java.math.BigDecimal;
import java.time.*;
import java.util.Properties;
import org.apache.kafka.common.serialization.*;
import org.apache.kafka.streams.*;
import org.apache.kafka.streams.state.WindowStore;
import org.junit.jupiter.api.Test;
class OrderTopologyTest {
    @Test void usesFiveSecondWindowsAndDeduplicatesOutboxRetries() throws Exception {
        ObjectMapper json = new ObjectMapper().registerModule(new JavaTimeModule());
        StreamsBuilder builder = new StreamsBuilder(); OrderTopology.build(builder,json);
        Properties props = new Properties(); props.put(StreamsConfig.APPLICATION_ID_CONFIG,"analytics-test");
        props.put(StreamsConfig.BOOTSTRAP_SERVERS_CONFIG,"dummy:9092");
        props.put(StreamsConfig.ROCKSDB_CONFIG_SETTER_CLASS_CONFIG,RocksDbTuning.class);
        try (TopologyTestDriver driver = new TopologyTestDriver(builder.build(),props)) {
            var input = driver.createInputTopic(OrderTopology.TOPIC,new StringSerializer(),new StringSerializer());
            var first = new OrderCreatedMessage("e1","o1",Instant.ofEpochMilli(10000),new BigDecimal("12.50"));
            input.pipeInput("e1",json.writeValueAsString(first),Instant.ofEpochMilli(10000));
            input.pipeInput("e1",json.writeValueAsString(first),Instant.ofEpochMilli(10001));
            input.pipeInput("e2",json.writeValueAsString(new OrderCreatedMessage("e2","o2",Instant.ofEpochMilli(14999),new BigDecimal("7.25"))),Instant.ofEpochMilli(14999));
            input.pipeInput("e3",json.writeValueAsString(new OrderCreatedMessage("e3","o3",Instant.ofEpochMilli(15000),new BigDecimal("3.00"))),Instant.ofEpochMilli(15000));
            WindowStore<String,OrderTopology.Totals> store = driver.getWindowStore(OrderTopology.WINDOWS);
            assertEquals(new OrderTopology.Totals(2,new BigDecimal("19.75")),store.fetch("all",10000));
            assertEquals(new OrderTopology.Totals(1,new BigDecimal("3.00")),store.fetch("all",15000));
        }
    }
    @Test void admitsOutOfOrderDeliveryInsideGrace() throws Exception {
        ObjectMapper json = new ObjectMapper().registerModule(new JavaTimeModule());
        StreamsBuilder builder = new StreamsBuilder(); OrderTopology.build(builder,json);
        Properties props = new Properties(); props.put(StreamsConfig.APPLICATION_ID_CONFIG,"analytics-late-test");
        props.put(StreamsConfig.BOOTSTRAP_SERVERS_CONFIG,"dummy:9092");
        props.put(StreamsConfig.ROCKSDB_CONFIG_SETTER_CLASS_CONFIG,RocksDbTuning.class);
        try (TopologyTestDriver driver = new TopologyTestDriver(builder.build(),props)) {
            var input = driver.createInputTopic(OrderTopology.TOPIC,new StringSerializer(),new StringSerializer());
            input.pipeInput("e2",json.writeValueAsString(new OrderCreatedMessage("e2","o2",Instant.ofEpochMilli(20000),BigDecimal.ONE)));
            input.pipeInput("e1",json.writeValueAsString(new OrderCreatedMessage("e1","o1",Instant.ofEpochMilli(10000),BigDecimal.TEN)));
            WindowStore<String,OrderTopology.Totals> store = driver.getWindowStore(OrderTopology.WINDOWS);
            assertEquals(1,store.fetch("all",10000).count());
            assertEquals(0,store.fetch("all",10000).total().compareTo(BigDecimal.TEN));
        }
    }
}

