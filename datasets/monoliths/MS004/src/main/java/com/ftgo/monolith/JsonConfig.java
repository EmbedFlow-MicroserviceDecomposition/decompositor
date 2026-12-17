package com.ftgo.monolith;

import com.fasterxml.jackson.core.JsonGenerator;
import com.fasterxml.jackson.core.JsonParser;
import com.fasterxml.jackson.core.JsonToken;
import com.fasterxml.jackson.databind.DeserializationContext;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import com.fasterxml.jackson.databind.SerializerProvider;
import com.fasterxml.jackson.databind.deser.std.StdScalarDeserializer;
import com.fasterxml.jackson.databind.module.SimpleModule;
import com.fasterxml.jackson.databind.ser.std.StdScalarSerializer;
import com.fasterxml.jackson.datatype.jdk8.Jdk8Module;
import com.fasterxml.jackson.datatype.jsr310.JavaTimeModule;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Primary;

import java.io.IOException;

/** shared: JSON mapper (money as string, ISO dates, unknown properties ignored). */
@Configuration
public class JsonConfig {

  @Bean
  @Primary
  public ObjectMapper objectMapper() {
    ObjectMapper om = new ObjectMapper();
    om.registerModule(new Jdk8Module());
    om.registerModule(new JavaTimeModule());
    om.registerModule(new MoneyModule());
    om.disable(SerializationFeature.WRITE_DATES_AS_TIMESTAMPS);
    om.disable(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES);
    return om;
  }

  static class MoneyModule extends SimpleModule {
    MoneyModule() {
      addDeserializer(Money.class, new StdScalarDeserializer<Money>(Money.class) {
        @Override
        public Money deserialize(JsonParser jp, DeserializationContext ctxt) throws IOException {
          if (jp.getCurrentToken() == JsonToken.VALUE_STRING) {
            String str = jp.getText().trim();
            if (str.isEmpty()) return null;
            try {
              return new Money(str);
            } catch (NumberFormatException e) {
              // original surfaces unparsable money as a server error (500), not a 400
              return (Money) ctxt.reportBadDefinition(Money.class, "Invalid money value: " + str);
            }
          }
          if (jp.getCurrentToken() == JsonToken.VALUE_NUMBER_INT || jp.getCurrentToken() == JsonToken.VALUE_NUMBER_FLOAT) {
            return new Money(jp.getDecimalValue());
          }
          return (Money) ctxt.handleUnexpectedToken(Money.class, jp);
        }
      });
      addSerializer(Money.class, new StdScalarSerializer<Money>(Money.class) {
        @Override
        public void serialize(Money value, JsonGenerator g, SerializerProvider p) throws IOException {
          g.writeString(value.asString());
        }
      });
    }
  }
}
