"use strict";

// Child-process harness: loads ../index.js against Pulumi mocks with the stack
// config given in the CI_PULUMI_CONFIG environment variable (JSON) and prints
// one JSON document describing the registered resources and stack outputs, or
// the error thrown while the program loaded. Needs no cloud credentials.
const pulumi = require("@pulumi/pulumi");

const registrations = [];
const projectNumber = "123456789012";
pulumi.runtime.setMocks({
    newResource(args) {
        registrations.push({ type: args.type, name: args.name, inputs: args.inputs });
        const state = { ...args.inputs };
        if (args.type === "gcp:serviceaccount/account:Account") {
            state.email = `${args.inputs.accountId}@${args.inputs.project}.iam.gserviceaccount.com`;
            state.name = `projects/${args.inputs.project}/serviceAccounts/${state.email}`;
        } else if (args.type === "gcp:iam/workloadIdentityPool:WorkloadIdentityPool") {
            state.name = `projects/${projectNumber}/locations/global/workloadIdentityPools/${args.inputs.workloadIdentityPoolId}`;
        } else if (args.type === "gcp:iam/workloadIdentityPoolProvider:WorkloadIdentityPoolProvider") {
            state.name = `projects/${projectNumber}/locations/global/workloadIdentityPools/${args.inputs.workloadIdentityPoolId}/providers/${args.inputs.workloadIdentityPoolProviderId}`;
        }
        return { id: `${args.name}-id`, state };
    },
    call(args) {
        return args.inputs;
    },
}, "antagonist-ci", "test", false);
pulumi.runtime.setAllConfig(JSON.parse(process.env.CI_PULUMI_CONFIG || "{}"));

async function main() {
    let stack;
    try {
        stack = require("../index.js");
    } catch (error) {
        process.stdout.write(JSON.stringify({ error: String(error && error.message || error), registrations }));
        return;
    }
    const outputs = {};
    for (const [key, value] of Object.entries(stack)) outputs[key] = await pulumi.output(value).promise();
    await pulumi.runtime.waitForRPCs?.();
    process.stdout.write(JSON.stringify({ outputs, registrations }));
}
main().catch((error) => {
    process.stdout.write(JSON.stringify({ error: String(error && error.message || error), registrations }));
});
