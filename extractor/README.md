# Java source extraction

This Maven module is the JavaParser entry point for static analysis. Build it with `mvn -f extractor/pom.xml verify` from the repository root. Java source belongs in `src/main/java/`, and Java tests belong in `src/test/java/`.

Run `java -jar extractor/target/extractor-0.1.0.jar output.json SOURCE_ROOT [SOURCE_ROOT ...]`. Supply Java package roots so cross-module source references can resolve. The export includes named types, method source, and resolved `CALL`, `EXTENDS`, `IMPLEMENTS`, and `FIELD_TYPE` edges within the analyzed source. It uses the supplied roots and JDK symbols. Check unresolved-symbol counts before interpreting scores from systems that depend heavily on external libraries or generated Java. See the [data contracts](../schemas/) for the interchange format.
