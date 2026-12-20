package com.apssouza.clients;

import com.apssouza.pojos.Todo;
import com.apssouza.pojos.User;
import java.util.List;

/** Formerly a Feign client to the reminder service. */
public interface TodoClient {

    List<User> getAll();

    List<Todo> getTodoByUserEmaill(String email);

    Todo createTodo(Todo todo);
}
