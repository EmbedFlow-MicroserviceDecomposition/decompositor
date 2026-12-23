package io.quarkus.sample.superheroes.fight.schema;

import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.StringJoiner;

/**
 * Fight event sent from the Fight service to the Statistics service.
 * <p>
 *   In-process replacement of the class both services generated from the Avro schema {@code fight.avsc}. It keeps the
 *   fields of the schema; the fight date keeps the microsecond precision of the schema's {@code timestamp-micros} type.
 * </p>
 */
public class Fight {
  private String id;
  private Instant fightDate;
  private String winnerName;
  private int winnerLevel;
  private String winnerPicture;
  private String loserName;
  private int loserLevel;
  private String loserPicture;
  private String winnerTeam;
  private String loserTeam;

  public Fight() {
  }

  public String getId() {
    return this.id;
  }

  public void setId(String id) {
    this.id = id;
  }

  public Instant getFightDate() {
    return this.fightDate;
  }

  public void setFightDate(Instant fightDate) {
    this.fightDate = (fightDate != null) ? fightDate.truncatedTo(ChronoUnit.MICROS) : null;
  }

  public String getWinnerName() {
    return this.winnerName;
  }

  public void setWinnerName(String winnerName) {
    this.winnerName = winnerName;
  }

  public int getWinnerLevel() {
    return this.winnerLevel;
  }

  public void setWinnerLevel(int winnerLevel) {
    this.winnerLevel = winnerLevel;
  }

  public String getWinnerPicture() {
    return this.winnerPicture;
  }

  public void setWinnerPicture(String winnerPicture) {
    this.winnerPicture = winnerPicture;
  }

  public String getLoserName() {
    return this.loserName;
  }

  public void setLoserName(String loserName) {
    this.loserName = loserName;
  }

  public int getLoserLevel() {
    return this.loserLevel;
  }

  public void setLoserLevel(int loserLevel) {
    this.loserLevel = loserLevel;
  }

  public String getLoserPicture() {
    return this.loserPicture;
  }

  public void setLoserPicture(String loserPicture) {
    this.loserPicture = loserPicture;
  }

  public String getWinnerTeam() {
    return this.winnerTeam;
  }

  public void setWinnerTeam(String winnerTeam) {
    this.winnerTeam = winnerTeam;
  }

  public String getLoserTeam() {
    return this.loserTeam;
  }

  public void setLoserTeam(String loserTeam) {
    this.loserTeam = loserTeam;
  }

  @Override
  public String toString() {
    return new StringJoiner(", ", "{", "}")
      .add("\"id\": \"" + this.id + "\"")
      .add("\"fightDate\": \"" + this.fightDate + "\"")
      .add("\"winnerName\": \"" + this.winnerName + "\"")
      .add("\"winnerLevel\": " + this.winnerLevel)
      .add("\"winnerPicture\": \"" + this.winnerPicture + "\"")
      .add("\"loserName\": \"" + this.loserName + "\"")
      .add("\"loserLevel\": " + this.loserLevel)
      .add("\"loserPicture\": \"" + this.loserPicture + "\"")
      .add("\"winnerTeam\": \"" + this.winnerTeam + "\"")
      .add("\"loserTeam\": \"" + this.loserTeam + "\"")
      .toString();
  }
}
