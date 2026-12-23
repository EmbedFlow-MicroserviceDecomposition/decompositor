package io.quarkus.sample.superheroes.fight.api.model;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.annotation.JsonCreator;
import com.fasterxml.jackson.annotation.JsonTypeName;
import com.fasterxml.jackson.annotation.JsonValue;
import io.quarkus.sample.superheroes.fight.api.model.FightLocation;
import io.quarkus.sample.superheroes.fight.api.model.Hero;
import io.quarkus.sample.superheroes.fight.api.model.Villain;
import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

import com.fasterxml.jackson.annotation.JsonProperty;

/**
  * A request to perform a fight between one hero and one villain in a location
 **/
@com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
public class FightRequest  {

    @jakarta.validation.constraints.NotNull
    @jakarta.validation.Valid
    private Hero hero;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.Valid
    private Villain villain;
    private FightLocation location;

    /**
    * Get hero
    * @return hero
    **/
    @JsonProperty("hero")
    public Hero getHero() {
        return hero;
    }

    /**
     * Set hero
     **/
    @JsonProperty("hero")
    public void setHero(Hero hero) {
        this.hero = hero;
    }

    public FightRequest hero(Hero hero) {
        this.hero = hero;
        return this;
    }

    /**
    * Get villain
    * @return villain
    **/
    @JsonProperty("villain")
    public Villain getVillain() {
        return villain;
    }

    /**
     * Set villain
     **/
    @JsonProperty("villain")
    public void setVillain(Villain villain) {
        this.villain = villain;
    }

    public FightRequest villain(Villain villain) {
        this.villain = villain;
        return this;
    }

    /**
    * Get location
    * @return location
    **/
    @JsonProperty("location")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public FightLocation getLocation() {
        return location;
    }

    /**
     * Set location
     **/
    @JsonProperty("location")
    public void setLocation(FightLocation location) {
        this.location = location;
    }

    public FightRequest location(FightLocation location) {
        this.location = location;
        return this;
    }

    /**
     * Create a string representation of this pojo.
     **/
    @Override
    public String toString() {
        StringBuilder sb = new StringBuilder();
        sb.append("class FightRequest {\n");

        sb.append("    hero: ").append(toIndentedString(hero)).append("\n");
        sb.append("    villain: ").append(toIndentedString(villain)).append("\n");
        sb.append("    location: ").append(toIndentedString(location)).append("\n");
        
        sb.append("}");
        return sb.toString();
    }

    /**
     * Compares this object to the specified object. The result is
     * {@code true} if and only if the argument is not
     * {@code null} and is a {@code FightRequest} object that
     * contains the same values as this object.
     *
     * @param   obj   the object to compare with.
     * @return  {@code true} if the objects are the same;
     *          {@code false} otherwise.
     **/
    @Override
    public boolean equals(Object obj) {
        if (this == obj) return true;
        if (obj == null || getClass() != obj.getClass()) return false;

        FightRequest model = (FightRequest) obj;

        return java.util.Objects.equals(hero, model.hero) &&
        java.util.Objects.equals(villain, model.villain) &&
        java.util.Objects.equals(location, model.location);
    }

    /**
     * Returns a hash code for a {@code FightRequest}.
     *
     * @return a hash code value for a {@code FightRequest}.
     **/
    @Override
    public int hashCode() {
        return java.util.Objects.hash(hero,
        villain,
        location);
    }

    /**
     * Convert the given object to string with each line indented by 4 spaces
     * (except the first line).
     */
    private static String toIndentedString(Object o) {
        if (o == null) {
            return "null";
        }
        return o.toString().replace("\n", "\n    ");
    }

    /**
      * A request to perform a fight between one hero and one villain in a location
     **/
    @com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
    public static class FightRequestQueryParam  {

        /**
          * A request to perform a fight between one hero and one villain in a location
         **/
        @jakarta.ws.rs.QueryParam("hero")
        private Hero hero;
        /**
          * A request to perform a fight between one hero and one villain in a location
         **/
        @jakarta.ws.rs.QueryParam("villain")
        private Villain villain;
        /**
          * A request to perform a fight between one hero and one villain in a location
         **/
        @jakarta.ws.rs.QueryParam("location")
        private FightLocation location;

        /**
        * Get hero
        * @return hero
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("hero")
        public Hero getHero() {
            return hero;
        }

        /**
         * Set hero
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("hero")
        public void setHero(Hero hero) {
            this.hero = hero;
        }

        public FightRequestQueryParam hero(Hero hero) {
            this.hero = hero;
            return this;
        }

        /**
        * Get villain
        * @return villain
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("villain")
        public Villain getVillain() {
            return villain;
        }

        /**
         * Set villain
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("villain")
        public void setVillain(Villain villain) {
            this.villain = villain;
        }

        public FightRequestQueryParam villain(Villain villain) {
            this.villain = villain;
            return this;
        }

        /**
        * Get location
        * @return location
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("location")
        public FightLocation getLocation() {
            return location;
        }

        /**
         * Set location
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("location")
        public void setLocation(FightLocation location) {
            this.location = location;
        }

        public FightRequestQueryParam location(FightLocation location) {
            this.location = location;
            return this;
        }

        /**
         * Create a string representation of this pojo.
         **/
        @Override
        public String toString() {
            StringBuilder sb = new StringBuilder();
            sb.append("class FightRequestQueryParam {\n");

            sb.append("    hero: ").append(toIndentedString(hero)).append("\n");
            sb.append("    villain: ").append(toIndentedString(villain)).append("\n");
            sb.append("    location: ").append(toIndentedString(location)).append("\n");
            sb.append("}");
            return sb.toString();
        }

        /**
         * Convert the given object to string with each line indented by 4 spaces
         * (except the first line).
         */
        private static String toIndentedString(Object o) {
            if (o == null) {
                return "null";
            }
            return o.toString().replace("\n", "\n    ");
        }
    }}
