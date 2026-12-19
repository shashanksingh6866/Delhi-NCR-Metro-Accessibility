
"""End-to-end Delhi-NCR Metro data processing pipeline."""

import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"

PIPELINE_STAGES = [
    ("Boundary extraction", "extract_boundary.py"),
    ("Data ingestion", "data_ingestion.py"),
    ("Data validation", "data_validation.py"),
    ("Non-DMRC station verification", "station_verification.py"),
    ("DMRC station reconciliation", "dmrc_verification.py"),
    ("Coordinate verification", "coordinate_verification.py"),
    ("Spatial processing", "spatial_processing.py"),
    ("Route processing", "route_processing.py"),
]


def run_pipeline():
    start_time = time.perf_counter()

    print("=" * 65)
    print("DELHI-NCR METRO ACCESSIBILITY PIPELINE")
    print("=" * 65)

    missing = [
        filename
        for _, filename in PIPELINE_STAGES
        if not (SRC_DIR / filename).is_file()
    ]

    if missing:
        print(f"Missing pipeline modules: {missing}")
        return 1

    for index, (stage, filename) in enumerate(PIPELINE_STAGES, 1):
        print(
            f"\n[{index}/{len(PIPELINE_STAGES)}] {stage}",
            flush=True,
        )
        print("-" * 65, flush=True)

        stage_start = time.perf_counter()

        result = subprocess.run(
            [sys.executable, str(SRC_DIR / filename)],
            cwd=PROJECT_ROOT,
            check=False,
        )

        if result.returncode != 0:
            print(f"\nFAILED: {stage}")
            print(f"Exit code: {result.returncode}")
            print("Pipeline terminated.")
            return result.returncode

        elapsed = time.perf_counter() - stage_start
        print(f"\nCompleted in {elapsed:.2f} seconds.")

    total_time = time.perf_counter() - start_time

    print("\n" + "=" * 65)
    print("PIPELINE COMPLETED SUCCESSFULLY")
    print(f"Total execution time: {total_time:.2f} seconds")
    print("=" * 65)

    return 0


if __name__ == "__main__":
    sys.exit(run_pipeline())
