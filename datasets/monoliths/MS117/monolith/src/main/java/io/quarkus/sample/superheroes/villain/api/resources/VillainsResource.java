package io.quarkus.sample.superheroes.villain.api.resources;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

import java.util.List;
import java.util.Map;

import java.net.URI;
import io.quarkus.sample.superheroes.villain.api.model.Villain;
import io.quarkus.sample.superheroes.villain.api.model.VillainPatch;
/**
  * Villain API
  * <p>This API allows CRUD operations on a villain</p>
  */
@jakarta.ws.rs.Path("/api/villains")
@jakarta.enterprise.context.ApplicationScoped
public interface VillainsResource {

     /**
     * Creates a valid villain
     *
     * @param villain 
     */
    @jakarta.ws.rs.POST
    @jakarta.ws.rs.Consumes({"application/json"})
    public jakarta.ws.rs.core.Response createVillain(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid Villain villain
    );

     /**
     * Delete all villains
     *
     */
    @jakarta.ws.rs.DELETE
    public jakarta.ws.rs.core.Response deleteAllVillains(
    );

     /**
     * Deletes an exiting villain
     *
     * @param id 
     */
    @jakarta.ws.rs.DELETE
    @jakarta.ws.rs.Path("/{id}")
    public jakarta.ws.rs.core.Response deleteVillain(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid @jakarta.ws.rs.PathParam("id")Long id
    );

     /**
     * Completely updates/replaces an exiting villain by replacing it with the passed-in villain
     *
     * @param id 
     * @param villain 
     */
    @jakarta.ws.rs.PUT
    @jakarta.ws.rs.Path("/{id}")
    @jakarta.ws.rs.Consumes({"application/json"})
    public jakarta.ws.rs.core.Response fullyUpdateVillain(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid @jakarta.ws.rs.PathParam("id")Long id, 
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid Villain villain
    );

     /**
     * Returns all the villains from the database
     *
     * @param nameFilter An optional filter parameter to filter results by name
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Produces({"application/json"})
    public List<Villain> getAllVillains(
        @jakarta.validation.Valid @jakarta.ws.rs.QueryParam("name_filter") String nameFilter
    );

     /**
     * Returns a random villain
     *
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Path("/random")
    @jakarta.ws.rs.Produces({"application/json"})
    public jakarta.ws.rs.core.Response getRandomVillain(
    );

     /**
     * Returns a villain for a given identifier
     *
     * @param id 
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Path("/{id}")
    @jakarta.ws.rs.Produces({"application/json"})
    public jakarta.ws.rs.core.Response getVillain(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid @jakarta.ws.rs.PathParam("id")Long id
    );

     /**
     * Partially updates an exiting villain
     *
     * @param id 
     * @param villainPatch 
     */
    @jakarta.ws.rs.PATCH
    @jakarta.ws.rs.Path("/{id}")
    @jakarta.ws.rs.Consumes({"application/json"})
    @jakarta.ws.rs.Produces({"application/json"})
    public jakarta.ws.rs.core.Response partiallyUpdateVillain(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid @jakarta.ws.rs.PathParam("id")Long id, 
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid VillainPatch villainPatch
    );

     /**
     * Completely replace all villains with the passed-in villains
     *
     * @param villain 
     */
    @jakarta.ws.rs.PUT
    @jakarta.ws.rs.Consumes({"application/json"})
    public jakarta.ws.rs.core.Response replaceAllVillains(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid List<@Valid Villain> villain
    );

}
