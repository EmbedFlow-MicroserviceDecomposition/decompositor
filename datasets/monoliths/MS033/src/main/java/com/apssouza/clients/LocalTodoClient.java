package com.apssouza.clients;

import com.apssouza.pojos.Todo;
import com.apssouza.pojos.User;
import com.apssouza.reminder.entities.ToDo;
import com.apssouza.reminder.services.TodoService;
import com.fasterxml.jackson.core.type.TypeReference;
import java.util.List;
import java.util.concurrent.Callable;
import javax.validation.ConstraintViolationException;
import javax.validation.Validator;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

@Component
public class LocalTodoClient implements TodoClient {

    @Autowired
    private TodoService reminder;

    @Autowired
    private Validator validator;

    @Autowired
    private LocalCall calls;

    @Override
    public List<User> getAll() {
        return calls.execute("todo", "TodoClient#getAll()", new Callable<List<User>>() {
            @Override
            public List<User> call() throws Exception {
                return calls.convert(reminder.all(), new TypeReference<List<User>>() {
                });
            }
        });
    }

    @Override
    public List<Todo> getTodoByUserEmaill(final String email) {
        return calls.execute("todo", "TodoClient#getTodoByUserEmaill(String)", new Callable<List<Todo>>() {
            @Override
            public List<Todo> call() throws Exception {
                return calls.convert(reminder.getByUserEmail(email), new TypeReference<List<Todo>>() {
                });
            }
        });
    }

    @Override
    public Todo createTodo(final Todo todo) {
        return calls.execute("todo", "TodoClient#createTodo(Todo)", new Callable<Todo>() {
            @Override
            public Todo call() throws Exception {
                ToDo entity = calls.convert(todo, ToDo.class);
                if (!validator.validate(entity).isEmpty()) {
                    throw new ConstraintViolationException(validator.validate(entity));
                }
                reminder.save(entity);
                // the reminder service answered 201 with an empty body
                return null;
            }
        });
    }
}
