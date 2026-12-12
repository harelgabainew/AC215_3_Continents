"use strict";

// New Google service accounts for the GKE copy, each bound through Workload
// Identity to one Kubernetes service account. The production runtime accounts
// get no new bindings.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const k8s = require("@pulumi/kubernetes");

function googleAccount(project, name, accountId, displayName) {
    const account = new gcp.serviceaccount.Account(`${name}-account`, {
        project,
        accountId,
        displayName,
        description: "The Antagonist GKE copy; added by infra/gke-apps/pulumi",
    });
    return { account, member: pulumi.interpolate`serviceAccount:${account.email}` };
}

// A Google account a pod runs as: the Google account, the Kubernetes account
// annotated with it, and the Workload Identity binding between them.
function workloadIdentity({ project, namespace, provider, name, accountId, displayName }) {
    const google = googleAccount(project, name, accountId, displayName);
    const binding = new gcp.serviceaccount.IAMMember(`${name}-workload-identity`, {
        serviceAccountId: google.account.name,
        role: "roles/iam.workloadIdentityUser",
        member: pulumi.interpolate`serviceAccount:${project}.svc.id.goog[${namespace}/${name}]`,
    });
    const kubernetes = new k8s.core.v1.ServiceAccount(
        name,
        {
            metadata: {
                name,
                namespace,
                annotations: { "iam.gke.io/gcp-service-account": google.account.email },
            },
        },
        { provider },
    );
    return { ...google, binding, kubernetes };
}

module.exports = { googleAccount, workloadIdentity };
