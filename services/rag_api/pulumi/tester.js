"use strict";

// Calls the deployed RAG service with your gcloud identity token.
// Usage: node tester.js [path]        (default path: /ready)
// The service URL comes from `pulumi stack output url`, or RAG_URL if set.
//
// The service is private. Your identity can call it only with roles/run.invoker
// on the service or project; project Owner and Editor include it. This stack
// grants no invokers; the API stack's ragStack config grants the API's account.
//
// One-time login to the Google project (opens a browser):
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
    const path = process.argv[2] || "/ready";
    const url = process.env.RAG_URL || run("pulumi stack output url");
    const token = run("gcloud auth print-identity-token");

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
