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
  * Request for image generation from a narration
 **/
@com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
public class ImageGenerationRequest  {

    @jakarta.validation.constraints.NotNull
    @jakarta.validation.Valid
    private String narration;
    private String winnerPictureUrl;
    private String loserPictureUrl;

    /**
    * Get narration
    * @return narration
    **/
    @JsonProperty("narration")
    public String getNarration() {
        return narration;
    }

    /**
     * Set narration
     **/
    @JsonProperty("narration")
    public void setNarration(String narration) {
        this.narration = narration;
    }

    public ImageGenerationRequest narration(String narration) {
        this.narration = narration;
        return this;
    }

    /**
    * Get winnerPictureUrl
    * @return winnerPictureUrl
    **/
    @JsonProperty("winnerPictureUrl")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public String getWinnerPictureUrl() {
        return winnerPictureUrl;
    }

    /**
     * Set winnerPictureUrl
     **/
    @JsonProperty("winnerPictureUrl")
    public void setWinnerPictureUrl(String winnerPictureUrl) {
        this.winnerPictureUrl = winnerPictureUrl;
    }

    public ImageGenerationRequest winnerPictureUrl(String winnerPictureUrl) {
        this.winnerPictureUrl = winnerPictureUrl;
        return this;
    }

    /**
    * Get loserPictureUrl
    * @return loserPictureUrl
    **/
    @JsonProperty("loserPictureUrl")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public String getLoserPictureUrl() {
        return loserPictureUrl;
    }

    /**
     * Set loserPictureUrl
     **/
    @JsonProperty("loserPictureUrl")
    public void setLoserPictureUrl(String loserPictureUrl) {
        this.loserPictureUrl = loserPictureUrl;
    }

    public ImageGenerationRequest loserPictureUrl(String loserPictureUrl) {
        this.loserPictureUrl = loserPictureUrl;
        return this;
    }

    /**
     * Create a string representation of this pojo.
     **/
    @Override
    public String toString() {
        StringBuilder sb = new StringBuilder();
        sb.append("class ImageGenerationRequest {\n");

        sb.append("    narration: ").append(toIndentedString(narration)).append("\n");
        sb.append("    winnerPictureUrl: ").append(toIndentedString(winnerPictureUrl)).append("\n");
        sb.append("    loserPictureUrl: ").append(toIndentedString(loserPictureUrl)).append("\n");
        
        sb.append("}");
        return sb.toString();
    }

    /**
     * Compares this object to the specified object. The result is
     * {@code true} if and only if the argument is not
     * {@code null} and is a {@code ImageGenerationRequest} object that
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

        ImageGenerationRequest model = (ImageGenerationRequest) obj;

        return java.util.Objects.equals(narration, model.narration) &&
        java.util.Objects.equals(winnerPictureUrl, model.winnerPictureUrl) &&
        java.util.Objects.equals(loserPictureUrl, model.loserPictureUrl);
    }

    /**
     * Returns a hash code for a {@code ImageGenerationRequest}.
     *
     * @return a hash code value for a {@code ImageGenerationRequest}.
     **/
    @Override
    public int hashCode() {
        return java.util.Objects.hash(narration,
        winnerPictureUrl,
        loserPictureUrl);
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
      * Request for image generation from a narration
     **/
    @com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
    public static class ImageGenerationRequestQueryParam  {

        /**
          * Request for image generation from a narration
         **/
        @jakarta.ws.rs.QueryParam("narration")
        private String narration;
        /**
          * Request for image generation from a narration
         **/
        @jakarta.ws.rs.QueryParam("winnerPictureUrl")
        private String winnerPictureUrl;
        /**
          * Request for image generation from a narration
         **/
        @jakarta.ws.rs.QueryParam("loserPictureUrl")
        private String loserPictureUrl;

        /**
        * Get narration
        * @return narration
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("narration")
        public String getNarration() {
            return narration;
        }

        /**
         * Set narration
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("narration")
        public void setNarration(String narration) {
            this.narration = narration;
        }

        public ImageGenerationRequestQueryParam narration(String narration) {
            this.narration = narration;
            return this;
        }

        /**
        * Get winnerPictureUrl
        * @return winnerPictureUrl
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerPictureUrl")
        public String getWinnerPictureUrl() {
            return winnerPictureUrl;
        }

        /**
         * Set winnerPictureUrl
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerPictureUrl")
        public void setWinnerPictureUrl(String winnerPictureUrl) {
            this.winnerPictureUrl = winnerPictureUrl;
        }

        public ImageGenerationRequestQueryParam winnerPictureUrl(String winnerPictureUrl) {
            this.winnerPictureUrl = winnerPictureUrl;
            return this;
        }

        /**
        * Get loserPictureUrl
        * @return loserPictureUrl
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("loserPictureUrl")
        public String getLoserPictureUrl() {
            return loserPictureUrl;
        }

        /**
         * Set loserPictureUrl
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("loserPictureUrl")
        public void setLoserPictureUrl(String loserPictureUrl) {
            this.loserPictureUrl = loserPictureUrl;
        }

        public ImageGenerationRequestQueryParam loserPictureUrl(String loserPictureUrl) {
            this.loserPictureUrl = loserPictureUrl;
            return this;
        }

        /**
         * Create a string representation of this pojo.
         **/
        @Override
        public String toString() {
            StringBuilder sb = new StringBuilder();
            sb.append("class ImageGenerationRequestQueryParam {\n");

            sb.append("    narration: ").append(toIndentedString(narration)).append("\n");
            sb.append("    winnerPictureUrl: ").append(toIndentedString(winnerPictureUrl)).append("\n");
            sb.append("    loserPictureUrl: ").append(toIndentedString(loserPictureUrl)).append("\n");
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
