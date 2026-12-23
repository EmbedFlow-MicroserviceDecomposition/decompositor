package io.quarkus.sample.superheroes.narration.api.resources;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

import java.util.List;
import java.util.Map;

import io.quarkus.sample.superheroes.narration.api.model.Fight;
import io.quarkus.sample.superheroes.narration.api.model.FightImage;
import io.quarkus.sample.superheroes.narration.api.model.ImageGenerationRequest;
/**
  * Narration API
  * <p>This API allows Narration using OpenAI</p>
  */
@jakarta.ws.rs.Path("/api/narration")
@jakarta.enterprise.context.ApplicationScoped
public interface NarrationResource {

     /**
     * Generate an image from a narration
     *
     * @param imageGenerationRequest 
     */
    @jakarta.ws.rs.POST
    @jakarta.ws.rs.Path("/image")
    @jakarta.ws.rs.Consumes({"application/json"})
    @jakarta.ws.rs.Produces({"application/json"})
    public FightImage generateImageFromNarration(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid ImageGenerationRequest imageGenerationRequest
    );

     /**
     * Creates a narration for the fight
     *
     * @param fight 
     */
    @jakarta.ws.rs.POST
    @jakarta.ws.rs.Consumes({"application/json"})
    @jakarta.ws.rs.Produces({"text/plain"})
    public String narrate(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid Fight fight
    );

}
