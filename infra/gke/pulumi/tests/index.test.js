"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const { loadStack } = require("./helpers");

test("the network is a new custom VPC, not the data network", async () => {
    const { byName } = await loadStack();
    const network = byName("gke-network").inputs;
    assert.equal(network.name, "antagonist-gke");
    assert.notEqual(network.name, "antagonist-data-2");
    assert.equal(network.autoCreateSubnetworks, false);
});

test("the subnet has node, pod and Service ranges that miss the data subnet", async () => {
    const { byName } = await loadStack();
    const subnet = byName("gke-subnet").inputs;
    assert.equal(subnet.name, "antagonist-gke-us-central1");
    assert.equal(subnet.ipCidrRange, "10.30.0.0/24");
    assert.equal(subnet.privateIpGoogleAccess, true);
    assert.deepEqual(subnet.secondaryIpRanges, [
        { rangeName: "pods", ipCidrRange: "10.30.16.0/20" },
        { rangeName: "services", ipCidrRange: "10.30.8.0/24" },
    ]);
    for (const range of [subnet.ipCidrRange, ...subnet.secondaryIpRanges.map((r) => r.ipCidrRange)]) {
        assert.ok(!range.startsWith("10.20."), `${range} overlaps the data network`);
    }
});

test("Cloud NAT is attached to the GKE router only", async () => {
    const { byName, byType } = await loadStack();
    assert.equal(byType("gcp:compute/routerNat:RouterNat").length, 1);
    const nat = byName("gke-nat").inputs;
    assert.equal(nat.router, "antagonist-gke-router");
    assert.equal(nat.sourceSubnetworkIpRangesToNat, "ALL_SUBNETWORKS_ALL_IP_RANGES");
    assert.equal(byName("gke-router").inputs.network, "gke-network-id");
});

test("only the GKE API is declared, and a destroy never disables it", async () => {
    const { byType } = await loadStack();
    const services = byType("gcp:projects/service:Service").map((r) => r.inputs);
    assert.deepEqual(services.map((s) => s.service), ["container.googleapis.com"]);
    assert.equal(services[0].disableOnDestroy, false);
    assert.equal(services[0].disableDependentServices, false);
});

test("every grant is an added member, to the new node account", async () => {
    const { registrations, byType } = await loadStack();
    const authoritative = registrations.filter((r) => /Iam(Policy|Binding)|IAM(Policy|Binding)/.test(r.type));
    assert.deepEqual(authoritative.map((r) => r.type), [], "no IamPolicy or IamBinding resources");

    const nodeMember = "serviceAccount:antagonist-gke-nodes@test-project.iam.gserviceaccount.com";
    const projectGrants = byType("gcp:projects/iAMMember:IAMMember").map((r) => r.inputs);
    assert.deepEqual(projectGrants.map((g) => [g.role, g.member]), [["roles/container.defaultNodeServiceAccount", nodeMember]]);

    const repoGrants = byType("gcp:artifactregistry/repositoryIamMember:RepositoryIamMember").map((r) => r.inputs);
    assert.deepEqual(repoGrants.map((g) => g.repository).sort(), ["antagonist", "antagonist-data", "antagonist-ere", "dockerhub"]);
    for (const grant of repoGrants) {
        assert.equal(grant.role, "roles/artifactregistry.reader");
        assert.equal(grant.member, nodeMember);
        assert.equal(grant.location, "us-central1");
    }
});

test("no existing production resource is referenced or created", async () => {
    const { registrations } = await loadStack();
    const created = registrations.map((r) => `${r.type} ${r.inputs.name || r.inputs.accountId || ""}`);
    for (const line of created) {
        assert.ok(!/antagonist-data-2|cloudrunv2|antagonist-api-run|antagonist-rag-run|antagonist-ere-run|secretmanager/.test(line), line);
    }
    assert.equal(registrations.filter((r) => r.type === "pulumi:pulumi:StackReference").length, 0);
});

test("the cluster is a private-node regional Autopilot cluster on the new VPC", async () => {
    const { byName } = await loadStack();
    const cluster = byName("autopilot").inputs;
    assert.equal(cluster.name, "antagonist-gke");
    assert.equal(cluster.location, "us-central1");
    assert.equal(cluster.enableAutopilot, true);
    assert.equal(cluster.network, "gke-network-id");
    assert.equal(cluster.subnetwork, "gke-subnet-id");
    assert.deepEqual(cluster.ipAllocationPolicy, { clusterSecondaryRangeName: "pods", servicesSecondaryRangeName: "services" });
    assert.deepEqual(cluster.privateClusterConfig, { enablePrivateNodes: true, enablePrivateEndpoint: false });
    assert.equal(cluster.workloadIdentityConfig.workloadPool, "test-project.svc.id.goog");
    assert.equal(cluster.releaseChannel.channel, "REGULAR");
    assert.equal(cluster.deletionProtection, false);
    assert.equal(
        cluster.clusterAutoscaling.autoProvisioningDefaults.serviceAccount,
        "antagonist-gke-nodes@test-project.iam.gserviceaccount.com",
    );
});

test("upgrades are limited to weekend-night windows of six hours", async () => {
    const { byName } = await loadStack();
    const window = byName("autopilot").inputs.maintenancePolicy.recurringWindow;
    assert.equal(window.recurrence, "FREQ=WEEKLY;BYDAY=SA,SU");
    assert.equal((Date.parse(window.endTime) - Date.parse(window.startTime)) / 36e5, 6);
});

test("the namespace is created through a token kubeconfig that stays secret", async () => {
    const { byName, outputs } = await loadStack();
    assert.equal(byName("antagonist").inputs.metadata.name, "antagonist");
    const provider = byName("gke");
    assert.equal(provider.type, "pulumi:providers:kubernetes");
    assert.equal(provider.inputs.deleteUnreachable, "true");
    // The exported kubeconfig carries no token: it calls the auth plugin.
    assert.match(outputs.kubeconfig, /command: gke-gcloud-auth-plugin/);
    assert.doesNotMatch(outputs.kubeconfig, /token/);
    assert.equal(outputs.namespace, "antagonist");
    assert.equal(
        outputs.credentialsCommand,
        "gcloud container clusters get-credentials antagonist-gke --region us-central1 --project test-project",
    );
});

test("names and ranges come from config", async () => {
    const { byName } = await loadStack({
        "gcp:project": "test-project",
        "antagonist-gke:clusterName": "other",
        "antagonist-gke:networkName": "other-net",
        "antagonist-gke:nodeCidr": "10.40.0.0/24",
    });
    assert.equal(byName("autopilot").inputs.name, "other");
    assert.equal(byName("gke-network").inputs.name, "other-net");
    assert.equal(byName("gke-subnet").inputs.ipCidrRange, "10.40.0.0/24");
});
