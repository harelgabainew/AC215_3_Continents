"use strict";

// Child-process harness: Pulumi program code runs once per require, so each
// config scenario runs in its own process. Config comes from AUTH_TEST_CONFIG
// (JSON); the result is printed as one JSON line prefixed with RESULT:.
// Fully offline: all resources and invokes are mocked.
const pulumi = require("@pulumi/pulumi");

const registrations = [];
const invokes = [];
const warnings = [];
pulumi.runtime.setMocks({
    newResource(args) {
        registrations.push({ type: args.type, name: args.name, inputs: args.inputs });
        return { id: `${args.name}-id`, state: { ...args.inputs, appId: "1:123:web:abc" } };
    },
    call(args) {
        invokes.push(args.token);
        if (args.token === "gcp:firebase/getWebAppConfig:getWebAppConfig") {
            return { ...args.inputs, apiKey: "test-api-key", authDomain: "test-project.firebaseapp.com" };
        }
        return args.inputs;
    },
}, "antagonist-auth", "test", false);
pulumi.runtime.setAllConfig(JSON.parse(process.env.AUTH_TEST_CONFIG || "{}"));
pulumi.log.warn = (message) => { warnings.push(String(message)); };

(async () => {
    let result;
    try {
        const stack = require("../index");
        const outputs = await pulumi.output(stack).promise();
        // Wait for every registration to be recorded before reporting.
        await pulumi.all(Object.values(stack)).promise();
        await new Promise((resolve) => setImmediate(resolve));
        result = { ok: true, outputs, registrations, invokes, warnings };
    } catch (error) {
        result = { ok: false, error: String(error && error.message || error), warnings };
    }
    process.stdout.write(`RESULT:${JSON.stringify(result)}\n`);
    process.exit(0);
})();
