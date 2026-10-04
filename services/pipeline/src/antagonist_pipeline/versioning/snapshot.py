# TODO — Milestone 2
# Purpose: Stage, validate, and publish immutable data snapshots.
# Owner: Martin; Pam reviews storage/restore
#
# Tasks:
# - Stage -> validate -> hash/count -> publish; the manifest is the ready signal (Guide §6.4).
# - Never overwrite a cited snapshot; new content gets a new snapshot ID (REQ-DAT-004).
# - Restore/verify a selected snapshot for replay mode (MS2-008, D06).
