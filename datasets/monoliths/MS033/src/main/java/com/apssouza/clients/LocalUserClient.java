package com.apssouza.clients;

import com.apssouza.pojos.Todo;
import com.apssouza.pojos.User;
import com.apssouza.user.exceptions.DataNotFoundException;
import com.apssouza.user.services.AccountService;
import com.fasterxml.jackson.core.type.TypeReference;
import java.util.List;
import java.util.concurrent.Callable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

@Component
public class LocalUserClient implements UserClient {

    @Autowired
    private AccountService accounts;

    @Autowired
    private LocalCall calls;

    @Override
    public List<User> getAll() {
        return calls.execute("user", "UserClient#getAll()", new Callable<List<User>>() {
            @Override
            public List<User> call() throws Exception {
                return calls.convert(accounts.all(), new TypeReference<List<User>>() {
                });
            }
        });
    }

    @Override
    public User getUserByEmail(final String email) {
        return calls.execute("user", "UserClient#getUserByEmail(String)", new Callable<User>() {
            @Override
            public User call() throws Exception {
                return calls.convert(accounts.findByEmail(email)
                        .orElseThrow(() -> new DataNotFoundException("user not found")), User.class);
            }
        });
    }

    @Override
    public Todo createUser(User user) {
        // no gateway route ever called this
        throw new UnsupportedOperationException();
    }
}
