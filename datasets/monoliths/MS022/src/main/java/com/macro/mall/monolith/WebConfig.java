package com.macro.mall.monolith;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.MediaType;
import org.springframework.http.converter.HttpMessageConverter;
import org.springframework.http.converter.json.Jackson2ObjectMapperBuilder;
import org.springframework.http.converter.json.MappingJackson2HttpMessageConverter;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.cors.UrlBasedCorsConfigurationSource;
import org.springframework.web.filter.CorsFilter;
import org.springframework.web.servlet.config.annotation.PathMatchConfigurer;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;
import org.springframework.web.util.pattern.PathPatternParser;

import java.util.List;

/**
 * Replaces the gateway routing (Path=/mall-xxx/** + StripPrefix=1): every controller keeps its original
 * mapping and gets the gateway prefix of the service it came from.
 * Also keeps the per-service Jackson behaviour (mall-portal serialises with NON_NULL, the others do not).
 */
@Configuration
public class WebConfig implements WebMvcConfigurer {

    public static final String PORTAL_PREFIX = "/mall-portal";

    @Override
    public void configurePathMatch(PathMatchConfigurer configurer) {
        configurer.addPathPrefix("/mall-portal", c -> c.getPackageName().startsWith("com.macro.mall.portal."));
        configurer.addPathPrefix("/mall-search", c -> c.getPackageName().startsWith("com.macro.mall.search."));
        configurer.addPathPrefix("/mall-auth", c -> c.getPackageName().startsWith("com.macro.mall.auth."));
        configurer.addPathPrefix("/mall-demo", c -> c.getPackageName().startsWith("com.macro.mall.demo."));
        configurer.addPathPrefix("/mall-admin", c -> c.getPackageName().equals("com.macro.mall.controller"));
    }

    @Autowired
    @org.springframework.beans.factory.annotation.Qualifier("portalObjectMapper")
    private ObjectMapper portalObjectMapper;

    @Override
    public void extendMessageConverters(List<HttpMessageConverter<?>> converters) {
        MappingJackson2HttpMessageConverter portalConverter = new MappingJackson2HttpMessageConverter(portalObjectMapper) {
            @Override
            public boolean canWrite(Class<?> clazz, MediaType mediaType) {
                return isPortalRequest() && super.canWrite(clazz, mediaType);
            }

            @Override
            public boolean canWrite(java.lang.reflect.Type type, Class<?> clazz, MediaType mediaType) {
                return isPortalRequest() && super.canWrite(type, clazz, mediaType);
            }

            @Override
            public boolean canRead(java.lang.reflect.Type type, Class<?> contextClass, MediaType mediaType) {
                return false;
            }

            @Override
            public boolean canRead(Class<?> clazz, MediaType mediaType) {
                return false;
            }
        };
        converters.add(0, portalConverter);
    }

    private static boolean isPortalRequest() {
        if (RequestContextHolder.getRequestAttributes() instanceof ServletRequestAttributes attrs) {
            String uri = attrs.getRequest().getRequestURI();
            return uri != null && (uri.equals(PORTAL_PREFIX) || uri.startsWith(PORTAL_PREFIX + "/"));
        }
        return false;
    }

    /** Equivalent of the gateway's GlobalCorsConfig. */
    @Bean
    public FilterRegistrationBean<CorsFilter> globalCorsFilter() {
        CorsConfiguration config = new CorsConfiguration();
        config.addAllowedMethod("*");
        config.addAllowedOriginPattern("*");
        config.addAllowedHeader("*");
        config.setAllowCredentials(true);
        UrlBasedCorsConfigurationSource source = new UrlBasedCorsConfigurationSource(new PathPatternParser());
        source.registerCorsConfiguration("/**", config);
        FilterRegistrationBean<CorsFilter> bean = new FilterRegistrationBean<>(new CorsFilter(source));
        bean.setOrder(0);
        return bean;
    }
}
