"use strict";

// End-to-end check of the deployed API -> ERE hop, run from your machine.
//
// It calls the private ERE Cloud Run service exactly as the API does: with a
// Google ID token for the API runtime service account (audience = ERE URL) and
// an X-Request-ID, then finds that request in ERE's Cloud Logging entries.
//
// Usage (from the repository root or anywhere):
//   node services/ere/e2e-local-tester.js
//
// Optional environment overrides:
//   ERE_URL       ERE service URL (default: `pulumi stack output url` in services/ere/pulumi)
//   API_SA        API runtime service account (default: `pulumi stack output serviceAccount`
//                 in services/api/pulumi)
//   GCP_PROJECT   Project for Cloud Logging (default: the-antagonist-513806)
//   LOG_WAIT_S    Seconds to wait for log entries (default: 90)
//
// One-time prerequisite: your gcloud user needs roles/iam.serviceAccountTokenCreator
// on the API runtime service account (project Owner does not include it). The
// script never changes IAM; if impersonation fails it prints the grant command.
//
// What this does NOT cover: the API's own EREClient fetching its token from the
// Cloud Run metadata server. That path runs only inside Cloud Run, on a real
// analysis whose claim matches the ERE profile.

const { execFileSync } = require("child_process");
const path = require("path");

const project = process.env.GCP_PROJECT || "the-antagonist-513806";
const logWaitSeconds = Number(process.env.LOG_WAIT_S || 90);
const servicesDir = path.resolve(__dirname, "..");
const results = [];

function run(command, args, cwd) {
    return execFileSync(command, args, {
        cwd,
        encoding: "utf8",
        stdio: ["ignore", "pipe", "pipe"],
    }).trim();
}

function stackOutput(dir, name) {
    try {
        return run("pulumi", ["stack", "output", name], path.join(servicesDir, dir, "pulumi"));
    } catch (error) {
        throw new Error(
            `Could not read \`pulumi stack output ${name}\` in services/${dir}/pulumi ` +
                `(${firstLine(error)}). Select the stack there or set the environment override.`,
        );
    }
}

// gcloud prints WARNING lines (e.g. about impersonation) before the real error.
function firstLine(error) {
    const lines = String(error.stderr || error.message || error).trim().split("\n");
    const meaningful = lines.filter((line) => line.trim() && !line.startsWith("WARNING:"));
    return (meaningful.find((line) => line.startsWith("ERROR:")) || meaningful[0] || lines[0]).slice(0, 300);
}

function record(name, ok, detail) {
    results.push({ name, ok });
    console.log(`${ok ? "PASS" : "FAIL"}  ${name}${detail ? ` - ${detail}` : ""}`);
}

function analyzeRequest(overrides = {}) {
    return {
        schema_version: "ere-service-1.0",
        operation: "predictor_selection",
        analysis_id: "e2e-local-tester",
        link_id: "L1",
        premise_statement_id: "C1",
        conclusion_statement_id: "C2",
        profile_id: "martin-monthly-cpi-unrate-diagnostic-v1",
        target: { series_id: "UNRATE", transform: "level" },
        predictor: { series_id: "CPIAUCSL", transform: "monthly_percentage_change" },
        claim_window: { start: "2020-01-01", end: "2021-01-01" },
        ...overrides,
    };
}

async function call(url, { token, requestId, body } = {}) {
    const headers = { Accept: "application/json" };
    if (token) headers.Authorization = `Bearer ${token}`;
    if (requestId) headers["X-Request-ID"] = requestId;
    if (body) headers["Content-Type"] = "application/json";
    const response = await fetch(url, {
        method: body ? "POST" : "GET",
        headers,
        body: body ? JSON.stringify(body) : undefined,
        redirect: "manual",
    });
    const text = await response.text();
    let json = null;
    try {
        json = JSON.parse(text);
    } catch {
        // Cloud Run's 401/403 pages are HTML.
    }
    return { status: response.status, json, requestId: response.headers.get("x-request-id") };
}

function readLogs(requestId) {
    const filter =
        `resource.type="cloud_run_revision" AND jsonPayload.service="ere" ` +
        `AND jsonPayload.correlation_id="${requestId}"`;
    const raw = run("gcloud", [
        "logging", "read", filter,
        "--project", project, "--freshness", "1h", "--limit", "20", "--format", "json",
    ]);
    return JSON.parse(raw || "[]").map((entry) => entry.jsonPayload || {});
}

