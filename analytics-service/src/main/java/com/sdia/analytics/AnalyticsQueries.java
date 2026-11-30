package com.sdia.analytics;

import static com.sdia.analytics.OrderTopology.*;
import java.io.IOException;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.*;
import java.util.concurrent.CopyOnWriteArrayList;
import lombok.RequiredArgsConstructor;
import org.apache.kafka.streams.*;
import org.apache.kafka.streams.errors.InvalidStateStoreException;
import org.apache.kafka.streams.state.*;
import org.springframework.http.*;
import org.springframework.kafka.config.StreamsBuilderFactoryBean;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

@RestController @RequestMapping("/api/analytics") @RequiredArgsConstructor
public class AnalyticsQueries {
    private final StreamsBuilderFactoryBean streams;
    private record Subscriber(SseEmitter emitter, Instant expiresAt) {}
    private final List<Subscriber> subscribers = new CopyOnWriteArrayList<>();

    @GetMapping("/windows")
    @PreAuthorize("hasRole('ADMIN')")
    public List<WindowResult> windows(@RequestParam(defaultValue="60") int limit) {
        if (limit < 1 || limit > 720) throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Limit must be between 1 and 720");
        KafkaStreams kafka = streams.getKafkaStreams();
        if (kafka == null || kafka.state() != KafkaStreams.State.RUNNING)
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Analytics is restoring its state");
        long latest = System.currentTimeMillis() / 5000 * 5000;
        long earliest = latest - (limit - 1L) * 5000;
        Map<Long,Totals> values = new HashMap<>();
        try {
            ReadOnlyWindowStore<String,Totals> store = kafka.store(StoreQueryParameters.fromNameAndType(WINDOWS,QueryableStoreTypes.windowStore()));
            try (WindowStoreIterator<Totals> rows = store.fetch("all",Instant.ofEpochMilli(earliest),Instant.ofEpochMilli(latest))) {
                rows.forEachRemaining(row -> values.put(row.key,row.value));
            }
        } catch (InvalidStateStoreException error) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Analytics state is not ready");
        }
        List<WindowResult> result = new ArrayList<>();
        for (long start=earliest; start<=latest; start+=5000) {
            Totals value = values.getOrDefault(start,new Totals(0,new BigDecimal("0.00")));
            // One day of event-time grace admits delayed outbox messages.
            result.add(new WindowResult(start,start+5000,value.count(),value.total(),System.currentTimeMillis()<start+5000+86400000));
        }
        return result;
    }
    @GetMapping(value="/stream", produces=MediaType.TEXT_EVENT_STREAM_VALUE)
    @PreAuthorize("hasRole('ADMIN')")
    public SseEmitter stream(@AuthenticationPrincipal Jwt jwt) throws IOException {
        SseEmitter emitter = new SseEmitter(0L);
        Subscriber subscriber = new Subscriber(emitter,jwt.getExpiresAt()); subscribers.add(subscriber);
        emitter.onCompletion(() -> subscribers.remove(subscriber));
        emitter.onTimeout(() -> subscribers.remove(subscriber));
        emitter.onError(error -> subscribers.remove(subscriber));
        emitter.send(SseEmitter.event().name("ready").data(Map.of("windowMillis",5000)));
        return emitter;
    }
    @GetMapping("/status")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String,Object> status() {
        KafkaStreams kafka = streams.getKafkaStreams();
        return Map.of("state",kafka == null ? "CREATED" : kafka.state().name(),"windowMillis",5000,"graceMillis",86400000);
    }
    @Scheduled(fixedDelay=1000)
    public void publish() {
        if (subscribers.isEmpty()) return;
        List<WindowResult> data;
        try { data = windows(60); }
        catch (ResponseStatusException error) { return; }
        for (Subscriber subscriber : subscribers) {
            try {
                if (subscriber.expiresAt() == null || !subscriber.expiresAt().isAfter(Instant.now())) {
                    subscriber.emitter().complete(); subscribers.remove(subscriber); continue;
                }
                subscriber.emitter().send(SseEmitter.event().name("windows").data(data));
            } catch (Exception error) {
                subscribers.remove(subscriber); subscriber.emitter().complete();
            }
        }
    }
}

