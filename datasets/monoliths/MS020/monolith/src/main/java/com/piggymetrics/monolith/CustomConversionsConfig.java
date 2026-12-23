package com.piggymetrics.monolith;

import com.piggymetrics.notification.repository.converter.FrequencyReaderConverter;
import com.piggymetrics.notification.repository.converter.FrequencyWriterConverter;
import com.piggymetrics.statistics.repository.converter.DataPointIdReaderConverter;
import com.piggymetrics.statistics.repository.converter.DataPointIdWriterConverter;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.mongodb.core.convert.MongoCustomConversions;

import java.util.Arrays;

/**
 * Merges the CustomConversionsConfig of the statistics and notification applications.
 */
@Configuration
public class CustomConversionsConfig {

	@Bean
	public MongoCustomConversions customConversions() {
		return new MongoCustomConversions(Arrays.asList(
				new DataPointIdReaderConverter(), new DataPointIdWriterConverter(),
				new FrequencyReaderConverter(), new FrequencyWriterConverter()));
	}
}
