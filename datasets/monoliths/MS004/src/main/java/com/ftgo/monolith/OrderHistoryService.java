package com.ftgo.monolith;

import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.*;

/** order-history service domain (CQRS view). */
@Service
public class OrderHistoryService {
  public static class Entry {
    public String orderId;
    public String consumerId;
    public String status;
    public long restaurantId;
    public String restaurantName;
    long creationMillis = System.currentTimeMillis();
    long seq;
  }

  private final Map<String, Entry> byId = new HashMap<>();
  private long seq = 0;

  public void addOrder(String orderId, String consumerId, long restaurantId, String restaurantName) {
    Entry e = new Entry();
    e.orderId = orderId;
    e.consumerId = consumerId;
    e.status = "APPROVAL_PENDING";
    e.restaurantId = restaurantId;
    e.restaurantName = restaurantName;
    e.seq = ++seq;
    byId.put(orderId, e);
  }

  public void updateState(String orderId, String status) {
    Entry e = byId.get(orderId);
    if (e != null) e.status = status;
  }

  public List<Entry> findByConsumer(String consumerId) {
    synchronized (MessageBus.TX) {
      long since = Instant.now().minusSeconds(30L * 24 * 3600).toEpochMilli();
      List<Entry> r = new ArrayList<>();
      for (Entry e : byId.values())
        if (e.consumerId.equals(consumerId) && e.creationMillis > since) r.add(e);
      r.sort(Comparator.comparingLong((Entry e) -> e.creationMillis).thenComparingLong(e -> e.seq).reversed());
      return r;
    }
  }

  public Optional<Entry> findOrder(String orderId) {
    synchronized (MessageBus.TX) { return Optional.ofNullable(byId.get(orderId)); }
  }
}
