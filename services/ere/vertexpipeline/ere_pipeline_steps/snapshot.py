"""Fetch FRED histories at a pinned vintage into <bundle_root>/<job_name>/history."""

import argparse
import os
import sys

from . import common


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m ere_pipeline_steps.snapshot", description=__doc__)
    parser.add_argument("--bundle-root", required=True, help="gs://BUCKET/path, no trailing slash")
    parser.add_argument("--job-name", required=True, help="Vertex pipeline job name (run directory)")
    parser.add_argument("--vintage", required=True, help="FRED realtime date, YYYY-MM-DD")
    parser.add_argument("--fred-secret", required=True, help="projects/P/secrets/S/versions/latest")
    args = parser.parse_args(argv)
    # Before the runner (and httpx) is imported: httpx would log key-bearing URLs.
    log = common.setup_logging("snapshot", args.job_name)

    def body():
        dirs = common.run_dirs(args.bundle_root, args.job_name)
        vintage = common.check_vintage(args.vintage)
        key = common.read_secret(args.fred_secret)
        # The runner reads the key from the environment; it is never logged.
        os.environ["FRED_API_KEY"] = key
        del key
        log.info("fred_key_loaded", extra={"fred_secret": args.fred_secret})
        common.call_runner(
            log,
            ["snapshot", "--config", common.CONFIG, "--vintage", vintage, "--output", dirs.history],
            {"output_uri": dirs.history_uri, "vintage": vintage},
        )
        return 0

    return common.run_step(log, {
        "bundle_root": args.bundle_root[:512], "vintage": args.vintage[:64],
        "fred_secret": common.secret_name_field(args.fred_secret),
    }, body)


if __name__ == "__main__":
    sys.exit(main())
