package com.piggymetrics;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.autoconfigure.security.oauth2.OAuth2AutoConfiguration;
import org.springframework.context.annotation.FullyQualifiedAnnotationBeanNameGenerator;
import org.springframework.scheduling.annotation.EnableScheduling;

/**
 * Single entry point replacing AuthApplication, AccountApplication,
 * StatisticsApplication and NotificationServiceApplication.
 *
 * Bean names are fully qualified because several services have classes with the same simple name.
 */
@SpringBootApplication(exclude = OAuth2AutoConfiguration.class, nameGenerator = FullyQualifiedAnnotationBeanNameGenerator.class)
@EnableScheduling
public class MonolithApplication {

	public static void main(String[] args) {
		SpringApplication.run(MonolithApplication.class, args);
	}

}
