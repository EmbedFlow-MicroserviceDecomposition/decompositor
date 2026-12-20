package com.idugalic.monolith;

import java.util.List;

import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;

import org.springframework.core.Ordered;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.util.StringUtils;
import org.springframework.web.HttpMediaTypeNotSupportedException;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.servlet.HandlerExceptionResolver;
import org.springframework.web.servlet.ModelAndView;

/**
 * The command services' global ResponseEntityExceptionHandler also answered errors raised before a controller
 * was chosen (405, 415) with an empty body. This does the same, for the command routes only.
 */
public class CommandProtocolExceptionResolver implements HandlerExceptionResolver, Ordered {
    @Override
    public int getOrder() {
        return Ordered.HIGHEST_PRECEDENCE;
    }

    @Override
    public ModelAndView resolveException(HttpServletRequest request, HttpServletResponse response, Object handler, Exception ex) {
        if (handler != null || !Module.of(request).isCommand()) {
            return null;
        }
        if (ex instanceof HttpRequestMethodNotSupportedException) {
            String[] methods = ((HttpRequestMethodNotSupportedException) ex).getSupportedMethods();
            if (methods != null) {
                response.setHeader(HttpHeaders.ALLOW, StringUtils.arrayToDelimitedString(methods, ", "));
            }
            response.setStatus(HttpServletResponse.SC_METHOD_NOT_ALLOWED);
            return new ModelAndView();
        }
        if (ex instanceof HttpMediaTypeNotSupportedException) {
            List<MediaType> types = ((HttpMediaTypeNotSupportedException) ex).getSupportedMediaTypes();
            if (!types.isEmpty()) {
                response.setHeader(HttpHeaders.ACCEPT, MediaType.toString(types));
            }
            response.setStatus(HttpServletResponse.SC_UNSUPPORTED_MEDIA_TYPE);
            return new ModelAndView();
        }
        return null;
    }
}
