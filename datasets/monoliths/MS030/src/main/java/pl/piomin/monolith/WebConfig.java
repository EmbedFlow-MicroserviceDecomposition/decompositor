package pl.piomin.monolith;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.ContentNegotiationConfigurer;
import org.springframework.web.servlet.config.annotation.PathMatchConfigurer;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;
/** Mimic Spring 4.3 (original Boot 1.4) path matching: suffix patterns and path-extension negotiation. */
@Configuration
@SuppressWarnings("deprecation")
public class WebConfig implements WebMvcConfigurer {
    @Override public void configurePathMatch(PathMatchConfigurer c) { c.setUseSuffixPatternMatch(true); c.setUseRegisteredSuffixPatternMatch(false); }
    @Override public void configureContentNegotiation(ContentNegotiationConfigurer c) { c.favorPathExtension(true).ignoreUnknownPathExtensions(true); }
}
