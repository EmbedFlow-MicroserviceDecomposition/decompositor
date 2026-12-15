# Java source extraction

This Maven module is the JavaParser entry point for static analysis. Build it with `mvn -f extractor/pom.xml verify` from the repository root. Java source belongs in `src/main/java/`, and Java tests belong in `src/test/java/`.

The planned export includes a class index, typed dependencies, class and method text, and inputs for CDQ. Use fully qualified class names and method signatures to join records. See the [data contracts](../schemas/) for ownership of the interchange format.
