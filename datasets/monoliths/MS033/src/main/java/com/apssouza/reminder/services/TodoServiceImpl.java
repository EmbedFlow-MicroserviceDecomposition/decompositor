package com.apssouza.reminder.services;

import com.apssouza.reminder.entities.ToDo;
import com.apssouza.reminder.events.TodoCreatedEvent;
import com.apssouza.reminder.infra.EventPublisher;
import com.apssouza.reminder.repositories.TodoRepository;
import java.util.List;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

@Service("reminderTodoService")
public class TodoServiceImpl implements TodoService {

    @Autowired
    private TodoRepository todoRepository;

    @Autowired
    private EventPublisher publisher;

    @Override
    public List<ToDo> all() {
        return this.todoRepository.findAll();
    }

    @Override
    public ToDo save(ToDo todo) {
        ToDo savedTodo = this.todoRepository.save(todo);
        this.publisher.stream(new TodoCreatedEvent(savedTodo));
        return savedTodo;
    }

    @Override
    public List<ToDo> getByUserEmail(String email) {
        return this.todoRepository.findByUserEmail(email);
    }
}
