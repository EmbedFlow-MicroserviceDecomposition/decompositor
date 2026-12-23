package com.piggymetrics.notification.config;

import com.piggymetrics.monolith.InProcessUserInfoTokenServices;
import com.piggymetrics.monolith.SingleResourceServerConfiguration;
import com.piggymetrics.monolith.ServicePathConfig;
import com.piggymetrics.monolith.ServicePathRequestMatcher;
import com.piggymetrics.monolith.UserInfoClient;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.oauth2.config.annotation.web.configuration.ResourceServerConfiguration;
import org.springframework.security.oauth2.config.annotation.web.configuration.ResourceServerConfigurerAdapter;
import org.springframework.security.oauth2.config.annotation.web.configurers.ResourceServerSecurityConfigurer;

/**
 * @author cdov
 */
@Configuration
public class ResourceServerConfig extends ResourceServerConfigurerAdapter {

    private static final String CLIENT_ID = "notification-service";

    @Value("${security.oauth2.resource.user-info-uri}")
    private String userInfoUri;

    @Autowired
    private UserInfoClient userInfoClient;

    @Bean
    public ResourceServerConfiguration notificationResourceServer() {
        return new SingleResourceServerConfiguration(this, 6) {
        };
    }

    @Override
    public void configure(ResourceServerSecurityConfigurer resources) {
        resources.tokenServices(new InProcessUserInfoTokenServices(userInfoUri, CLIENT_ID, userInfoClient));
    }

    @Override
    public void configure(HttpSecurity http) throws Exception {
        http.requestMatcher(new ServicePathRequestMatcher(ServicePathConfig.NOTIFICATION))
                .authorizeRequests().anyRequest().authenticated();
    }
}
