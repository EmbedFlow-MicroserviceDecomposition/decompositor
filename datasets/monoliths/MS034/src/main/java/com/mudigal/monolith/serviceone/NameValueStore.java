package com.mudigal.monolith.serviceone;

import com.mudigal.monolith.shared.MessageExchange;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import javax.annotation.PostConstruct;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/** service-one's single document, held in memory instead of MongoDB. */
@Component
public class NameValueStore {

  private static final String NAME = "service-one";

  private final MessageExchange exchange;
  private final Map<String, String> remaining = new LinkedHashMap<>();
  private String value;

  public NameValueStore(MessageExchange exchange) {
    this.exchange = exchange;
  }

  @PostConstruct
  void subscribe() {
    exchange.subscribe(this::receive);
  }

  private synchronized void receive(String name, String received) {
    if (!NAME.equals(name)) {
      remaining.put(name, received);
    }
  }

  /** Startup value, published once every subscriber exists. */
  @EventListener(ApplicationReadyEvent.class)
  public void start() {
    renew();
  }

  @Scheduled(fixedDelay = 60000, initialDelay = 60000)
  public void renew() {
    String next = UUID.randomUUID().toString();
    synchronized (this) {
      value = next;
    }
    exchange.publish(NAME, next);
  }

  synchronized Map<String, Object> document() {
    Map<String, Object> document = new LinkedHashMap<>();
    document.put("remainingNameValuePair", new LinkedHashMap<>(remaining));
    document.put("originalName", NAME);
    document.put("originalValue", value);
    return document;
  }
}
