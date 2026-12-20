package com.apssouza.clients;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.netflix.hystrix.HystrixCommand;
import com.netflix.hystrix.HystrixCommandGroupKey;
import com.netflix.hystrix.HystrixCommandKey;
import java.io.IOException;
import java.util.concurrent.Callable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

/**
 * Keeps what a client could observe about the former HTTP calls: each runs as the same Hystrix
 * command (same error messages and circuit breaker) and data crosses as JSON.
 */
@Component
public class LocalCall {

    @Autowired
    private ObjectMapper mapper;

    public <T> T execute(String group, String key, final Callable<T> call) {
        HystrixCommand.Setter setter = HystrixCommand.Setter
                .withGroupKey(HystrixCommandGroupKey.Factory.asKey(group))
                .andCommandKey(HystrixCommandKey.Factory.asKey(key));
        return new HystrixCommand<T>(setter) {
            @Override
            protected T run() throws Exception {
                return call.call();
            }
        }.execute();
    }

    public <T> T convert(Object source, Class<T> type) throws IOException {
        return mapper.readValue(mapper.writeValueAsBytes(source), type);
    }

    public <T> T convert(Object source, TypeReference<T> type) throws IOException {
        return mapper.readValue(mapper.writeValueAsBytes(source), type);
    }
}
