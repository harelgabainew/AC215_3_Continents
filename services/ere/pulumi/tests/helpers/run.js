"use strict";

const { spawnSync } = require("node:child_process");
const path = require("node:path");

// Runs the whole Pulumi program in a fresh process (module-level code runs once
// per require) and returns { registrations, outputs } or { error }.
function runProgram(config = {}) {
    const result = spawnSync(process.execPath, [path.join(__dirname, "run-program.js")], {
        encoding: "utf8",
        env: { ...process.env, TEST_CONFIG: JSON.stringify({ "gcp:project": "test-project", ...config }) },
        timeout: 60000,
    });
    const out = result.stdout || "";
    const ok = out.lastIndexOf("\nRESULT:");
    if (ok >= 0) return JSON.parse(out.slice(ok + "\nRESULT:".length));
    const bad = out.lastIndexOf("\nERROR:");
    if (bad >= 0) return { error: JSON.parse(out.slice(bad + "\nERROR:".length)).message };
    return { error: `no result; status ${result.status}; stderr: ${result.stderr}` };
}

const ofType = (run, type) => run.registrations.filter((r) => r.type === type);
const byName = (run, name) => run.registrations.find((r) => r.name === name);

module.exports = { runProgram, ofType, byName };
