package com.apssouza.reminder.repositories;


import com.apssouza.reminder.entities.Category;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * @author apssouza
 */
@Repository
public interface CategoryRepository  extends JpaRepository<Category, Long>  {
    
}
