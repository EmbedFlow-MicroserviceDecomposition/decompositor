package com.mudigal.monolith.shared;

import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;

public final class Timestamps {

  private static final DateTimeFormatter FORMAT =
      DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm:ss.SSSxxx");

  private Timestamps() {
  }

  public static String now() {
    return OffsetDateTime.now(ZoneOffset.UTC).format(FORMAT);
  }
}
