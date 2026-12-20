package com.idugalic.monolith;

import org.axonframework.commandhandling.CommandBus;
import org.axonframework.commandhandling.SimpleCommandBus;
import org.axonframework.commandhandling.model.AggregateNotFoundException;
import org.axonframework.eventsourcing.EventSourcedAggregate;
import org.axonframework.eventsourcing.EventSourcingRepository;
import org.axonframework.eventsourcing.eventstore.DomainEventStream;
import org.axonframework.eventsourcing.eventstore.EventStorageEngine;
import org.axonframework.eventsourcing.eventstore.EventStore;
import org.axonframework.eventsourcing.eventstore.inmemory.InMemoryEventStorageEngine;
import org.axonframework.messaging.interceptors.BeanValidationInterceptor;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import com.idugalic.commandside.blog.aggregate.BlogPostAggregate;
import com.idugalic.commandside.project.aggregate.ProjectAggregate;
import com.idugalic.common.blog.event.BlogPostCreatedEvent;
import com.idugalic.common.project.event.ProjectCreatedEvent;

/**
 * One command bus and one in memory event store for both modules. Events reach the view handlers through the
 * event bus in the thread of the command, in place of RabbitMQ.
 */
@Configuration
public class CqrsConfiguration {

    @Bean
    CommandBus commandBus() {
        SimpleCommandBus commandBus = new SimpleCommandBus();
        commandBus.registerDispatchInterceptor(new BeanValidationInterceptor<>());
        return commandBus;
    }

    @Bean
    EventStorageEngine eventStorageEngine() {
        return new InMemoryEventStorageEngine();
    }

    @Bean
    EventSourcingRepository<BlogPostAggregate> blogPostAggregateRepository(EventStore eventStore) {
        return repository(BlogPostAggregate.class, BlogPostCreatedEvent.class, eventStore);
    }

    @Bean
    EventSourcingRepository<ProjectAggregate> projectAggregateRepository(EventStore eventStore) {
        return repository(ProjectAggregate.class, ProjectCreatedEvent.class, eventStore);
    }

    /** The services had separate stores: an id of the other aggregate type must stay unknown. */
    private static <T> EventSourcingRepository<T> repository(Class<T> type, final Class<?> creation, final EventStore eventStore) {
        return new EventSourcingRepository<T>(type, eventStore) {
            @Override
            protected EventSourcedAggregate<T> doLoadWithLock(String id, Long expectedVersion) {
                DomainEventStream stream = eventStore.readEvents(id);
                if (!stream.hasNext() || !creation.isInstance(stream.peek().getPayload())) {
                    throw new AggregateNotFoundException(id, "The aggregate was not found in the event store");
                }
                return super.doLoadWithLock(id, expectedVersion);
            }
        };
    }
}
