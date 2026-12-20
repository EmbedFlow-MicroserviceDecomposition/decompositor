package com.apssouza.reminder.events;

import com.apssouza.reminder.entities.ToDo;
import com.fasterxml.jackson.annotation.JsonIgnore;

/**
 * Interface To Do changed event
 *
 * @author apssouza
 */
public interface TodoChangedEvent {

    @JsonIgnore
    int getPriority();

    ToDo getTodo();

}
