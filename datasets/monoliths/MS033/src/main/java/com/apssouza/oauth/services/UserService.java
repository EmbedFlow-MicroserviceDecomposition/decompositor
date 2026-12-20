package com.apssouza.oauth.services;

import com.apssouza.oauth.pojos.User;

public interface UserService {

    User getUserByEmail(String email);
}
