package io.quarkus.sample.superheroes.narration.api.model;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.annotation.JsonCreator;
import com.fasterxml.jackson.annotation.JsonTypeName;
import com.fasterxml.jackson.annotation.JsonValue;
import io.quarkus.sample.superheroes.narration.api.model.FightLocation;
import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

import com.fasterxml.jackson.annotation.JsonProperty;

/**
  * The fight that is narrated
 **/
@com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
public class Fight  {

    private String winnerName;
    private Integer winnerLevel;
    private String winnerPowers;
    private String loserName;
    private Integer loserLevel;
    private String loserPowers;
    private String winnerTeam;
    private String loserTeam;
    private FightLocation location;

    /**
    * Get winnerName
    * @return winnerName
    **/
    @JsonProperty("winnerName")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public String getWinnerName() {
        return winnerName;
    }

    /**
     * Set winnerName
     **/
    @JsonProperty("winnerName")
    public void setWinnerName(String winnerName) {
        this.winnerName = winnerName;
    }

    public Fight winnerName(String winnerName) {
        this.winnerName = winnerName;
        return this;
    }

    /**
    * Get winnerLevel
    * @return winnerLevel
    **/
    @JsonProperty("winnerLevel")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public Integer getWinnerLevel() {
        return winnerLevel;
    }

    /**
     * Set winnerLevel
     **/
    @JsonProperty("winnerLevel")
    public void setWinnerLevel(Integer winnerLevel) {
        this.winnerLevel = winnerLevel;
    }

    public Fight winnerLevel(Integer winnerLevel) {
        this.winnerLevel = winnerLevel;
        return this;
    }

    /**
    * Get winnerPowers
    * @return winnerPowers
    **/
    @JsonProperty("winnerPowers")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public String getWinnerPowers() {
        return winnerPowers;
    }

    /**
     * Set winnerPowers
     **/
    @JsonProperty("winnerPowers")
    public void setWinnerPowers(String winnerPowers) {
        this.winnerPowers = winnerPowers;
    }

    public Fight winnerPowers(String winnerPowers) {
        this.winnerPowers = winnerPowers;
        return this;
    }

    /**
    * Get loserName
    * @return loserName
    **/
    @JsonProperty("loserName")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public String getLoserName() {
        return loserName;
    }

    /**
     * Set loserName
     **/
    @JsonProperty("loserName")
    public void setLoserName(String loserName) {
        this.loserName = loserName;
    }

    public Fight loserName(String loserName) {
        this.loserName = loserName;
        return this;
    }

    /**
    * Get loserLevel
    * @return loserLevel
    **/
    @JsonProperty("loserLevel")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public Integer getLoserLevel() {
        return loserLevel;
    }

    /**
     * Set loserLevel
     **/
    @JsonProperty("loserLevel")
    public void setLoserLevel(Integer loserLevel) {
        this.loserLevel = loserLevel;
    }

    public Fight loserLevel(Integer loserLevel) {
        this.loserLevel = loserLevel;
        return this;
    }

    /**
    * Get loserPowers
    * @return loserPowers
    **/
    @JsonProperty("loserPowers")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public String getLoserPowers() {
        return loserPowers;
    }

    /**
     * Set loserPowers
     **/
    @JsonProperty("loserPowers")
    public void setLoserPowers(String loserPowers) {
        this.loserPowers = loserPowers;
    }

    public Fight loserPowers(String loserPowers) {
        this.loserPowers = loserPowers;
        return this;
    }

    /**
    * Get winnerTeam
    * @return winnerTeam
    **/
    @JsonProperty("winnerTeam")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public String getWinnerTeam() {
        return winnerTeam;
    }

    /**
     * Set winnerTeam
     **/
    @JsonProperty("winnerTeam")
    public void setWinnerTeam(String winnerTeam) {
        this.winnerTeam = winnerTeam;
    }

    public Fight winnerTeam(String winnerTeam) {
        this.winnerTeam = winnerTeam;
        return this;
    }

    /**
    * Get loserTeam
    * @return loserTeam
    **/
    @JsonProperty("loserTeam")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public String getLoserTeam() {
        return loserTeam;
    }

