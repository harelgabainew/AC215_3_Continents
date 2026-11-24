"use strict";

// Offline harness: every resource registration and invoke is answered by a mock,
// so no cloud credentials, Docker daemon or network are needed.
const pulumi = require("@pulumi/pulumi");

const DIGEST = "sha256:" + "a".repeat(64);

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
                        selfLink: `https://compute/${args.name}`,
                        address: args.inputs.address || "10.20.0.99",
                        name: args.inputs.name || args.name,
                        repositoryId: args.inputs.repositoryId,
                        digest: DIGEST,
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
        "antagonist-data",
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
        if (/services\/data\/pulumi\/(index|network|chroma|ingest)\.js$/.test(key.replace(/\\/g, "/"))) delete require.cache[key];
    }
    const stack = require("../index");
    await pulumi.all(Object.values(stack)).promise();
    // Wait for all registrations to settle.
    await Promise.all(env.registrations.map((r) => Promise.resolve(r.inputs)));
    return { ...env, stack };
}

module.exports = { setup, loadStack, pulumi, DIGEST };
