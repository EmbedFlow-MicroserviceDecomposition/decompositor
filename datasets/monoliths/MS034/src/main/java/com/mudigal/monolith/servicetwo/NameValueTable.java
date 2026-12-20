package com.mudigal.monolith.servicetwo;

import com.mudigal.monolith.shared.MessageExchange;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import javax.annotation.PostConstruct;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;

/** service-two's name_value table, held in memory (the original recreated it on each start). */
@Component
public class NameValueTable {

  private static final String NAME = "service-two";

  private final MessageExchange exchange;
  private final Map<String, String> rows = new HashMap<>();

  public NameValueTable(MessageExchange exchange) {
    this.exchange = exchange;
  }

  @PostConstruct
  void subscribe() {
    exchange.subscribe(this::save);
  }

  private synchronized void save(String name, String value) {
    rows.put(name, value);
  }

  @EventListener(ApplicationReadyEvent.class)
  public void start() {
    // Once per start only: the original declared a schedule but never enabled scheduling.
    String value = UUID.randomUUID().toString();
    save(NAME, value);
    exchange.publish(NAME, value);
  }

  synchronized Map<String, Object> view() {
    Map<String, String> others = new HashMap<>(rows);
    String own = others.remove(NAME);
    Map<String, Object> view = new LinkedHashMap<>();
    view.put("originalName", own == null ? null : NAME);
    view.put("originalValue", own);
    view.put("remainingNameValuePair", others);
    return view;
  }
}
