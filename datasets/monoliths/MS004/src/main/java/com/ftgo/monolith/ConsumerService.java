package com.ftgo.monolith;

import org.springframework.stereotype.Service;

import java.util.Map;
import java.util.Optional;
import java.util.TreeMap;

/** consumer service domain. */
@Service
public class ConsumerService {
  private final Map<Long, PersonName> consumers = new TreeMap<>();
  private long seq = 0;
  private final MessageBus bus;
  private final AccountingService accounting;

  public ConsumerService(MessageBus bus, AccountingService accounting) {
    this.bus = bus;
    this.accounting = accounting;
  }

  public long create(PersonName name) {
    synchronized (MessageBus.TX) {
      long id = ++seq;
      consumers.put(id, name);
      accounting.create(Long.toString(id));   // ConsumerCreated event
      return id;
    }
  }

  public Optional<PersonName> findById(long id) {
    synchronized (MessageBus.TX) {
      return consumers.containsKey(id) ? Optional.of(consumers.get(id)) : Optional.empty();
    }
  }

  public boolean exists(long id) {
    synchronized (MessageBus.TX) { return consumers.containsKey(id); }
  }
}
