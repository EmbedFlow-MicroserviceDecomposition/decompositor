package com.apssouza.clients;

import com.apssouza.pojos.Todo;
import com.apssouza.pojos.User;
import java.util.List;

/** Formerly a Feign client to the user service. */
public interface UserClient {

    List<User> getAll();

    User getUserByEmail(String email);

    Todo createUser(User user);
}
