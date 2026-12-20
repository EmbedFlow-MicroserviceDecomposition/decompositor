package com.apssouza.oauth.services;

import com.apssouza.oauth.pojos.User;
import com.apssouza.user.entities.Account;
import com.apssouza.user.services.AccountService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

@Component("oauthUserService")
public class UserServiceImpl implements UserService {

    @Autowired
    private AccountService accounts;

    @Override
    public User getUserByEmail(String email) {
        Account account = accounts.findByEmail(email).orElse(null);
        // an unknown user gave the original an empty fallback object, hence its odd error message
        return account == null ? new User() : new User(account.getId(), account.getEmail(), account.getPassword());
    }
}
