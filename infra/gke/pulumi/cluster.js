"use strict";

// The Autopilot cluster, the node service account, and the `antagonist`
// namespace. Google manages the nodes; the free tier's monthly credit covers one
// Autopilot cluster's management fee per billing account.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const k8s = require("@pulumi/kubernetes");

function createNodeAccount({ project, region, apis, settings }) {
    // Nodes pull images and write logs and metrics as this account, not as the
    // Compute Engine default account.
    const account = new gcp.serviceaccount.Account(
        "gke-nodes",
        {
            project,
            accountId: settings.nodeAccountId,
            displayName: "The Antagonist GKE nodes",
            description: "Node account for the GKE Autopilot cluster; image pulls, logs and metrics only",
        },
        { dependsOn: apis },
    );
    const member = pulumi.interpolate`serviceAccount:${account.email}`;

    // Added members only (never IamPolicy or IamBinding), so no existing grant
    // on the project or the repositories changes.
    const grants = [
        new gcp.projects.IAMMember("gke-nodes-default-role", {
            project,
            role: "roles/container.defaultNodeServiceAccount",
            member,
        }),
        ...settings.readRepositories.map(
            (repository) =>
                new gcp.artifactregistry.RepositoryIamMember(`gke-nodes-read-${repository}`, {
                    project,
                    location: region,
                    repository,
                    role: "roles/artifactregistry.reader",
                    member,
                }),
        ),
    ];
    return { account, grants };
}

function createCluster({ project, region, apis, network, nodes, settings }) {
    const cluster = new gcp.container.Cluster(
        "autopilot",
        {
            project,
            name: settings.clusterName,
            location: region,
            enableAutopilot: true,
            network: network.network.id,
            subnetwork: network.subnetwork.id,
            ipAllocationPolicy: {
                clusterSecondaryRangeName: settings.network.podRangeName,
                servicesSecondaryRangeName: settings.network.serviceRangeName,
            },
            // Nodes get no external IPs and reach the internet through Cloud NAT.
            // The control plane keeps its public endpoint, which needs Google
            // credentials, so a laptop and GitHub Actions can reach it.
            privateClusterConfig: { enablePrivateNodes: true, enablePrivateEndpoint: false },
            workloadIdentityConfig: { workloadPool: `${project}.svc.id.goog` },
            releaseChannel: { channel: settings.releaseChannel },
            // Upgrades only on weekend nights in US time: Saturday and Sunday,
            // 06:00 to 12:00 UTC. Only the time of day and length are used.
            maintenancePolicy: {
                recurringWindow: {
                    startTime: "2026-12-12T06:00:00Z",
                    endTime: "2026-12-12T12:00:00Z",
                    recurrence: "FREQ=WEEKLY;BYDAY=SA,SU",
                },
            },
            clusterAutoscaling: {
                autoProvisioningDefaults: {
                    serviceAccount: nodes.account.email,
                    oauthScopes: ["https://www.googleapis.com/auth/cloud-platform"],
                },
            },
            // A learning cluster: `pulumi destroy` must be able to remove it.
            deletionProtection: false,
        },
        { dependsOn: [...apis, network.nat, ...nodes.grants] },
    );
    return cluster;
}

// Kubeconfig for the Pulumi Kubernetes provider: a short-lived access token of
// whoever runs Pulumi, fetched fresh on every run, so no auth plugin is needed
// in CI. It is a secret and never exported.
function providerKubeconfig(cluster) {
    const token = gcp.organizations.getClientConfigOutput().accessToken;
    return pulumi.secret(
        pulumi.interpolate`apiVersion: v1
kind: Config
clusters:
- name: gke
  cluster:
    server: https://${cluster.endpoint}
    certificate-authority-data: ${cluster.masterAuth.clusterCaCertificate}
contexts:
- name: gke
  context:
    cluster: gke
    user: gke
current-context: gke
users:
- name: gke
  user:
    token: ${token}
`,
    );
}

// Kubeconfig for people and kubectl: no credentials, it calls
// gke-gcloud-auth-plugin, the same as `gcloud container clusters get-credentials`.
function userKubeconfig(cluster) {
    return pulumi.interpolate`apiVersion: v1
kind: Config
clusters:
- name: ${cluster.name}
  cluster:
    server: https://${cluster.endpoint}
    certificate-authority-data: ${cluster.masterAuth.clusterCaCertificate}
contexts:
- name: ${cluster.name}
  context:
    cluster: ${cluster.name}
    user: ${cluster.name}
current-context: ${cluster.name}
users:
- name: ${cluster.name}
  user:
    exec:
      apiVersion: client.authentication.k8s.io/v1beta1
      command: gke-gcloud-auth-plugin
      provideClusterInfo: true
      installHint: Install with "gcloud components install gke-gcloud-auth-plugin".
`;
}

function createNamespace({ cluster, settings }) {
    const provider = new k8s.Provider("gke", {
        kubeconfig: providerKubeconfig(cluster),
        // If the cluster is already gone, destroy drops its objects from state
        // instead of failing.
        deleteUnreachable: true,
    });
    const namespace = new k8s.core.v1.Namespace(
        "antagonist",
        {
            metadata: {
                name: settings.namespace,
                labels: { "app.kubernetes.io/part-of": "the-antagonist" },
            },
        },
        { provider },
    );
    return { provider, namespace };
}

module.exports = { createNodeAccount, createCluster, createNamespace, userKubeconfig };
