package com.idugalic.monolith;

import javax.servlet.ServletRequest;

/** The former services, each reachable below its old gateway route. */
public enum Module {
    GATEWAY("", null, null, null),
    COMMAND_BLOG("/command/blog", "blogpostcommands", "Blog service - Command Side", "Blog service - Command Side (CQRS)"),
    QUERY_BLOG("/query/blog", "blogposts", "Blog service - Query Side", "Blog service - Query Side (CQRS)"),
    COMMAND_PROJECT("/command/project", "projectcommands", "Project service - Command Side", "Project service - Command Side (CQRS)"),
    QUERY_PROJECT("/query/project", "projects", "Project service - Query Side", "Project service - Query Side (CQRS)");

    static final String ATTRIBUTE = Module.class.getName();

    final String prefix;
    final String resource;
    final String infoName;
    final String infoDescription;

    Module(String prefix, String resource, String infoName, String infoDescription) {
        this.prefix = prefix;
        this.resource = resource;
        this.infoName = infoName;
        this.infoDescription = infoDescription;
    }

    boolean isCommand() {
        return this == COMMAND_BLOG || this == COMMAND_PROJECT;
    }

    static Module forPath(String path) {
        for (Module module : values()) {
            if (module != GATEWAY && (path.equals(module.prefix) || path.startsWith(module.prefix + "/"))) {
                return module;
            }
        }
        return GATEWAY;
    }

    static Module of(ServletRequest request) {
        Module module = (Module) request.getAttribute(ATTRIBUTE);
        return module == null ? GATEWAY : module;
    }
}
