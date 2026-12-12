"use strict";

// Phase 1 of the GKE side-by-side copy: the foundation only.
//   - network.js: a new VPC with its own subnet, Cloud Router and Cloud NAT.
//   - cluster.js: the node service account, the Autopilot cluster and the
//     `antagonist` namespace.
// Isolation from production: this stack creates only new resources. It reads no
// other stack, declares only container.googleapis.com (never disabled on
// destroy), and grants only added IAM members. The Cloud Run path, its network
// and its accounts are untouched.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const { createNetwork } = require("./network");
const { createNodeAccount, createCluster, createNamespace, userKubeconfig } = require("./cluster");

const gcpConfig = new pulumi.Config("gcp");
const project = gcpConfig.require("project");
const region = gcpConfig.get("region") || "us-central1";

const config = new pulumi.Config();

const settings = {
    clusterName: config.get("clusterName") || "antagonist-gke",
    namespace: config.get("namespace") || "antagonist",
    releaseChannel: config.get("releaseChannel") || "REGULAR",
    nodeAccountId: config.get("nodeAccountId") || "antagonist-gke-nodes",
    // The repositories the GKE copy pulls from: api (antagonist), rag and ingest
    // (antagonist-data), ere (antagonist-ere) and Chroma (the dockerhub remote).
    readRepositories: config.getObject("readRepositories") || ["antagonist", "antagonist-data", "antagonist-ere", "dockerhub"],
    network: {
        networkName: config.get("networkName") || "antagonist-gke",
        nodeCidr: config.get("nodeCidr") || "10.30.0.0/24",
        serviceRangeName: "services",
        serviceCidr: config.get("serviceCidr") || "10.30.8.0/24",
        podRangeName: "pods",
        podCidr: config.get("podCidr") || "10.30.16.0/20",
    },
};

// ---- Required Google API -----------------------------------------------------
// Only the GKE API. compute, iam and artifactregistry are already enabled by
// the production stacks and are deliberately not declared here, so this stack
// can never disable them. disableOnDestroy: false keeps GKE's API on after a
// teardown, which costs nothing.
const apis = [
    new gcp.projects.Service("container", {
        project,
        service: "container.googleapis.com",
        disableOnDestroy: false,
        disableDependentServices: false,
    }),
];

const network = createNetwork({ project, region, apis, settings: settings.network });
const nodes = createNodeAccount({ project, region, apis, settings });
const cluster = createCluster({ project, region, apis, network, nodes, settings });
const { namespace } = createNamespace({ cluster, settings });

exports.project = project;
exports.region = region;
exports.network = network.network.name;
exports.subnetwork = network.subnetwork.name;
exports.clusterName = cluster.name;
exports.clusterLocation = cluster.location;
exports.clusterEndpoint = cluster.endpoint;
exports.clusterCaCertificate = cluster.masterAuth.clusterCaCertificate;
exports.workloadPool = `${project}.svc.id.goog`;
exports.nodeServiceAccount = nodes.account.email;
exports.namespace = namespace.metadata.name;
exports.kubeconfig = userKubeconfig(cluster);
exports.credentialsCommand = pulumi.interpolate`gcloud container clusters get-credentials ${cluster.name} --region ${cluster.location} --project ${project}`;
