"use strict";

// Calls the deployed API with a bearer token.
// Usage: node tester.js [path]        (default path: /api/v1/health)
// The service URL comes from `pulumi stack output url`, or API_URL if set.
//
// With authStack set, the service is public at the IAM layer and the API requires
// a Firebase ID token from an allowlisted account: set API_TOKEN to one, e.g.
// from `node token-helper.js` in services/auth/pulumi. Without API_TOKEN this
// sends your gcloud identity token, which works only when authStack is unset.
// The token is never printed.
//
// One-time login to the Google project (opens a browser; use an account with
// access to the project, e.g. roles/run.invoker or Owner):
//   gcloud auth login
//   gcloud config set project the-antagonist-513806
// For `pulumi up` you also need application-default credentials:
//   gcloud auth application-default login
//   gcloud auth application-default set-quota-project the-antagonist-513806
// Check the active account with: gcloud auth list

const { execSync } = require("child_process");

function run(command) {
    return execSync(command, { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim();
}

async function main() {
    const path = process.argv[2] || "/api/v1/health";
    const url = process.env.API_URL || run("pulumi stack output url");
    const token = process.env.API_TOKEN?.trim() || run("gcloud auth print-identity-token");

    const started = Date.now();
    const response = await fetch(new URL(path, url), {
        headers: { Authorization: `Bearer ${token}` },
    });
    const body = await response.text();

    console.log(`GET ${new URL(path, url)} -> ${response.status} (${Date.now() - started} ms)`);
    try {
        console.log(JSON.stringify(JSON.parse(body), null, 2));
    } catch {
        console.log(body);
    }
    process.exitCode = response.ok ? 0 : 1;
}

main().catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
});
