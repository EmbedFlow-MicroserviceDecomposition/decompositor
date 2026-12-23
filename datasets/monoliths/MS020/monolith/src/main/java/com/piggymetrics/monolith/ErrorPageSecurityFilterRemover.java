package com.piggymetrics.monolith;

import org.springframework.beans.BeansException;
import org.springframework.beans.factory.config.BeanFactoryPostProcessor;
import org.springframework.beans.factory.config.ConfigurableListableBeanFactory;
import org.springframework.beans.factory.support.BeanDefinitionRegistry;
import org.springframework.stereotype.Component;

/**
 * Spring Boot 2.6+ registers an ErrorPageSecurityFilter that re-checks access to error pages.
 * The original services (Spring Boot 2.0) had no such filter; error dispatches only go
 * through the regular security filter chains.
 */
@Component
public class ErrorPageSecurityFilterRemover implements BeanFactoryPostProcessor {

	private static final String BEAN_NAME = "errorPageSecurityFilter";

	@Override
	public void postProcessBeanFactory(ConfigurableListableBeanFactory beanFactory) throws BeansException {
		if (beanFactory.containsBeanDefinition(BEAN_NAME)) {
			((BeanDefinitionRegistry) beanFactory).removeBeanDefinition(BEAN_NAME);
		}
	}
}
