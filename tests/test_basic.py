import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from decompositor.basic import decompose
from decompositor.clustering.agglomerative import candidate_cuts
from decompositor.evaluation.metrics import make_scorer
from decompositor.fusion.concatenation import fuse
from decompositor.semantic.embeddings import pool_vectors
from decompositor.structural.node2vec import embed_graph


class BasicTests(unittest.TestCase):
    def test_metrics_on_known_partition(self):
        source = {
            "classes": [
                {"id": "A", "methods": []},
                {"id": "B", "methods": [{"id": "B.run()", "name": "run", "parameterTypes": [], "returnType": "void"}]},
                {"id": "C", "methods": [{"id": "C.run()", "name": "run", "parameterTypes": [], "returnType": "void"}]},
            ],
            "edges": [
                {"source": "A", "target": "B", "kind": "CALL", "targetMethod": "B.run()"},
                {"source": "A", "target": "B", "kind": "FIELD_TYPE"},
                {"source": "A", "target": "C", "kind": "CALL", "targetMethod": "C.run()"},
            ],
        }
        result = make_scorer(source)({"A": 1, "B": 2, "C": 2}, 2, 47)
        self.assertEqual(result["metrics"], {
            "sm": -0.5, "ifn": 1.0, "icp": 1.0, "ned": 0.5, "chd": 1.0,
            "chm": 1.0, "bcp": None, "callPairCount": 2,
        })
        self.assertAlmostEqual(result["cdq"], 0.20734 / (1 + np.log(2)) + 0.27509 / 2 + 0.33142)

    def test_pooling_and_fusion_handle_empty_method_view(self):
        classes = [{"id": "A", "methods": [{"id": "m1"}, {"id": "m2"}]}, {"id": "B", "methods": []}]
        artifact = {
            "schemaVersion": 1, "classVectors": {"B": [0, 1], "A": [2, 0]},
            "methodVectors": {"m2": [0, 2], "m1": [2, 0]}, "methodDimension": 2,
        }
        semantic, methods = pool_vectors(classes, artifact)
        np.testing.assert_allclose(methods, [[1, 1], [0, 0]])
        np.testing.assert_allclose(
            fuse(np.array([[0.0], [3.0]]), semantic, methods),
            [[2**-0.5, 0, 0.5, 0.5, 0], [0, 1, 0, 0, 1]],
        )

    def test_deterministic_walks_and_isolated_class(self):
        classes = ["A", "B", "C", "D"]
        edges = [("A", "B"), ("B", "C"), ("C", "C")]
        first = embed_graph(classes, edges, dimensions=8, seed=7, p=2, q=0.5)
        second = embed_graph(classes, reversed(edges), dimensions=8, seed=7, p=2, q=0.5)
        np.testing.assert_array_equal(first, second)
        np.testing.assert_array_equal(first[-1], np.zeros(8))
        self.assertTrue(np.any(first[:-1]))
        self.assertEqual([len(set(cut.values())) for cut in candidate_cuts(classes, first)], [3, 2])

    def test_exclude_trivial_cdq_cut(self):
        source = {
            "classes": [{"id": item, "methods": []} for item in "ABCD"],
            "edges": [{"source": "A", "target": "B", "kind": "CALL"}],
        }
        vectors = {
            "schemaVersion": 1, "models": {"classes": "fixture", "methods": "fixture"},
            "classVectors": {item: [1, 0] for item in "ABCD"},
            "methodVectors": {}, "methodDimension": 2,
        }
        cuts = [{"A": 1, "B": 2, "C": 3, "D": 3}, {"A": 1, "B": 1, "C": 2, "D": 2}]
        with patch("decompositor.basic.candidate_cuts", return_value=iter(cuts)):
            report = decompose(source, vectors, seed=42, dimensions=8, min_size=1, max_size=47)
        self.assertEqual(report["assignments"], cuts[0])
        self.assertEqual([cut["eligible"] for cut in report["candidateCuts"]], [True, False])
        self.assertGreater(report["candidateCuts"][1]["cdq"], report["cdq"])

        with patch("decompositor.basic.candidate_cuts", return_value=iter(cuts[1:])):
            with self.assertRaisesRegex(ValueError, "No eligible cut"):
                decompose(source, vectors, seed=42, dimensions=8, min_size=1, max_size=47)


