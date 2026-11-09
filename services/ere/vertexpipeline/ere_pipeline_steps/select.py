"""Run predictor selection on <run>/history into a new <run>/selection bundle."""

import argparse
import sys

from . import common


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m ere_pipeline_steps.select", description=__doc__)
    parser.add_argument("--bundle-root", required=True, help="gs://BUCKET/path, no trailing slash")
    parser.add_argument("--job-name", required=True, help="Vertex pipeline job name (run directory)")
    args = parser.parse_args(argv)
    log = common.setup_logging("select", args.job_name)

    def body():
        dirs = common.run_dirs(args.bundle_root, args.job_name)
        common.call_runner(
            log,
            ["select", "--config", common.CONFIG, "--snapshot", dirs.history, "--output", dirs.selection],
            {"snapshot_uri": dirs.history_uri, "output_uri": dirs.selection_uri},
        )
        return 0

    return common.run_step(log, {"bundle_root": args.bundle_root[:512]}, body)


if __name__ == "__main__":
    sys.exit(main())