async function waitForLogs(requestId, wanted) {
    const deadline = Date.now() + logWaitSeconds * 1000;
    let entries = [];
    while (Date.now() < deadline) {
        entries = readLogs(requestId);
        if (wanted.every((message) => entries.some((entry) => entry.message === message))) break;
        await new Promise((resolve) => setTimeout(resolve, 10000));
    }
    return entries;
}

async function main() {
    const ereUrl = (process.env.ERE_URL || stackOutput("ere", "url")).replace(/\/$/, "");
    const apiServiceAccount = process.env.API_SA || stackOutput("api", "serviceAccount");
    const requestId = `e2e-local-${Date.now()}`;
    console.log(`ERE service:     ${ereUrl}`);
    console.log(`API identity:    ${apiServiceAccount}`);
    console.log(`X-Request-ID:    ${requestId}\n`);

    // 1. Private: no token must be refused by Cloud Run before reaching ERE.
    const anonymous = await call(`${ereUrl}/api/v1/ready`);
    record("unauthenticated call is refused", [401, 403].includes(anonymous.status), `HTTP ${anonymous.status}`);

    // 2. Token as the API runtime service account.
    let apiToken;
    try {
        apiToken = run("gcloud", [
            "auth", "print-identity-token",
            `--impersonate-service-account=${apiServiceAccount}`,
            `--audiences=${ereUrl}`,
            "--include-email",
        ]);
    } catch (error) {
        record("impersonate the API service account", false, firstLine(error));
        console.log(
            "\nGrant yourself token creation on that account once (changes IAM), then rerun:\n" +
                `  gcloud iam service-accounts add-iam-policy-binding ${apiServiceAccount} \\\n` +
                `    --member="user:$(gcloud config get-value account)" \\\n` +
                `    --role=roles/iam.serviceAccountTokenCreator --project ${project}`,
        );
        return finish();
    }
    record("impersonate the API service account", true);

    // 3. Readiness as the API: proves run.invoker and a validated bundle.
    const ready = await call(`${ereUrl}/api/v1/ready`, { token: apiToken });
    record(
        "API identity can reach ERE and the bundle is loaded",
        ready.status === 200 && ready.json?.ready === true,
        ready.json?.run_id ? `run_id ${ready.json.run_id.slice(0, 12)}…` : `HTTP ${ready.status} ${JSON.stringify(ready.json)}`,
    );

    // 4. The request the API sends after a passed factual gate.
    const analyze = await call(`${ereUrl}/api/v1/relationships/analyze`, {
        token: apiToken,
        requestId,
        body: analyzeRequest(),
    });
    record(
        "matching request returns completed statistical context",
        analyze.status === 200 && analyze.json?.status === "completed" && analyze.json?.code === "diagnostic_completed",
        `HTTP ${analyze.status} ${analyze.json?.status}/${analyze.json?.code}`,
    );
    record("ERE echoes the API's X-Request-ID", analyze.requestId === requestId, analyze.requestId || "missing");

    // 5. The profile refusal the API relies on: year-over-year inflation is not this profile.
    const yoy = await call(`${ereUrl}/api/v1/relationships/analyze`, {
        token: apiToken,
        requestId: `${requestId}-yoy`,
        body: analyzeRequest({ predictor: { series_id: "CPIAUCSL", transform: "yoy" } }),
    });
    record(
        "year-over-year inflation is refused as unsupported",
        yoy.status === 200 && yoy.json?.status === "unsupported" && yoy.json?.code === "metric_mismatch",
        `HTTP ${yoy.status} ${yoy.json?.status}/${yoy.json?.code}`,
    );

    // 6. Traceability: the same ID appears as ERE's correlation_id in Cloud Logging.
    console.log(`\nWaiting up to ${logWaitSeconds}s for ERE log entries…`);
    const wanted = ["ere_analysis_completed", "request_completed"];
    let entries = [];
    try {
        entries = await waitForLogs(requestId, wanted);
    } catch (error) {
        record("ERE logs carry the request's correlation_id", false, firstLine(error));
        return finish();
    }
    const found = wanted.filter((message) => entries.some((entry) => entry.message === message));
    record(
        "ERE logs carry the request's correlation_id",
        found.length === wanted.length,
        `found ${found.join(", ") || "nothing"} for correlation_id=${requestId}`,
    );
    return finish();
}

function finish() {
    const failed = results.filter((result) => !result.ok).length;
    console.log(`\n${results.length - failed}/${results.length} checks passed.`);
    process.exitCode = failed ? 1 : 0;
}

main().catch((error) => {
    console.error(`ERROR  ${error.message}`);
    process.exitCode = 1;
});
