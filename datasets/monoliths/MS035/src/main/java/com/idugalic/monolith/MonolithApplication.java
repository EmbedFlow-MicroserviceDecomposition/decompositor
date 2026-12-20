package com.idugalic.monolith;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.EnableAutoConfiguration;
import org.springframework.boot.autoconfigure.domain.EntityScan;
import org.springframework.context.annotation.ComponentScan;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;

/** Single entry point replacing the gateway and the four command/query services. */
@Configuration
@EnableAutoConfiguration(excludeName = "org.axonframework.boot.autoconfig.JpaAutoConfiguration")
@ComponentScan(basePackages = { "com.idugalic.commandside", "com.idugalic.queryside", "com.idugalic.apigateway", "com.idugalic.monolith" })
@EntityScan("com.idugalic.queryside")
@EnableJpaRepositories("com.idugalic.queryside")
public class MonolithApplication {
    public static void main(String[] args) {
        SpringApplication.run(MonolithApplication.class, args);
    }
}
