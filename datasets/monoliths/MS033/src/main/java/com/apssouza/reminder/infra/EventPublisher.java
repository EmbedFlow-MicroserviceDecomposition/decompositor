package com.apssouza.reminder.infra;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.stereotype.Component;

/** In-process replacement of the todo-infra publisher: the Kafka stream to mail-service is dropped. */
@Component
public class EventPublisher {

    private final ApplicationEventPublisher publisher;

    @Autowired
    public EventPublisher(ApplicationEventPublisher publisher) {
        this.publisher = publisher;
    }

    public void publish(AppEvent event) {
        publisher.publishEvent(event);
    }

    public void stream(AppEvent event) {
        // formerly sent to Kafka for mail-service, which is out of scope
    }
}
