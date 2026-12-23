package io.quarkus.sample.superheroes.fight.api.model;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.annotation.JsonCreator;
import com.fasterxml.jackson.annotation.JsonTypeName;
import com.fasterxml.jackson.annotation.JsonValue;
import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

import com.fasterxml.jackson.annotation.JsonProperty;

/**
  * The hero fighting against the villain
 **/
@com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
public class Hero  {

    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
    private String name;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.Valid
    private Integer level;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
    private String picture;
    private String powers;

    /**
    * Get name
    * @return name
    **/
    @JsonProperty("name")
    public String getName() {
        return name;
    }

    /**
     * Set name
     **/
    @JsonProperty("name")
    public void setName(String name) {
        this.name = name;
    }

    public Hero name(String name) {
        this.name = name;
        return this;
    }

    /**
    * Get level
    * @return level
    **/
    @JsonProperty("level")
    public Integer getLevel() {
        return level;
    }

    /**
     * Set level
     **/
    @JsonProperty("level")
    public void setLevel(Integer level) {
        this.level = level;
    }

    public Hero level(Integer level) {
        this.level = level;
        return this;
    }

    /**
    * Get picture
    * @return picture
    **/
    @JsonProperty("picture")
    public String getPicture() {
        return picture;
    }

    /**
     * Set picture
     **/
    @JsonProperty("picture")
    public void setPicture(String picture) {
        this.picture = picture;
    }

    public Hero picture(String picture) {
        this.picture = picture;
        return this;
    }

    /**
    * Get powers
    * @return powers
    **/
    @JsonProperty("powers")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public String getPowers() {
        return powers;
    }

    /**
     * Set powers
     **/
    @JsonProperty("powers")
    public void setPowers(String powers) {
        this.powers = powers;
    }

    public Hero powers(String powers) {
        this.powers = powers;
        return this;
    }

    /**
     * Create a string representation of this pojo.
     **/
    @Override
    public String toString() {
        StringBuilder sb = new StringBuilder();
        sb.append("class Hero {\n");

        sb.append("    name: ").append(toIndentedString(name)).append("\n");
        sb.append("    level: ").append(toIndentedString(level)).append("\n");
        sb.append("    picture: ").append(toIndentedString(picture)).append("\n");
        sb.append("    powers: ").append(toIndentedString(powers)).append("\n");
        
        sb.append("}");
        return sb.toString();
    }

    /**
     * Compares this object to the specified object. The result is
     * {@code true} if and only if the argument is not
     * {@code null} and is a {@code Hero} object that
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

        Hero model = (Hero) obj;

        return java.util.Objects.equals(name, model.name) &&
        java.util.Objects.equals(level, model.level) &&
        java.util.Objects.equals(picture, model.picture) &&
        java.util.Objects.equals(powers, model.powers);
    }

    /**
     * Returns a hash code for a {@code Hero}.
     *
     * @return a hash code value for a {@code Hero}.
     **/
    @Override
    public int hashCode() {
        return java.util.Objects.hash(name,
        level,
        picture,
        powers);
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
      * The hero fighting against the villain
     **/
    @com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
    public static class HeroQueryParam  {

        /**
          * The hero fighting against the villain
         **/
        @jakarta.ws.rs.QueryParam("name")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        private String name;
        /**
          * The hero fighting against the villain
         **/
        @jakarta.ws.rs.QueryParam("level")
        private Integer level;
        /**
          * The hero fighting against the villain
         **/
        @jakarta.ws.rs.QueryParam("picture")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        private String picture;
        /**
          * The hero fighting against the villain
         **/
        @jakarta.ws.rs.QueryParam("powers")
        private String powers;

        /**
        * Get name
        * @return name
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("name")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        public String getName() {
            return name;
        }

        /**
         * Set name
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("name")
        public void setName(String name) {
            this.name = name;
        }

        public HeroQueryParam name(String name) {
            this.name = name;
            return this;
        }

        /**
        * Get level
        * @return level
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("level")
        public Integer getLevel() {
            return level;
        }

        /**
         * Set level
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("level")
        public void setLevel(Integer level) {
            this.level = level;
        }

        public HeroQueryParam level(Integer level) {
            this.level = level;
            return this;
        }

        /**
        * Get picture
        * @return picture
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("picture")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        public String getPicture() {
            return picture;
        }

        /**
         * Set picture
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("picture")
        public void setPicture(String picture) {
            this.picture = picture;
        }

        public HeroQueryParam picture(String picture) {
            this.picture = picture;
            return this;
        }

        /**
        * Get powers
        * @return powers
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("powers")
        public String getPowers() {
            return powers;
        }

        /**
         * Set powers
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("powers")
        public void setPowers(String powers) {
            this.powers = powers;
        }

        public HeroQueryParam powers(String powers) {
            this.powers = powers;
            return this;
        }

        /**
         * Create a string representation of this pojo.
         **/
        @Override
        public String toString() {
            StringBuilder sb = new StringBuilder();
            sb.append("class HeroQueryParam {\n");

            sb.append("    name: ").append(toIndentedString(name)).append("\n");
            sb.append("    level: ").append(toIndentedString(level)).append("\n");
            sb.append("    picture: ").append(toIndentedString(picture)).append("\n");
            sb.append("    powers: ").append(toIndentedString(powers)).append("\n");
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
