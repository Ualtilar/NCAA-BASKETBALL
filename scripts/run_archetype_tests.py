"""Run the archetype-engine tests without requiring pytest.

The existing suite contains both unittest.TestCase tests and plain
pytest-style test functions. Standard unittest discovery silently skips
those plain functions, so this runner collects both styles.

By default the real-season integration test is excluded because it reads
from the user's local scouting database. Pass --include-integration to run it.
"""

from __future__ import annotations

import argparse
import importlib.util
import inspect
import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEST_DIR = PROJECT_ROOT / "tests" / "archetype_engine"
INTEGRATION_MODULES = {"test_real_season_integration"}


def load_test_module(path: Path):
    module_name = f"_archetype_test_{path.stem}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load test module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def build_suite(include_integration: bool = False):
    suite = unittest.TestSuite()
    collected = 0
    skipped = []

    for path in sorted(TEST_DIR.glob("test_*.py")):
        if path.stem in INTEGRATION_MODULES and not include_integration:
            skipped.append(path.name)
            continue

        module = load_test_module(path)

        for value in vars(module).values():
            if (
                inspect.isclass(value)
                and issubclass(value, unittest.TestCase)
                and value is not unittest.TestCase
                and value.__module__ == module.__name__
            ):
                tests = unittest.defaultTestLoader.loadTestsFromTestCase(value)
                suite.addTests(tests)
                collected += tests.countTestCases()

        for name, value in vars(module).items():
            if (
                name.startswith("test_")
                and inspect.isfunction(value)
                and value.__module__ == module.__name__
            ):
                suite.addTest(unittest.FunctionTestCase(
                    value,
                    description=f"{path.name}::{name}",
                ))
                collected += 1

    return suite, collected, skipped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--include-integration",
        action="store_true",
        help="include the real-season test that reads the local scouting DB",
    )
    args = parser.parse_args()

    if not TEST_DIR.is_dir():
        raise SystemExit(f"Test directory not found: {TEST_DIR}")

    sys.path.insert(0, str(PROJECT_ROOT))
    suite, collected, skipped = build_suite(args.include_integration)
    print(f"Collected tests: {collected}")
    if skipped:
        print("Skipped database integration modules: " + ", ".join(skipped))

    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
