# Java source extraction

This Maven module is the JavaParser entry point for static analysis. Build it with `mvn -f extractor/pom.xml verify` from the repository root. Java source belongs in `src/main/java/`, and Java tests belong in `src/test/java/`.

Run `java -jar extractor/target/extractor-0.1.0.jar output.json SOURCE_ROOT [SOURCE_ROOT ...]`. Supply Java package roots so cross-module source references can resolve. The export includes named types, method source, and resolved `CALL`, `EXTENDS`, `IMPLEMENTS`, and `FIELD_TYPE` edges within the analyzed source. It uses the supplied roots and JDK symbols. For projects with external libraries, pass `--classpath-file FILE` containing dependency JAR paths separated by the platform classpath separator. For a Maven project, `mvn dependency:build-classpath -Dmdep.outputFile=classpath.txt` generates that file. Check unresolved-symbol counts before interpreting scores. See the [data contracts](../schemas/) for the interchange format.
