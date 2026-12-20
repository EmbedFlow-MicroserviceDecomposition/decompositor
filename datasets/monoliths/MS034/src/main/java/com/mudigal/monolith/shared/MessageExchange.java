package com.mudigal.monolith.shared;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.function.BiConsumer;
import org.springframework.stereotype.Component;

/** In-process stand-in for the RabbitMQ exchange: every message reaches every subscriber. */
@Component
public class MessageExchange {

  private final List<BiConsumer<String, String>> subscribers = new CopyOnWriteArrayList<>();
  private final ExecutorService delivery = Executors.newSingleThreadExecutor(task -> {
    Thread thread = new Thread(task, "exchange");
    thread.setDaemon(true);
    return thread;
  });

  public void subscribe(BiConsumer<String, String> subscriber) {
    subscribers.add(subscriber);
  }

  public void publish(String name, String value) {
    delivery.execute(() -> subscribers.forEach(s -> s.accept(name, value)));
  }
}
