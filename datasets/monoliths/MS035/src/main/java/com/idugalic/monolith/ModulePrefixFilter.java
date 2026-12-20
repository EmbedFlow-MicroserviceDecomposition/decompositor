package com.idugalic.monolith;

import java.io.IOException;
import java.io.UnsupportedEncodingException;
import java.net.URLDecoder;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import javax.servlet.FilterChain;
import javax.servlet.ServletException;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletRequestWrapper;
import javax.servlet.http.HttpServletResponse;

import org.springframework.web.filter.OncePerRequestFilter;
import org.springframework.web.util.UriUtils;

/**
 * Takes the place of the gateway routing: the route prefix becomes the context path of the request,
 * so that mappings see the path the old service saw and generated links keep the prefix.
 */
public class ModulePrefixFilter extends OncePerRequestFilter {
    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        final Module module = Module.forPath(request.getRequestURI());
        if (module == Module.GATEWAY) {
            chain.doFilter(request, response);
            return;
        }
        request.setAttribute(Module.ATTRIBUTE, module);
        final String rest = request.getRequestURI().substring(module.prefix.length());
        final String query = forwardedQuery(request.getQueryString());
        chain.doFilter(new HttpServletRequestWrapper(request) {
            @Override
            public String getQueryString() {
                return query;
            }

            @Override
            public String getContextPath() {
                return module.prefix;
            }

            @Override
            public String getServletPath() {
                return rest.isEmpty() ? "/" : rest;
            }

            @Override
            public String getPathInfo() {
                return null;
            }
        }, response);
    }

    /**
     * The gateway rebuilt the query string of a forwarded request: parameters grouped by name in hash map order
     * and encoded again. Paging links of the services showed that form.
     */
    static String forwardedQuery(String query) throws UnsupportedEncodingException {
        if (query == null) {
            return null;
        }
        Map<String, List<String>> parameters = new HashMap<String, List<String>>();
        for (String pair : query.split("&")) {
            int equals = pair.indexOf('=');
            if (pair.isEmpty() || equals == 0) {
                continue;
            }
            String name = decode(equals < 0 ? pair : pair.substring(0, equals));
            String value = equals < 0 ? "" : decode(pair.substring(equals + 1));
            if (!parameters.containsKey(name)) {
                parameters.put(name, new ArrayList<String>());
            }
            parameters.get(name).add(value);
        }
        StringBuilder result = new StringBuilder();
        for (Map.Entry<String, List<String>> entry : parameters.entrySet()) {
            for (String value : entry.getValue()) {
                result.append(result.length() == 0 ? "" : "&").append(encode(entry.getKey()));
                if (!value.isEmpty()) {
                    result.append('=').append(encode(value));
                }
            }
        }
        return result.length() == 0 ? null : result.toString();
    }

    private static String decode(String text) {
        try {
            return URLDecoder.decode(text, "UTF-8");
        } catch (Exception e) {
            return text;
        }
    }

    private static String encode(String text) throws UnsupportedEncodingException {
        return UriUtils.encodeQueryParam(text, "UTF-8").replace("+", "%2B");
    }
}
