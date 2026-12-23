package io.quarkus.sample.superheroes.fight.api.model;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.annotation.JsonCreator;
import com.fasterxml.jackson.annotation.JsonTypeName;
import com.fasterxml.jackson.annotation.JsonValue;
import io.quarkus.sample.superheroes.fight.api.model.FightLocation;
import java.time.OffsetDateTime;
import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

import com.fasterxml.jackson.annotation.JsonProperty;

/**
  * Each fight has a winner, a loser, and a location
 **/
@com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
public class Fight  {

    private String id;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.Valid
    private OffsetDateTime fightDate;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
    private String winnerName;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.Valid
    private Integer winnerLevel;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
    private String winnerPowers;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
    private String winnerPicture;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
    private String loserName;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.Valid
    private Integer loserLevel;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
    private String loserPowers;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
    private String loserPicture;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
    private String winnerTeam;
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
    private String loserTeam;
    private FightLocation location;

    /**
    * Get id
    * @return id
    **/
    @JsonProperty("id")
    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
    public String getId() {
        return id;
    }

    /**
     * Set id
     **/
    @JsonProperty("id")
    public void setId(String id) {
        this.id = id;
    }

    public Fight id(String id) {
        this.id = id;
        return this;
    }

    /**
    * Get fightDate
    * @return fightDate
    **/
    @JsonProperty("fightDate")
    public OffsetDateTime getFightDate() {
        return fightDate;
    }

    /**
     * Set fightDate
     **/
    @JsonProperty("fightDate")
    public void setFightDate(OffsetDateTime fightDate) {
        this.fightDate = fightDate;
    }

    public Fight fightDate(OffsetDateTime fightDate) {
        this.fightDate = fightDate;
        return this;
    }

    /**
    * Get winnerName
    * @return winnerName
    **/
    @JsonProperty("winnerName")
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
    * Get winnerPicture
    * @return winnerPicture
    **/
    @JsonProperty("winnerPicture")
    public String getWinnerPicture() {
        return winnerPicture;
    }

    /**
     * Set winnerPicture
     **/
    @JsonProperty("winnerPicture")
    public void setWinnerPicture(String winnerPicture) {
        this.winnerPicture = winnerPicture;
    }

    public Fight winnerPicture(String winnerPicture) {
        this.winnerPicture = winnerPicture;
        return this;
    }

    /**
    * Get loserName
    * @return loserName
    **/
    @JsonProperty("loserName")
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
    * Get loserPicture
    * @return loserPicture
    **/
    @JsonProperty("loserPicture")
    public String getLoserPicture() {
        return loserPicture;
    }

    /**
     * Set loserPicture
     **/
    @JsonProperty("loserPicture")
    public void setLoserPicture(String loserPicture) {
        this.loserPicture = loserPicture;
    }

    public Fight loserPicture(String loserPicture) {
        this.loserPicture = loserPicture;
        return this;
    }

    /**
    * Get winnerTeam
    * @return winnerTeam
    **/
    @JsonProperty("winnerTeam")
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

        sb.append("    id: ").append(toIndentedString(id)).append("\n");
        sb.append("    fightDate: ").append(toIndentedString(fightDate)).append("\n");
        sb.append("    winnerName: ").append(toIndentedString(winnerName)).append("\n");
        sb.append("    winnerLevel: ").append(toIndentedString(winnerLevel)).append("\n");
        sb.append("    winnerPowers: ").append(toIndentedString(winnerPowers)).append("\n");
        sb.append("    winnerPicture: ").append(toIndentedString(winnerPicture)).append("\n");
        sb.append("    loserName: ").append(toIndentedString(loserName)).append("\n");
        sb.append("    loserLevel: ").append(toIndentedString(loserLevel)).append("\n");
        sb.append("    loserPowers: ").append(toIndentedString(loserPowers)).append("\n");
        sb.append("    loserPicture: ").append(toIndentedString(loserPicture)).append("\n");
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

