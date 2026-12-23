package io.quarkus.sample.superheroes.narration.api.resources;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

import java.util.List;
import java.util.Map;

/**
  * Narration API
  * <p>This API allows Narration using OpenAI</p>
  */
@jakarta.ws.rs.Path("/api/narration/hello")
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
