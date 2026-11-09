"""Validate <run>/selection with the ERE service loader and log a bundle summary.

An invalid bundle fails the step. The comparison with the reviewed stage 1 run
is informational only: a new acquisition may legitimately differ.
"""

import argparse
import sys

from . import common


# docs/milestones/ms3/evidence/ere-stage1-2026-11-06 (reviewed run).
REVIEWED_BIC = 470.45021472689757
REVIEWED_REMOVED = ["cpi", "retail_sales", "oil_price"]
REVIEWED_LAGS = 3


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python -m ere_pipeline_steps.validate", description=__doc__.splitlines()[0]
    )
    parser.add_argument("--bundle-root", required=True, help="gs://BUCKET/path, no trailing slash")
    parser.add_argument("--job-name", required=True, help="Vertex pipeline job name (run directory)")
    args = parser.parse_args(argv)
    log = common.setup_logging("validate", args.job_name)

    def body():
        dirs = common.run_dirs(args.bundle_root, args.job_name)

        from antagonist_ml.ere.artifacts import BundleError, load_bundle

        try:
            bundle = load_bundle(dirs.selection)
        except BundleError as exc:
            log.error("bundle_invalid", extra={"bundle_gcs_uri": dirs.selection_uri, "error_code": exc.code})
            raise common.StepError(f"The report bundle is invalid ({exc.code}).", code=exc.code) from None
        report = bundle.report
        log.info("bundle_validated", extra={
            "bundle_gcs_uri": dirs.selection_uri,
            "run_id": bundle.manifest["run_id"],
            "report_sha256": bundle.report_sha256,
            "snapshot_id": report["snapshot_id"],
            "data_vintage": report["data_vintage"],
            "selected_lags": report["selected_lags"],
            "bic": report["bic"],
            "retained_predictors": report["retained_predictors"],
            "removed_predictors": report["removed_predictors"],
            "claim_predictor_retained": report["claim_predictor_retained"],
            "reviewed_comparison": {
                "informational_only": True,
                "reviewed_bic": REVIEWED_BIC,
                "bic_matches": report["bic"] == REVIEWED_BIC,
                "removed_predictors_match": report["removed_predictors"] == REVIEWED_REMOVED,
                "selected_lags_match": report["selected_lags"] == REVIEWED_LAGS,
            },
        })
        return 0

    return common.run_step(log, {"bundle_root": args.bundle_root[:512]}, body)


if __name__ == "__main__":
    sys.exit(main())
