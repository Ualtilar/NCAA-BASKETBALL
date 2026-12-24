# Pass-First PG archetype patch

Extract this archive into the NCAA Scouting project root and allow files to merge/overwrite.

Included:
- `analytics/archetype_engine/`: five updated modules.
- `tests/archetype_engine/`: focused regression tests for the updated behavior.
- `PASS_FIRST_PG_BENCHMARK_AUDIT.md`: data audit, new ranking, limitations, and test results.

The feature export used for this review ends on 2026-12-15 even though its requested cutoff metadata is 2026-12-21. Refresh enrichment through 2026-12-21 before final benchmark acceptance.

No database migration is required.

## Run the focused tests without installing pytest

From the project root in PowerShell:

```powershell
$TestFiles = @(
    "tests\archetype_engine\test_feature_engine.py",
    "tests\archetype_engine\test_metric_registry.py",
    "tests\archetype_engine\test_pipeline.py",
    "tests\archetype_engine\test_profile_builder.py",
    "tests\archetype_engine\test_season_player_features.py"
)

foreach ($Test in $TestFiles) {
    & .\.venv\Scripts\python.exe $Test
    if ($LASTEXITCODE -ne 0) {
        throw "Test failed: $Test"
    }
}
```

These focused files include the new regression tests and run using their built-in test runners.
