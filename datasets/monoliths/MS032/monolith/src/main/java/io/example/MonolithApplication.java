package io.example;

import org.springframework.beans.factory.support.BeanNameGenerator;
import org.springframework.boot.WebApplicationType;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.builder.SpringApplicationBuilder;
import org.springframework.context.annotation.FullyQualifiedAnnotationBeanNameGenerator;

/**
 * Single deployable that hosts the user, friend and recommendation modules. Bean names are fully qualified because
 * the modules reuse simple class names (for example {@code UserController} and {@code UserRepository}).
 */
@SpringBootApplication
public class MonolithApplication {

	public static void main(String[] args) {
		BeanNameGenerator beanNameGenerator = new FullyQualifiedAnnotationBeanNameGenerator();
		new SpringApplicationBuilder(MonolithApplication.class)
				.beanNameGenerator(beanNameGenerator)
				.web(WebApplicationType.REACTIVE)
				.run(args);
	}
}
