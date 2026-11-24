"use strict";

// Child-process harness: loads ../../index.js once under Pulumi mocks and writes
// what it registered to RESULT_FILE. Pulumi programs run their module-level code
// once per process, so each configuration variant gets its own process.
//
// Input (environment): TEST_CONFIG (JSON, full config keys), TEST_STACKS (JSON,
// stack name -> outputs), RESULT_FILE, optional TEST_NODE_VERSION.
// No cloud access: every resource and invoke is answered by the mocks below, so
// the local Command provider is never started.
const fs = require("node:fs");
const pulumi = require("@pulumi/pulumi");

const registrations = [];
// Pulumi's wire marker for secret values; inputs are unwrapped and the secret
// top-level input names are reported separately.
const SECRET_SIG = "4dabf18193072939515e22adb298388d";
const unwrap = (value) => (value && typeof value === "object" && value[SECRET_SIG] ? value.value : value);
const stacks = JSON.parse(process.env.TEST_STACKS || "{}");
const warnings = [];

if (process.env.TEST_NODE_VERSION) {
    Object.defineProperty(process.versions, "node", { value: process.env.TEST_NODE_VERSION, configurable: true });
}
pulumi.log.warn = (message) => warnings.push(String(message));

pulumi.runtime.setMocks({
    newResource(args) {
        const secrets = Object.keys(args.inputs).filter((key) => args.inputs[key] && args.inputs[key][SECRET_SIG]);
        const inputs = Object.fromEntries(Object.entries(args.inputs).map(([key, value]) => [key, unwrap(value)]));
        registrations.push({ type: args.type, name: args.name, inputs, secrets });
        if (args.type === "pulumi:pulumi:StackReference") {
            return { id: args.name, state: { ...args.inputs, outputs: stacks[args.inputs.name] || {}, secretOutputNames: [] } };
        }
        if (args.type === "command:local:Command") {
            return { id: `${args.name}-id`, state: { ...args.inputs, stdout: "  sites/test/releases/mock-release  \n", stderr: "" } };
        }
        return { id: `${args.name}-id`, state: args.inputs };
    },
    call(args) {
        if (args.token === "gcp:organizations/getClientConfig:getClientConfig") {
            return { accessToken: "mock-access-token", project: "test-project", region: "", zone: "", id: "mock" };
        }
        return args.inputs;
    },
}, "antagonist-web", "dev", false);
pulumi.runtime.setAllConfig(JSON.parse(process.env.TEST_CONFIG || "{}"));

async function main() {
    let result;
    try {
        const stack = require("../../index");
        const outputs = {};
        for (const key of Object.keys(stack)) outputs[key] = await pulumi.output(stack[key]).promise();
        result = { registrations, outputs, warnings };
    } catch (error) {
        result = { error: String(error && error.message), registrations, warnings };
    }
    fs.writeFileSync(process.env.RESULT_FILE, JSON.stringify(result));
    process.exit(0);
}
main();
