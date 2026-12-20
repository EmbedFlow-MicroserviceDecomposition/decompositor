package com.apssouza.reminder.events;

import com.apssouza.reminder.annotations.ChangeEvent;
import com.apssouza.reminder.entities.ToDo;
import com.apssouza.reminder.infra.AbstractDomainEvent;

/**
 * To Do created event
 *
 * @author apssouza
 */
@ChangeEvent(ChangeEvent.Type.CREATION)
public class TodoCreatedEvent extends AbstractDomainEvent implements TodoChangedEvent {

    private ToDo todo;

    public TodoCreatedEvent(ToDo todo) {
        this.todo = todo;
    }

    public TodoCreatedEvent() {
    }

    public ToDo getTodo() {
        return todo;
    }

    public void setTodo(ToDo todo) {
        this.todo = todo;
    }

    @Override
    public int getPriority() {
        return this.todo.getPriority();
    }

    @Override
    public String toString() {
        return "TodoChangeEvent{" + "todo=" + todo.getDescription() + '}';
    }

}
