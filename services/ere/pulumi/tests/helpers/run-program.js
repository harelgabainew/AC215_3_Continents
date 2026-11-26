"use strict";

// Child-process harness: runs index.js once under Pulumi mocks with the stack
// config given in TEST_CONFIG (JSON) and prints the registered resources and
// resolved stack outputs as one JSON line. No cloud access is possible: the
// monitor is replaced by pulumi.runtime.setMocks.
const pulumi = require("@pulumi/pulumi");

const registrations = [];
pulumi.runtime.setMocks({
    newResource(args) {
        registrations.push({ type: args.type, name: args.name, inputs: args.inputs });
        const state = { ...args.inputs };
        if (args.type === "docker-build:index:Image") state.digest = "sha256:" + "d".repeat(64);
        if (args.type === "gcp:serviceaccount/account:Account") {
            state.email = `${args.inputs.accountId}@test-project.iam.gserviceaccount.com`;
            state.name = `projects/test-project/serviceAccounts/${state.email}`;
        }
        if (args.type === "gcp:cloudrunv2/service:Service") state.uri = "https://ere-test.run.app";
        if (args.type === "gcp:artifactregistry/repository:Repository") state.name = args.inputs.repositoryId;
        return { id: `${args.name}-id`, state };
    },
    call(args) {
        if (args.token === "gcp:organizations/getClientConfig:getClientConfig") {
            return { accessToken: "fake-token", project: "test-project", region: "us-central1" };
        }
        return args.inputs;
    },
}, "antagonist-ere", "test", false);
pulumi.runtime.setAllConfig(JSON.parse(process.env.TEST_CONFIG || "{}"));

(async () => {
    const stack = require("../../index");
    const outputs = {};
    for (const [key, value] of Object.entries(stack)) outputs[key] = await pulumi.output(value).promise();
    process.stdout.write("\nRESULT:" + JSON.stringify({ registrations, outputs }) + "\n");
})().catch((error) => {
    process.stdout.write("\nERROR:" + JSON.stringify({ message: String(error && error.message || error) }) + "\n");
    process.exitCode = 1;
});
