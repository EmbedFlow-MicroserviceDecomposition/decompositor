package io.quarkus.sample.superheroes.narration.api.model;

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
  * The generated image from the narration
 **/
@com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
public class FightImage  {

    private String imageUrl;

    /**
    * Get imageUrl
    * @return imageUrl
    **/
    @JsonProperty("imageUrl")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public String getImageUrl() {
        return imageUrl;
    }

    /**
     * Set imageUrl
     **/
    @JsonProperty("imageUrl")
    public void setImageUrl(String imageUrl) {
        this.imageUrl = imageUrl;
    }

    public FightImage imageUrl(String imageUrl) {
        this.imageUrl = imageUrl;
        return this;
    }

    /**
     * Create a string representation of this pojo.
     **/
    @Override
    public String toString() {
        StringBuilder sb = new StringBuilder();
        sb.append("class FightImage {\n");

        sb.append("    imageUrl: ").append(toIndentedString(imageUrl)).append("\n");
        
        sb.append("}");
        return sb.toString();
    }

    /**
     * Compares this object to the specified object. The result is
     * {@code true} if and only if the argument is not
     * {@code null} and is a {@code FightImage} object that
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

        FightImage model = (FightImage) obj;

        return java.util.Objects.equals(imageUrl, model.imageUrl);
    }

    /**
     * Returns a hash code for a {@code FightImage}.
     *
     * @return a hash code value for a {@code FightImage}.
     **/
    @Override
    public int hashCode() {
    return java.util.Objects.hash(imageUrl);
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
      * The generated image from the narration
     **/
    @com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
    public static class FightImageQueryParam  {

        /**
          * The generated image from the narration
         **/
        @jakarta.ws.rs.QueryParam("imageUrl")
        private String imageUrl;

        /**
        * Get imageUrl
        * @return imageUrl
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("imageUrl")
        public String getImageUrl() {
            return imageUrl;
        }

        /**
         * Set imageUrl
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("imageUrl")
        public void setImageUrl(String imageUrl) {
            this.imageUrl = imageUrl;
        }

        public FightImageQueryParam imageUrl(String imageUrl) {
            this.imageUrl = imageUrl;
            return this;
        }

        /**
         * Create a string representation of this pojo.
         **/
        @Override
        public String toString() {
            StringBuilder sb = new StringBuilder();
            sb.append("class FightImageQueryParam {\n");

            sb.append("    imageUrl: ").append(toIndentedString(imageUrl)).append("\n");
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
