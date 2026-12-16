package io.github.fypdecompositor.extractor;

import com.github.javaparser.JavaParser;
import com.github.javaparser.ParserConfiguration;
import com.github.javaparser.ast.Node;
import com.github.javaparser.ast.body.ClassOrInterfaceDeclaration;
import com.github.javaparser.ast.body.EnumDeclaration;
import com.github.javaparser.ast.body.FieldDeclaration;
import com.github.javaparser.ast.body.MethodDeclaration;
import com.github.javaparser.ast.body.RecordDeclaration;
import com.github.javaparser.ast.body.TypeDeclaration;
import com.github.javaparser.ast.expr.MethodCallExpr;
import com.github.javaparser.ast.type.ClassOrInterfaceType;
import com.github.javaparser.symbolsolver.JavaSymbolSolver;
import com.github.javaparser.symbolsolver.resolution.typesolvers.CombinedTypeSolver;
import com.github.javaparser.symbolsolver.resolution.typesolvers.JavaParserTypeSolver;
import com.github.javaparser.symbolsolver.resolution.typesolvers.ReflectionTypeSolver;
import com.google.gson.GsonBuilder;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.function.Supplier;

public final class Extractor {
    private record Method(String id, String text, String name, String domainText, List<String> parameterTypes,
                          String returnType) {}
    private record JavaClass(String id, String text, List<Method> methods) {}
    private record Edge(String source, String target, String kind, String targetMethod) {}
    private record Extraction(int schemaVersion, List<JavaClass> classes, Set<Edge> edges,
                              Map<String, Integer> unresolved) {}

    private final Map<String, TypeDeclaration<?>> types = new LinkedHashMap<>();
    private final Map<String, Integer> unresolved = new LinkedHashMap<>();
    private final Set<Edge> edges = new LinkedHashSet<>();

    public static void main(String[] args) {
        if (args.length < 2) {
            System.err.println("Usage: java -jar extractor.jar OUTPUT.json SOURCE_ROOT [SOURCE_ROOT ...]");
            System.exit(2);
        }
        try {
            List<Path> roots = java.util.Arrays.stream(args).skip(1).map(Path::of)
                    .map(path -> path.toAbsolutePath().normalize()).distinct().toList();
            Extraction extraction = new Extractor().extract(roots);
            String json = new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create().toJson(extraction);
            Files.writeString(Path.of(args[0]), json + System.lineSeparator());
        } catch (IOException | IllegalArgumentException exception) {
            System.err.println(exception.getMessage());
            System.exit(1);
        }
    }

    private Extraction extract(List<Path> roots) throws IOException {
        var solver = new CombinedTypeSolver(new ReflectionTypeSolver());
        var files = new TreeSet<Path>();
        for (Path root : roots) {
            if (!Files.isDirectory(root)) {
                throw new IllegalArgumentException("Source root is not a directory: " + root);
            }
            solver.add(new JavaParserTypeSolver(root));
            try (var entries = Files.walk(root)) {
                entries.filter(Files::isRegularFile)
                        .filter(path -> path.toString().endsWith(".java"))
                        .forEach(files::add);
            }
        }
        var parser = new JavaParser(new ParserConfiguration()
                .setLanguageLevel(ParserConfiguration.LanguageLevel.BLEEDING_EDGE)
                .setSymbolResolver(new JavaSymbolSolver(solver)));
        for (Path file : files) {
            var result = parser.parse(file);
            if (!result.isSuccessful()) {
                throw new IllegalArgumentException("Could not parse " + file + ": " + result.getProblems());
            }
            for (TypeDeclaration<?> type : result.getResult().orElseThrow().findAll(TypeDeclaration.class)) {
                type.getFullyQualifiedName().ifPresent(id -> {
                    if (types.putIfAbsent(id, type) != null) {
                        throw new IllegalArgumentException("Duplicate class ID: " + id);
                    }
                });
            }
        }
        if (types.isEmpty()) {
            throw new IllegalArgumentException("No named Java types found in the source roots");
        }
        var classes = types.entrySet().stream().sorted(Map.Entry.comparingByKey())
                .map(entry -> extractClass(entry.getKey(), entry.getValue())).toList();
        return new Extraction(1, classes, edges, unresolved);
    }

    private JavaClass extractClass(String id, TypeDeclaration<?> type) {
        // Remove method bodies and nested types from the class-level semantic view.
        var header = type.clone();
        header.getMembers().removeIf(member -> !(member instanceof FieldDeclaration));
        header.getFields().forEach(field -> field.getVariables().forEach(variable -> variable.removeInitializer()));
        var methods = new ArrayList<Method>();
        for (MethodDeclaration method : type.getMethods()) {
            String signature = resolve("METHOD_SIGNATURE", () -> method.resolve().getQualifiedSignature(),
                    id + "." + method.getSignature().asString());
            String domainText = method.getNameAsString()
                    + method.getJavadocComment().map(comment -> " " + comment.getContent()).orElse("");
            methods.add(new Method(signature, method.toString(), method.getNameAsString(), domainText,
                    method.getParameters().stream().map(parameter -> parameter.getTypeAsString()
                            + (parameter.isVarArgs() ? "[]" : "")).toList(),
                    method.getTypeAsString()));
        }
        methods.sort(Comparator.comparing(Method::id));

        if (type instanceof ClassOrInterfaceDeclaration declaration) {
            declaration.getExtendedTypes().forEach(parent -> addType(id, parent, "EXTENDS"));
            declaration.getImplementedTypes().forEach(parent -> addType(id, parent, "IMPLEMENTS"));
        } else if (type instanceof EnumDeclaration declaration) {
            declaration.getImplementedTypes().forEach(parent -> addType(id, parent, "IMPLEMENTS"));
        } else if (type instanceof RecordDeclaration declaration) {
            declaration.getImplementedTypes().forEach(parent -> addType(id, parent, "IMPLEMENTS"));
        }
        type.getFields().forEach(field -> field.getVariables().forEach(variable ->
                variable.getType().findAll(ClassOrInterfaceType.class)
                        .forEach(fieldType -> addType(id, fieldType, "FIELD_TYPE"))));

        for (MethodCallExpr call : type.findAll(MethodCallExpr.class)) {
            if (declaringType(call) != type) {
                continue;
            }
            var target = resolve("CALL", call::resolve, null);
            if (target != null && types.containsKey(target.declaringType().getQualifiedName())) {
                edges.add(new Edge(id, target.declaringType().getQualifiedName(), "CALL",
                        target.getQualifiedSignature()));
            }
        }
        return new JavaClass(id, header.toString(), methods);
    }

    private static TypeDeclaration<?> declaringType(Node node) {
        return node.findAncestor(TypeDeclaration.class).orElse(null);
    }

    private void addType(String source, ClassOrInterfaceType type, String kind) {
        String target = resolve(kind, () -> type.resolve().asReferenceType().getQualifiedName(), null);
        if (types.containsKey(target)) {
            edges.add(new Edge(source, target, kind, null));
        }
    }

    private <T> T resolve(String kind, Supplier<T> operation, T fallback) {
        try {
            return operation.get();
        } catch (com.github.javaparser.resolution.UnsolvedSymbolException | UnsupportedOperationException exception) {
            unresolved.merge(kind, 1, Integer::sum);
            return fallback;
        }
    }
}
