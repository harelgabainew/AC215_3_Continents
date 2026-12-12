"use strict";

// Offline harness: every resource registration and invoke is answered by a mock,
// so no cloud credentials, cluster or network are needed.
const pulumi = require("@pulumi/pulumi");

function setup(config = { "gcp:project": "test-project" }) {
    const registrations = [];
    const calls = [];
    pulumi.runtime.setMocks(
        {
            newResource(args) {
                registrations.push(args);
                return {
                    id: `${args.name}-id`,
                    state: {
                        ...args.inputs,
                        email: `${args.inputs.accountId || args.name}@test-project.iam.gserviceaccount.com`,
                        name: args.inputs.name || args.name,
                        endpoint: "203.0.113.10",
                        masterAuth: { clusterCaCertificate: "Y2EtZGF0YQ==" },
                    },
                };
            },
            call(args) {
                calls.push(args);
                if (args.token === "gcp:organizations/getClientConfig:getClientConfig") {
                    return { accessToken: "fake-token", project: "test-project", region: "us-central1" };
                }
                throw new Error(`unexpected invoke ${args.token}`);
            },
        },
        "antagonist-gke",
        "dev",
        false,
    );
    pulumi.runtime.setAllConfig(config);
    return {
        registrations,
        calls,
        byType: (type) => registrations.filter((r) => r.type === type),
        byName: (name) => registrations.find((r) => r.name === name),
    };
}

async function loadStack(config) {
    const env = setup(config);
    // Fresh program evaluation per scenario.
    for (const key of Object.keys(require.cache)) {
        if (/infra\/gke\/pulumi\/(index|network|cluster)\.js$/.test(key.replace(/\\/g, "/"))) delete require.cache[key];
    }
    const stack = require("../index");
    const outputs = {};
    for (const [key, value] of Object.entries(stack)) {
        outputs[key] = await new Promise((resolve) => pulumi.output(value).apply(resolve));
    }
    await Promise.all(env.registrations.map((r) => Promise.resolve(r.inputs)));
    return { ...env, stack, outputs };
}

module.exports = { setup, loadStack, pulumi };
