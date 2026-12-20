package com.apssouza.reminder.services;

import com.apssouza.reminder.entities.ToDo;
import java.util.List;

public interface TodoService {

    List<ToDo> all();

    ToDo save(ToDo todo);

    List<ToDo> getByUserEmail(String email);
}
