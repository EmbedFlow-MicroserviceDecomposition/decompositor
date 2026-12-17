package com.macro.mall.monolith;

import org.springframework.boot.web.error.ErrorAttributeOptions;
import org.springframework.boot.web.servlet.error.DefaultErrorAttributes;
import org.springframework.stereotype.Component;
import org.springframework.web.context.request.WebRequest;

import java.util.Map;

/**
 * The gateway strips the /mall-xxx prefix (StripPrefix=1) before the service builds its default error body,
 * so the "path" field of framework error responses (400/404/405/415/500) never contained the prefix.
 */
@Component
public class PrefixStrippingErrorAttributes extends DefaultErrorAttributes {
    private static final String[] PREFIXES = {"/mall-admin", "/mall-portal", "/mall-search", "/mall-auth", "/mall-demo"};

    @Override
    public Map<String, Object> getErrorAttributes(WebRequest webRequest, ErrorAttributeOptions options) {
        Map<String, Object> attrs = super.getErrorAttributes(webRequest, options);
        Object path = attrs.get("path");
        if (path instanceof String p) {
            for (String prefix : PREFIXES) {
                if (p.equals(prefix) || p.startsWith(prefix + "/")) {
                    attrs.put("path", p.substring(prefix.length()));
                    break;
                }
            }
        }
        return attrs;
    }
}
