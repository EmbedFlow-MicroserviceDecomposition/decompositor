import argparse
import hashlib
import json
import math
from importlib.metadata import version
from pathlib import Path


def _positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return number


def _positive_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("expected a finite positive number")
    return number


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="decompositor",
        description="Research tooling for decomposing Java monoliths.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('fyp-decompositor')}")
    commands = parser.add_subparsers(dest="command")
    basic = commands.add_parser("basic", help="Generate a report from extraction and semantic embeddings")
    basic.add_argument("extraction", type=Path)
    basic.add_argument("vectors", type=Path)
    basic.add_argument("--output", "-o", required=True, type=Path)
    basic.add_argument("--source-revision")
    basic.add_argument("--seed", type=int, default=42)
    basic.add_argument("--dimensions", type=_positive, default=64)
    basic.add_argument("--node2vec-p", type=_positive_float, default=1.0)
    basic.add_argument("--node2vec-q", type=_positive_float, default=1.0)
    basic.add_argument("--min-size", type=_positive, default=5)
    basic.add_argument("--max-size", type=_positive, default=47)
    embed = commands.add_parser("embed", help="Generate semantic vectors using local checkpoints")
    embed.add_argument("extraction", type=Path)
    embed.add_argument("models", type=Path, help="JSON configuration of local models and adapters")
    embed.add_argument("--output", "-o", required=True, type=Path)
    embed.add_argument("--device", default="cpu")
    embed.add_argument("--batch-size", type=_positive, default=1)
    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        return

    from decompositor.basic import decompose, validate_extraction

    try:
        other_input = args.models if args.command == "embed" else args.vectors
        if args.output.resolve() in {args.extraction.resolve(), other_input.resolve()}:
            raise ValueError("Output must be a different file from the inputs")
        extraction_bytes = args.extraction.read_bytes()
        extraction_hash = hashlib.sha256(extraction_bytes).hexdigest()
        extraction = json.loads(extraction_bytes)
        validate_extraction(extraction)
        if args.command == "embed":
            from decompositor.semantic.embeddings import encode_local
            config = json.loads(args.models.read_text(encoding="utf-8"))
            result = encode_local(extraction, config, args.models.parent, args.device, args.batch_size)
        else:
            if args.min_size > args.max_size:
                raise ValueError("--min-size cannot exceed --max-size")
            if not 0 <= args.seed < 2**32:
                raise ValueError("--seed must be between 0 and 4294967295")
            vector_bytes = args.vectors.read_bytes()
            vectors = json.loads(vector_bytes)
            if vectors.get("extractionSha256") != extraction_hash:
                raise ValueError("Semantic embeddings were generated for a different extraction")
            result = decompose(
                extraction, vectors, seed=args.seed, dimensions=args.dimensions,
                min_size=args.min_size, max_size=args.max_size, p=args.node2vec_p, q=args.node2vec_q,
            )
            result["sourceRevision"] = args.source_revision
            result["embeddingsSha256"] = hashlib.sha256(vector_bytes).hexdigest()
        result["extractionSha256"] = extraction_hash
        args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        parser.error(str(exc))