@unittest.skipUnless(os.environ.get("DECOMPOSITOR_EXTRACTOR_JAR"), "Set DECOMPOSITOR_EXTRACTOR_JAR to run Java integration")
class BasicIntegrationTests(unittest.TestCase):
    def test_extract_with_dependency_jar(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            library = root / "Token.java"
            library.write_text("package external; public class Token {}", encoding="utf-8")
            classes = root / "library"
            classes.mkdir()
            subprocess.run(["javac", "-d", str(classes), str(library)], check=True)
            jar = root / "library.jar"
            subprocess.run(["jar", "cf", str(jar), "-C", str(classes), "."], check=True)
            classpath = root / "classpath.txt"
            classpath.write_text(str(jar), encoding="utf-8")

            source = root / "src"
            (source / "example").mkdir(parents=True)
            (source / "example" / "Example.java").write_text("""
                package example;
                import external.Token;
                class Store { void call(Token token) {} }
                class User { void run() { new Store().call(new Token()); } }
            """, encoding="utf-8")
            output = root / "extraction.json"
            subprocess.run([
                "java", "-jar", os.environ["DECOMPOSITOR_EXTRACTOR_JAR"],
                str(output), "--classpath-file", str(classpath), str(source),
            ], check=True)
            extraction = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(extraction["unresolved"], {})
            self.assertIn({
                "source": "example.User", "target": "example.Store", "kind": "CALL",
                "targetMethod": "example.Store.call(external.Token)",
            }, extraction["edges"])
            self.assertTrue(all(entry["text"].startswith("package example;") for entry in extraction["classes"]))

    def test_extract_and_report_with_local_vectors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / "example"
            package.mkdir()
            (package / "Example.java").write_text("""
                package example;
                interface Api { void call(int orderId); }
                class Store implements Api {
                    public void call(int orderId) {}
                    public void call(String name) {}
                }
                class User {
                    private Store store = new Store();
                    void order() { store.call(1); store.call(2); }
                    static class Helper { void forward() { new Store().call("item"); } }
                }
                class Isolated {}
            """, encoding="utf-8")
            extraction_path = root / "extraction.json"
            subprocess.run([
                "java", "-jar", os.environ["DECOMPOSITOR_EXTRACTOR_JAR"],
                str(extraction_path), str(root),
            ], check=True)
            data = extraction_path.read_bytes()
            extraction = json.loads(data)
            classes = extraction["classes"]
            self.assertIn("example.User.Helper", {entry["id"] for entry in classes})
            self.assertEqual(extraction["unresolved"], {})
            edges = {
                (edge["source"], edge["target"], edge["kind"], edge.get("targetMethod"))
                for edge in extraction["edges"]
            }
            self.assertEqual(edges, {
                ("example.User", "example.Store", "FIELD_TYPE", None),
                ("example.Store", "example.Api", "IMPLEMENTS", None),
                ("example.User", "example.Store", "CALL", "example.Store.call(int)"),
                ("example.User.Helper", "example.Store", "CALL", "example.Store.call(java.lang.String)"),
            })
            self.assertEqual(len(extraction["edges"]), len(edges))
            vectors = {
                "schemaVersion": 1,
                "extractionSha256": hashlib.sha256(data).hexdigest(),
                "models": {"classes": "fixture", "methods": "fixture"},
                "classVectors": {entry["id"]: [i + 1, 1] for i, entry in enumerate(classes)},
                "methodVectors": {
                    method["id"]: [0, 1] for entry in classes for method in entry["methods"]
                },
                "methodDimension": 2,
            }
            vector_path = root / "vectors.json"
            vector_path.write_text(json.dumps(vectors), encoding="utf-8")
            output = root / "report.json"
            subprocess.run([
                "decompositor", "basic", str(extraction_path), str(vector_path),
                "-o", str(output), "--source-revision", "fixture-revision", "--dimensions", "8",
            ], check=True)
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(set(report["assignments"]), set(vectors["classVectors"]))
            self.assertEqual(report["sourceRevision"], "fixture-revision")
            self.assertEqual(report["cdq"], max(cut["cdq"] for cut in report["candidateCuts"] if cut["eligible"]))
            self.assertEqual(report["metrics"]["callPairCount"], 2)

            vectors["extractionSha256"] = "stale"
            vector_path.write_text(json.dumps(vectors), encoding="utf-8")
            rejected = subprocess.run([
                "decompositor", "basic", str(extraction_path), str(vector_path), "-o", str(output),
            ], capture_output=True, text=True)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("different extraction", rejected.stderr)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), report)
