package com.apssouza.reminder.listeners;

import com.apssouza.reminder.events.TodoChangedEvent;
import com.apssouza.reminder.monitors.TodoStoreEventChanges;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;

/**
 * ToDo Changed listener.
 *
 * @author apssouza
 */
@Component
public class TodoChangedListener {

    @Autowired
    TodoStoreEventChanges changesMonitor;

    @EventListener
    public void onTodoChange(TodoChangedEvent event) {
        changesMonitor.addNewEvent(event);
        
    }

}
