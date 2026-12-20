package com.apssouza.reminder.monitors;

import com.apssouza.reminder.entities.ToDo;
import com.apssouza.reminder.events.TodoCreatedEvent;
import com.apssouza.reminder.events.TodoUpdatedEvent;
import com.apssouza.reminder.helpers.AutowireHelper;
import com.apssouza.reminder.infra.EventPublisher;
import javax.persistence.PostPersist;
import javax.persistence.PostUpdate;
import org.springframework.beans.factory.annotation.Autowired;

/**
 * ToDo's entity listener
 *
 * @author apssouza
 */
public class ToDoEntityListener {

    @Autowired
    private EventPublisher publisher;

    @PostPersist
    public void onPersist(ToDo todo) {
        //ToDoPersistenceMonitor is not a spring managed been, so we need to inject 
        //  publisher using this simple helper
        AutowireHelper.autowire(this, this.publisher);
        this.publisher.publish(new TodoCreatedEvent(todo));
    }

    @PostUpdate
    public void onUpdate(ToDo todo) {
        AutowireHelper.autowire(this, this.publisher);
        this.publisher.publish(new TodoUpdatedEvent(todo));
    }

}
