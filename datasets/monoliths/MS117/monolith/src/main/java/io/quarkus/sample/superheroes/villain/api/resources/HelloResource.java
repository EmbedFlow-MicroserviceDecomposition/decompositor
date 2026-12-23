package io.quarkus.sample.superheroes.villain.api.resources;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

import java.util.List;
import java.util.Map;

/**
  * Villain API
  * <p>This API allows CRUD operations on a villain</p>
  */
@jakarta.ws.rs.Path("/api/villains/hello")
@jakarta.enterprise.context.ApplicationScoped
public interface HelloResource {

     /**
     * Ping hello
     *
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Produces({"text/plain"})
    public String hello(
    );

}
