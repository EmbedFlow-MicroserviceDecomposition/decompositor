package io.quarkus.sample.superheroes.hero.api.resources;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

import java.util.List;
import java.util.Map;

/**
  * Hero API
  * <p>This API allows CRUD operations on a hero</p>
  */
@jakarta.ws.rs.Path("/api/heroes/hello")
@jakarta.enterprise.context.ApplicationScoped
public interface HelloResource {

     /**
     * Ping hello
     *
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Produces({"text/plain"})
    public io.smallrye.mutiny.Uni<String> hello(
    );

}