    /**
     * Set loserTeam
     **/
    @JsonProperty("loserTeam")
    public void setLoserTeam(String loserTeam) {
        this.loserTeam = loserTeam;
    }

    public Fight loserTeam(String loserTeam) {
        this.loserTeam = loserTeam;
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

    public Fight location(FightLocation location) {
        this.location = location;
        return this;
    }

    /**
     * Create a string representation of this pojo.
     **/
    @Override
    public String toString() {
        StringBuilder sb = new StringBuilder();
        sb.append("class Fight {\n");

        sb.append("    winnerName: ").append(toIndentedString(winnerName)).append("\n");
        sb.append("    winnerLevel: ").append(toIndentedString(winnerLevel)).append("\n");
        sb.append("    winnerPowers: ").append(toIndentedString(winnerPowers)).append("\n");
        sb.append("    loserName: ").append(toIndentedString(loserName)).append("\n");
        sb.append("    loserLevel: ").append(toIndentedString(loserLevel)).append("\n");
        sb.append("    loserPowers: ").append(toIndentedString(loserPowers)).append("\n");
        sb.append("    winnerTeam: ").append(toIndentedString(winnerTeam)).append("\n");
        sb.append("    loserTeam: ").append(toIndentedString(loserTeam)).append("\n");
        sb.append("    location: ").append(toIndentedString(location)).append("\n");
        
        sb.append("}");
        return sb.toString();
    }

    /**
     * Compares this object to the specified object. The result is
     * {@code true} if and only if the argument is not
     * {@code null} and is a {@code Fight} object that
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

        Fight model = (Fight) obj;

        return java.util.Objects.equals(winnerName, model.winnerName) &&
        java.util.Objects.equals(winnerLevel, model.winnerLevel) &&
        java.util.Objects.equals(winnerPowers, model.winnerPowers) &&
        java.util.Objects.equals(loserName, model.loserName) &&
        java.util.Objects.equals(loserLevel, model.loserLevel) &&
        java.util.Objects.equals(loserPowers, model.loserPowers) &&
        java.util.Objects.equals(winnerTeam, model.winnerTeam) &&
        java.util.Objects.equals(loserTeam, model.loserTeam) &&
        java.util.Objects.equals(location, model.location);
    }

    /**
     * Returns a hash code for a {@code Fight}.
     *
     * @return a hash code value for a {@code Fight}.
     **/
    @Override
    public int hashCode() {
        return java.util.Objects.hash(winnerName,
        winnerLevel,
        winnerPowers,
        loserName,
        loserLevel,
        loserPowers,
        winnerTeam,
        loserTeam,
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
      * The fight that is narrated
     **/
    @com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
    public static class FightQueryParam  {

        /**
          * The fight that is narrated
         **/
        @jakarta.ws.rs.QueryParam("winnerName")
        private String winnerName;
        /**
          * The fight that is narrated
         **/
        @jakarta.ws.rs.QueryParam("winnerLevel")
        private Integer winnerLevel;
        /**
          * The fight that is narrated
         **/
        @jakarta.ws.rs.QueryParam("winnerPowers")
        private String winnerPowers;
        /**
          * The fight that is narrated
         **/
        @jakarta.ws.rs.QueryParam("loserName")
        private String loserName;
        /**
          * The fight that is narrated
         **/
        @jakarta.ws.rs.QueryParam("loserLevel")
        private Integer loserLevel;
        /**
          * The fight that is narrated
         **/
        @jakarta.ws.rs.QueryParam("loserPowers")
        private String loserPowers;
        /**
          * The fight that is narrated
         **/
        @jakarta.ws.rs.QueryParam("winnerTeam")
        private String winnerTeam;
        /**
          * The fight that is narrated
         **/
        @jakarta.ws.rs.QueryParam("loserTeam")
        private String loserTeam;
        /**
          * The fight that is narrated
         **/
        @jakarta.ws.rs.QueryParam("location")
        private FightLocation location;

        /**
        * Get winnerName
        * @return winnerName
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerName")
        public String getWinnerName() {
            return winnerName;
        }

        /**
         * Set winnerName
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerName")
        public void setWinnerName(String winnerName) {
            this.winnerName = winnerName;
        }

        public FightQueryParam winnerName(String winnerName) {
            this.winnerName = winnerName;
            return this;
        }

        /**
        * Get winnerLevel
        * @return winnerLevel
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerLevel")
        public Integer getWinnerLevel() {
            return winnerLevel;
        }

        /**
         * Set winnerLevel
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerLevel")
        public void setWinnerLevel(Integer winnerLevel) {
            this.winnerLevel = winnerLevel;
        }

        public FightQueryParam winnerLevel(Integer winnerLevel) {
            this.winnerLevel = winnerLevel;
            return this;
        }

        /**
        * Get winnerPowers
        * @return winnerPowers
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerPowers")
        public String getWinnerPowers() {
            return winnerPowers;
        }

        /**
         * Set winnerPowers
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerPowers")
        public void setWinnerPowers(String winnerPowers) {
            this.winnerPowers = winnerPowers;
        }

        public FightQueryParam winnerPowers(String winnerPowers) {
            this.winnerPowers = winnerPowers;
            return this;
        }

        /**
        * Get loserName
        * @return loserName
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("loserName")
        public String getLoserName() {
            return loserName;
        }

        /**
         * Set loserName
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("loserName")
        public void setLoserName(String loserName) {
            this.loserName = loserName;
        }

        public FightQueryParam loserName(String loserName) {
            this.loserName = loserName;
            return this;
        }

        /**
        * Get loserLevel
        * @return loserLevel
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("loserLevel")
        public Integer getLoserLevel() {
            return loserLevel;
        }

        /**
         * Set loserLevel
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("loserLevel")
        public void setLoserLevel(Integer loserLevel) {
            this.loserLevel = loserLevel;
        }

        public FightQueryParam loserLevel(Integer loserLevel) {
            this.loserLevel = loserLevel;
            return this;
        }

        /**
        * Get loserPowers
        * @return loserPowers
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("loserPowers")
        public String getLoserPowers() {
            return loserPowers;
        }

        /**
         * Set loserPowers
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("loserPowers")
        public void setLoserPowers(String loserPowers) {
            this.loserPowers = loserPowers;
        }

        public FightQueryParam loserPowers(String loserPowers) {
            this.loserPowers = loserPowers;
            return this;
        }

        /**
        * Get winnerTeam
        * @return winnerTeam
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerTeam")
        public String getWinnerTeam() {
            return winnerTeam;
        }

        /**
         * Set winnerTeam
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerTeam")
        public void setWinnerTeam(String winnerTeam) {
            this.winnerTeam = winnerTeam;
        }

        public FightQueryParam winnerTeam(String winnerTeam) {
            this.winnerTeam = winnerTeam;
            return this;
        }

        /**
        * Get loserTeam
        * @return loserTeam
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("loserTeam")
        public String getLoserTeam() {
            return loserTeam;
        }

        /**
         * Set loserTeam
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("loserTeam")
        public void setLoserTeam(String loserTeam) {
            this.loserTeam = loserTeam;
        }

        public FightQueryParam loserTeam(String loserTeam) {
            this.loserTeam = loserTeam;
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

        public FightQueryParam location(FightLocation location) {
            this.location = location;
            return this;
        }

        /**
         * Create a string representation of this pojo.
         **/
        @Override
        public String toString() {
            StringBuilder sb = new StringBuilder();
            sb.append("class FightQueryParam {\n");

            sb.append("    winnerName: ").append(toIndentedString(winnerName)).append("\n");
            sb.append("    winnerLevel: ").append(toIndentedString(winnerLevel)).append("\n");
            sb.append("    winnerPowers: ").append(toIndentedString(winnerPowers)).append("\n");
            sb.append("    loserName: ").append(toIndentedString(loserName)).append("\n");
            sb.append("    loserLevel: ").append(toIndentedString(loserLevel)).append("\n");
            sb.append("    loserPowers: ").append(toIndentedString(loserPowers)).append("\n");
            sb.append("    winnerTeam: ").append(toIndentedString(winnerTeam)).append("\n");
            sb.append("    loserTeam: ").append(toIndentedString(loserTeam)).append("\n");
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
