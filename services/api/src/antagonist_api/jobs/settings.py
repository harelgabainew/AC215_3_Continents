"""Explicit local/cloud settings. Paid discussion work defaults off."""
import os
from dataclasses import dataclass


def flag(env, name, default=False):
    value = env.get(name, str(default)).lower()
    if value not in {"true", "false", "1", "0"}:
        raise ValueError(f"{name} must be true or false")
    return value in {"true", "1"}


def integer(env, name, default, minimum=1, maximum=10000000):
    value = int(env.get(name, default))
    if not minimum <= value <= maximum:
        raise ValueError(f"Invalid {name}")
    return value


@dataclass(frozen=True)
class DiscussionSettings:
    enabled: bool = False
    synthesis_enabled: bool = False
    dispatch_enabled: bool = True
    store: str = "sqlite"
    sqlite_path: str = "./data/discussions.sqlite3"
    development_uid: str | None = None
    project_id: str | None = None
    database: str = "(default)"
    collection: str = "discussion_jobs"
    worker_url: str | None = None
    queue_project: str | None = None
    queue_location: str | None = None
    queue_name: str | None = None
    task_service_account: str | None = None
    reconciler_service_account: str | None = None
    stage_timeout: int = 900
    job_timeout: int = 7200
    retention: int = 604800
    lease_seconds: int = 120
    max_active_jobs: int = 2
    max_daily_jobs: int = 20
    daily_budget_multiplier: int = 1
    unlimited_local_daily_usage: bool = False
    max_attempts: int = 2
    preparation_enabled: bool = False
    preparation_generation_calls: int = 8

    def __post_init__(self):
        if type(self.daily_budget_multiplier) is not int or not 1 <= self.daily_budget_multiplier <= 10:
            raise ValueError("Invalid DISCUSSION_DAILY_BUDGET_MULTIPLIER")
        if self.unlimited_local_daily_usage and (self.store != "sqlite" or not self.development_uid):
            raise ValueError("Unlimited daily usage requires a local SQLite development identity")

    def daily_usage_exempt(self, owner):
        return self.unlimited_local_daily_usage and owner == self.development_uid

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env
        store = env.get("DISCUSSION_STORE", "sqlite")
        if store not in {"sqlite", "firestore"}:
            raise ValueError("DISCUSSION_STORE must be sqlite or firestore")
        enabled = flag(env, "DISCUSSION_ENABLED")
        uid = env.get("DISCUSSION_DEVELOPMENT_UID") or None
        cloud = bool(env.get("K_SERVICE") or env.get("FUNCTION_TARGET"))
        unlimited = flag(env, "LOCAL_UNLIMITED_DAILY_USAGE")
        if unlimited and (cloud or store != "sqlite" or not uid):
            raise ValueError("Unlimited daily usage requires a local SQLite development identity")
        if uid and (cloud or store != "sqlite"):
            raise ValueError("Development discussion identity is only allowed with local SQLite")
        if enabled and cloud and store != "firestore":
            raise ValueError("Hosted discussion requires durable Firestore storage")
        return cls(
            enabled=enabled, synthesis_enabled=flag(env, "DISCUSSION_SYNTHESIS_ENABLED"),
            preparation_enabled=flag(env, "DISCUSSION_PREPARATION_ENABLED"),
            preparation_generation_calls=integer(env, "DISCUSSION_PREPARATION_GENERATION_CALLS", 8, 1, 40),
            dispatch_enabled=flag(env, "DISCUSSION_DISPATCH_ENABLED", True),
            store=store, sqlite_path=env.get("DISCUSSION_SQLITE_PATH", "./data/discussions.sqlite3"),
            development_uid=uid, project_id=env.get("DISCUSSION_PROJECT_ID"),
            database=env.get("DISCUSSION_FIRESTORE_DATABASE", "(default)"),
            collection=env.get("DISCUSSION_FIRESTORE_COLLECTION", "discussion_jobs"),
            worker_url=env.get("DISCUSSION_WORKER_URL"),
            queue_project=env.get("DISCUSSION_QUEUE_PROJECT"), queue_location=env.get("DISCUSSION_QUEUE_LOCATION"),
            queue_name=env.get("DISCUSSION_QUEUE_NAME"), task_service_account=env.get("DISCUSSION_TASK_SERVICE_ACCOUNT"),
            reconciler_service_account=env.get("DISCUSSION_RECONCILER_SERVICE_ACCOUNT"),
            stage_timeout=integer(env,"DISCUSSION_STAGE_TIMEOUT_SECONDS",900,10,900),
            job_timeout=integer(env,"DISCUSSION_JOB_TIMEOUT_SECONDS",7200,60,86400),
            retention=integer(env,"DISCUSSION_RETENTION_SECONDS",604800,3600,2592000),
            lease_seconds=integer(env,"DISCUSSION_LEASE_SECONDS",120,30,300),
            max_active_jobs=integer(env,"DISCUSSION_MAX_ACTIVE_JOBS",2,1,20),
            max_daily_jobs=integer(env,"DISCUSSION_MAX_DAILY_JOBS",20,1,10000),
            daily_budget_multiplier=integer(env,"DISCUSSION_DAILY_BUDGET_MULTIPLIER",1,1,10),
            unlimited_local_daily_usage=unlimited,
            max_attempts=integer(env,"DISCUSSION_MAX_ATTEMPTS",2,1,3),
        )
