"use strict";

// Read-only copies of the live Cloud Run containers. The GKE copy takes its
// image, command and environment from the running production services, so it
// matches them without any change to the API stack. Nothing here writes to
// Cloud Run or Secret Manager.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");

// The revision template of a live Cloud Run v2 service.
function liveTemplate({ project, region, name }) {
    return gcp.cloudrunv2.getServiceOutput({ project, location: region, name }).apply((service) => {
        const template = (service.templates || [])[0];
        const container = template && (template.containers || [])[0];
        if (!container || !container.image) {
            throw new pulumi.RunError(`Cloud Run service ${name} has no container to copy.`);
        }
        return template;
    });
}

// The first container of a live Cloud Run v2 service.
function liveContainer({ project, region, name }) {
    return liveTemplate({ project, region, name }).apply((template) => template.containers[0]);
}

// The first container of a live Cloud Run v2 job.
function liveJobContainer({ project, region, name }) {
    return gcp.cloudrunv2.getJobOutput({ project, location: region, name }).apply((job) => {
        const execution = (job.templates || [])[0];
        const task = execution && (execution.templates || [])[0];
        const container = task && (task.containers || [])[0];
        if (!container || !container.image) {
            throw new pulumi.RunError(`Cloud Run job ${name} has no container to copy.`);
        }
        return container;
    });
}

// Kubernetes expands $(NAME) and reduces $$ to $ in env values, command and
// args, so every literal "$" is written "$$".
const escapeValue = (value) => String(value ?? "").split("$").join("$$");

const secretId = (secret) => String(secret).split("/").pop();

// Splits a live env list into plain values and Secret Manager references, then
// applies overrides (a name mapped to a value; an existing entry is replaced in
// place, a new one is appended).
function planEnv(envs, overrides) {
    const plain = [];
    const secrets = [];
    for (const env of envs || []) {
        const ref = ((env.valueSources || [])[0]?.secretKeyReves || [])[0];
        if (ref && ref.secret) {
            secrets.push({ name: env.name, secret: secretId(ref.secret), version: String(ref.version || "latest") });
        } else {
            plain.push({ name: env.name, value: env.value ?? "" });
        }
    }
    for (const [name, value] of Object.entries(overrides)) {
        const secretIndex = secrets.findIndex((s) => s.name === name);
        if (secretIndex >= 0) secrets.splice(secretIndex, 1);
        const existing = plain.find((e) => e.name === name);
        if (existing) existing.value = value;
        else plain.push({ name, value });
    }
    return { plain, secrets };
}

// The env list for a Kubernetes container and the Secret that backs it.
// `overrides` may hold Outputs; they resolve before the list is built.
function containerEnv({ project, container, overrides, secretName }) {
    const plan = pulumi.all([container, pulumi.output(overrides)]).apply(([live, resolved]) => planEnv(live.envs, resolved));
    const env = plan.apply(({ plain, secrets }) => [
        ...plain.map((e) => ({ name: e.name, value: escapeValue(e.value) })),
        ...secrets.map((s) => ({ name: s.name, valueFrom: { secretKeyRef: { name: secretName, key: s.name } } })),
    ]);
    // Values are read at deploy time by whoever runs Pulumi; pods get no Secret
    // Manager access. Pinned versions also roll the pods when a key changes.
    const stringData = pulumi.secret(
        plan.apply(async ({ secrets }) => {
            const data = {};
            for (const s of secrets) {
                const version = await gcp.secretmanager.getSecretVersion({ project, secret: s.secret, version: s.version });
                data[s.name] = version.secretData;
            }
            return data;
        }),
    );
    const secretVersions = plan.apply(({ secrets }) => secrets.map((s) => `${s.name}=${s.secret}/${s.version}`).sort().join(","));
    const value = (name) => plan.apply(({ plain }) => (plain.find((e) => e.name === name) || {}).value);
    return { env, stringData, secretVersions, value };
}

module.exports = { liveTemplate, liveContainer, liveJobContainer, containerEnv, planEnv, escapeValue };
