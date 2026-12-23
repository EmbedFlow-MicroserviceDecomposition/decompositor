package io.quarkus.sample.superheroes.monolith;

import jakarta.enterprise.context.ApplicationScoped;

import org.eclipse.microprofile.reactive.messaging.Incoming;
import org.eclipse.microprofile.reactive.messaging.Outgoing;

import io.quarkus.sample.superheroes.fight.schema.Fight;

import io.smallrye.mutiny.Multi;
import io.smallrye.mutiny.operators.multi.processors.UnicastProcessor;

/**
 * In-process replacement of the Kafka {@code fights} topic between the Fight service and the Statistics service.
 * <p>
 *   Like the topic, it accepts every fight the Fight service sends (on the {@code fights} channel) even when nobody
 *   consumes yet, and delivers them all, in order, from the earliest one once the Statistics service starts consuming
 *   (on the {@code fights-topic} channel). The Statistics service only starts pulling fights when its first statistics
 *   client connects, as it did with the original Kafka consumer.
 * </p>
 */
@ApplicationScoped
public class FightsTopic {
  static final String PRODUCER_CHANNEL_NAME = "fights";
  static final String CONSUMER_CHANNEL_NAME = "fights-topic";

  private final UnicastProcessor<Fight> topic = UnicastProcessor.create();

  @Incoming(PRODUCER_CHANNEL_NAME)
  public void append(Fight fight) {
    this.topic.onNext(fight);
  }

  @Outgoing(CONSUMER_CHANNEL_NAME)
  public Multi<Fight> fromEarliest() {
    return this.topic;
  }
}
