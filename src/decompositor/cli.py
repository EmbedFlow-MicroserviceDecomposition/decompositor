import argparse
from importlib.metadata import version


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="decompositor",
        description="Research tooling for decomposing Java monoliths.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {version('fyp-decompositor')}",
    )
    parser.parse_args()
