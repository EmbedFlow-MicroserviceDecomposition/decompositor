package io.quarkus.sample.superheroes.fight.api.model;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.annotation.JsonCreator;
import com.fasterxml.jackson.annotation.JsonTypeName;
import com.fasterxml.jackson.annotation.JsonValue;
import io.quarkus.sample.superheroes.fight.api.model.Hero;
import io.quarkus.sample.superheroes.fight.api.model.Villain;
import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

import com.fasterxml.jackson.annotation.JsonProperty;

/**
  * A fight between one hero and one villain
 **/
@com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
public class Fighters  {

    @jakarta.validation.constraints.NotNull
    @jakarta.validation.Valid
    private Hero hero;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.Valid
    private Villain villain;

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

    public Fighters hero(Hero hero) {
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

    public Fighters villain(Villain villain) {
        this.villain = villain;
        return this;
    }

    /**
     * Create a string representation of this pojo.
     **/
    @Override
    public String toString() {
        StringBuilder sb = new StringBuilder();
        sb.append("class Fighters {\n");

        sb.append("    hero: ").append(toIndentedString(hero)).append("\n");
        sb.append("    villain: ").append(toIndentedString(villain)).append("\n");
        
        sb.append("}");
        return sb.toString();
    }

    /**
     * Compares this object to the specified object. The result is
     * {@code true} if and only if the argument is not
     * {@code null} and is a {@code Fighters} object that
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

        Fighters model = (Fighters) obj;

        return java.util.Objects.equals(hero, model.hero) &&
        java.util.Objects.equals(villain, model.villain);
    }

    /**
     * Returns a hash code for a {@code Fighters}.
     *
     * @return a hash code value for a {@code Fighters}.
     **/
    @Override
    public int hashCode() {
        return java.util.Objects.hash(hero,
        villain);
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
      * A fight between one hero and one villain
     **/
    @com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
    public static class FightersQueryParam  {

        /**
          * A fight between one hero and one villain
         **/
        @jakarta.ws.rs.QueryParam("hero")
        private Hero hero;
        /**
          * A fight between one hero and one villain
         **/
        @jakarta.ws.rs.QueryParam("villain")
        private Villain villain;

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

        public FightersQueryParam hero(Hero hero) {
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

        public FightersQueryParam villain(Villain villain) {
            this.villain = villain;
            return this;
        }

        /**
         * Create a string representation of this pojo.
         **/
        @Override
        public String toString() {
            StringBuilder sb = new StringBuilder();
            sb.append("class FightersQueryParam {\n");

            sb.append("    hero: ").append(toIndentedString(hero)).append("\n");
            sb.append("    villain: ").append(toIndentedString(villain)).append("\n");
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