        return java.util.Objects.equals(id, model.id) &&
        java.util.Objects.equals(fightDate, model.fightDate) &&
        java.util.Objects.equals(winnerName, model.winnerName) &&
        java.util.Objects.equals(winnerLevel, model.winnerLevel) &&
        java.util.Objects.equals(winnerPowers, model.winnerPowers) &&
        java.util.Objects.equals(winnerPicture, model.winnerPicture) &&
        java.util.Objects.equals(loserName, model.loserName) &&
        java.util.Objects.equals(loserLevel, model.loserLevel) &&
        java.util.Objects.equals(loserPowers, model.loserPowers) &&
        java.util.Objects.equals(loserPicture, model.loserPicture) &&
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
        return java.util.Objects.hash(id,
        fightDate,
        winnerName,
        winnerLevel,
        winnerPowers,
        winnerPicture,
        loserName,
        loserLevel,
        loserPowers,
        loserPicture,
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
      * Each fight has a winner, a loser, and a location
     **/
    @com.fasterxml.jackson.annotation.JsonIgnoreProperties(ignoreUnknown = true)
    public static class FightQueryParam  {

        /**
          * Each fight has a winner, a loser, and a location
         **/
        @jakarta.ws.rs.QueryParam("id")
        private String id;
        /**
          * Each fight has a winner, a loser, and a location
         **/
        @jakarta.ws.rs.QueryParam("fightDate")
        private OffsetDateTime fightDate;
        /**
          * Each fight has a winner, a loser, and a location
         **/
        @jakarta.ws.rs.QueryParam("winnerName")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        private String winnerName;
        /**
          * Each fight has a winner, a loser, and a location
         **/
        @jakarta.ws.rs.QueryParam("winnerLevel")
        private Integer winnerLevel;
        /**
          * Each fight has a winner, a loser, and a location
         **/
        @jakarta.ws.rs.QueryParam("winnerPowers")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        private String winnerPowers;
        /**
          * Each fight has a winner, a loser, and a location
         **/
        @jakarta.ws.rs.QueryParam("winnerPicture")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        private String winnerPicture;
        /**
          * Each fight has a winner, a loser, and a location
         **/
        @jakarta.ws.rs.QueryParam("loserName")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        private String loserName;
        /**
          * Each fight has a winner, a loser, and a location
         **/
        @jakarta.ws.rs.QueryParam("loserLevel")
        private Integer loserLevel;
        /**
          * Each fight has a winner, a loser, and a location
         **/
        @jakarta.ws.rs.QueryParam("loserPowers")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        private String loserPowers;
        /**
          * Each fight has a winner, a loser, and a location
         **/
        @jakarta.ws.rs.QueryParam("loserPicture")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        private String loserPicture;
        /**
          * Each fight has a winner, a loser, and a location
         **/
        @jakarta.ws.rs.QueryParam("winnerTeam")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        private String winnerTeam;
        /**
          * Each fight has a winner, a loser, and a location
         **/
        @jakarta.ws.rs.QueryParam("loserTeam")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        private String loserTeam;
        /**
          * Each fight has a winner, a loser, and a location
         **/
        @jakarta.ws.rs.QueryParam("location")
        private FightLocation location;

        /**
        * Get id
        * @return id
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("id")
        public String getId() {
            return id;
        }

        /**
         * Set id
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("id")
        public void setId(String id) {
            this.id = id;
        }

        public FightQueryParam id(String id) {
            this.id = id;
            return this;
        }

        /**
        * Get fightDate
        * @return fightDate
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("fightDate")
        public OffsetDateTime getFightDate() {
            return fightDate;
        }

        /**
         * Set fightDate
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("fightDate")
        public void setFightDate(OffsetDateTime fightDate) {
            this.fightDate = fightDate;
        }

        public FightQueryParam fightDate(OffsetDateTime fightDate) {
            this.fightDate = fightDate;
            return this;
        }

        /**
        * Get winnerName
        * @return winnerName
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerName")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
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
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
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
        * Get winnerPicture
        * @return winnerPicture
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerPicture")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        public String getWinnerPicture() {
            return winnerPicture;
        }

        /**
         * Set winnerPicture
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerPicture")
        public void setWinnerPicture(String winnerPicture) {
            this.winnerPicture = winnerPicture;
        }

        public FightQueryParam winnerPicture(String winnerPicture) {
            this.winnerPicture = winnerPicture;
            return this;
        }

        /**
        * Get loserName
        * @return loserName
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("loserName")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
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
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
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
        * Get loserPicture
        * @return loserPicture
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("loserPicture")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
        public String getLoserPicture() {
            return loserPicture;
        }

        /**
         * Set loserPicture
         **/
        @com.fasterxml.jackson.annotation.JsonProperty("loserPicture")
        public void setLoserPicture(String loserPicture) {
            this.loserPicture = loserPicture;
        }

        public FightQueryParam loserPicture(String loserPicture) {
            this.loserPicture = loserPicture;
            return this;
        }

        /**
        * Get winnerTeam
        * @return winnerTeam
        **/
        @com.fasterxml.jackson.annotation.JsonProperty("winnerTeam")
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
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
    @jakarta.validation.constraints.NotNull
    @jakarta.validation.constraints.Size(min = 1)
    @jakarta.validation.Valid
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

            sb.append("    id: ").append(toIndentedString(id)).append("\n");
            sb.append("    fightDate: ").append(toIndentedString(fightDate)).append("\n");
            sb.append("    winnerName: ").append(toIndentedString(winnerName)).append("\n");
            sb.append("    winnerLevel: ").append(toIndentedString(winnerLevel)).append("\n");
            sb.append("    winnerPowers: ").append(toIndentedString(winnerPowers)).append("\n");
            sb.append("    winnerPicture: ").append(toIndentedString(winnerPicture)).append("\n");
            sb.append("    loserName: ").append(toIndentedString(loserName)).append("\n");
            sb.append("    loserLevel: ").append(toIndentedString(loserLevel)).append("\n");
            sb.append("    loserPowers: ").append(toIndentedString(loserPowers)).append("\n");
            sb.append("    loserPicture: ").append(toIndentedString(loserPicture)).append("\n");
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
