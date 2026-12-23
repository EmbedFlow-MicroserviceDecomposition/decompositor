package io.quarkus.sample.superheroes.hero.api.model;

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
  * Partial hero update - all fields are optional
 **/
// Alphabetical order, as written by the reflection-free serializers that rest-heroes/rest-villains enable
@com.fasterxml.jackson.annotation.JsonPropertyOrder(alphabetic = true)
@com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
public class HeroPatch  {

    private Long id;
    @jakarta.validation.constraints.Size(min = 3)
    @jakarta.validation.constraints.Size(max = 50)
    @jakarta.validation.Valid
    private String name;
    private String otherName;
    @jakarta.validation.constraints.Min(0)
    @jakarta.validation.Valid
    private Integer level;
    private String picture;
    private String powers;

    /**
    * Get id
    * @return id
    **/
    @JsonProperty("id")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public Long getId() {
        return id;
    }

    /**
     * Set id
     **/
    @JsonProperty("id")
    public void setId(Long id) {
        this.id = id;
    }

    public HeroPatch id(Long id) {
        this.id = id;
        return this;
    }

    /**
    * Get name
    * @return name
    **/
    @JsonProperty("name")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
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

    public HeroPatch name(String name) {
        this.name = name;
        return this;
    }

    /**
    * Get otherName
    * @return otherName
    **/
    @JsonProperty("otherName")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public String getOtherName() {
        return otherName;
    }

    /**
     * Set otherName
     **/
    @JsonProperty("otherName")
    public void setOtherName(String otherName) {
        this.otherName = otherName;
    }

    public HeroPatch otherName(String otherName) {
        this.otherName = otherName;
        return this;
    }

    /**
    * Get level
    * minimum: 0
    * @return level
    **/
    @JsonProperty("level")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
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

    public HeroPatch level(Integer level) {
        this.level = level;
        return this;
    }

    /**
    * Get picture
    * @return picture
    **/
    @JsonProperty("picture")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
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

    public HeroPatch picture(String picture) {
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

    public HeroPatch powers(String powers) {
        this.powers = powers;
        return this;
    }

    /**
     * Create a string representation of this pojo.
     **/
    @Override
    public String toString() {
        StringBuilder sb = new StringBuilder();
        sb.append("class HeroPatch {\n");

        sb.append("    id: ").append(toIndentedString(id)).append("\n");
        sb.append("    name: ").append(toIndentedString(name)).append("\n");
        sb.append("    otherName: ").append(toIndentedString(otherName)).append("\n");
        sb.append("    level: ").append(toIndentedString(level)).append("\n");
        sb.append("    picture: ").append(toIndentedString(picture)).append("\n");
        sb.append("    powers: ").append(toIndentedString(powers)).append("\n");
        
        sb.append("}");
        return sb.toString();
    }

    /**
     * Compares this object to the specified object. The result is
     * {@code true} if and only if the argument is not
     * {@code null} and is a {@code HeroPatch} object that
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

        HeroPatch model = (HeroPatch) obj;

        return java.util.Objects.equals(id, model.id) &&
        java.util.Objects.equals(name, model.name) &&
        java.util.Objects.equals(otherName, model.otherName) &&
        java.util.Objects.equals(level, model.level) &&
        java.util.Objects.equals(picture, model.picture) &&
        java.util.Objects.equals(powers, model.powers);
    }

    /**
     * Returns a hash code for a {@code HeroPatch}.
     *
     * @return a hash code value for a {@code HeroPatch}.
     **/
    @Override
    public int hashCode() {
        return java.util.Objects.hash(id,
        name,
        otherName,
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
      * Partial hero update - all fields are optional
     **/
    @com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
    public static class HeroPatchQueryParam  {

        /**
          * Partial hero update - all fields are optional
         **/
        @jakarta.ws.rs.QueryParam("id")
        private Long id;
        /**
          * Partial hero update - all fields are optional
         **/
        @jakarta.ws.rs.QueryParam("name")
    @jakarta.validation.constraints.Size(min = 3)
    @jakarta.validation.constraints.Size(max = 50)
    @jakarta.validation.Valid
        private String name;
        /**
          * Partial hero update - all fields are optional
         **/
        @jakarta.ws.rs.QueryParam("otherName")
        private String otherName;
        /**
          * Partial hero update - all fields are optional
         **/
        @jakarta.ws.rs.QueryParam("level")
    @jakarta.validation.constraints.Min(0)
    @jakarta.validation.Valid
        private Integer level;
        /**
          * Partial hero update - all fields are optional
         **/
        @jakarta.ws.rs.QueryParam("picture")
        private String picture;
        /**
          * Partial hero update - all fields are optional
         **/
        @jakarta.ws.rs.QueryParam("powers")
        private String powers;

        /**
        * Get id
        * @return id
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("id")
        public Long getId() {
            return id;
        }

        /**
         * Set id
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("id")
        public void setId(Long id) {
            this.id = id;
        }

        public HeroPatchQueryParam id(Long id) {
            this.id = id;
            return this;
        }

        /**
        * Get name
        * @return name
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("name")
    @jakarta.validation.constraints.Size(min = 3)
    @jakarta.validation.constraints.Size(max = 50)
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

        public HeroPatchQueryParam name(String name) {
            this.name = name;
            return this;
        }

        /**
        * Get otherName
        * @return otherName
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("otherName")
        public String getOtherName() {
            return otherName;
        }

        /**
         * Set otherName
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("otherName")
        public void setOtherName(String otherName) {
            this.otherName = otherName;
        }

        public HeroPatchQueryParam otherName(String otherName) {
            this.otherName = otherName;
            return this;
        }

        /**
        * Get level
        * minimum: 0
        * @return level
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("level")
    @jakarta.validation.constraints.Min(0)
    @jakarta.validation.Valid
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

        public HeroPatchQueryParam level(Integer level) {
            this.level = level;
            return this;
        }

        /**
        * Get picture
        * @return picture
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("picture")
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

        public HeroPatchQueryParam picture(String picture) {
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

        public HeroPatchQueryParam powers(String powers) {
            this.powers = powers;
            return this;
        }

        /**
         * Create a string representation of this pojo.
         **/
        @Override
        public String toString() {
            StringBuilder sb = new StringBuilder();
            sb.append("class HeroPatchQueryParam {\n");

            sb.append("    id: ").append(toIndentedString(id)).append("\n");
            sb.append("    name: ").append(toIndentedString(name)).append("\n");
            sb.append("    otherName: ").append(toIndentedString(otherName)).append("\n");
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
