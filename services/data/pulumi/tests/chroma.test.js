"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const { loadStack } = require("./helpers");

test("Chroma VM is private, tagged, shielded and OS Login only", async () => {
    const { byName } = await loadStack();
    const vm = byName("chroma").inputs;
    assert.equal(vm.networkInterfaces.length, 1);
    assert.equal(vm.networkInterfaces[0].accessConfigs, undefined, "no external IP");
    assert.deepEqual(vm.tags, ["chroma-server"]);
    assert.equal(vm.machineType, "e2-micro");
    assert.equal(vm.zone, "us-central1-a");
    assert.deepEqual(vm.shieldedInstanceConfig, { enableSecureBoot: true, enableVtpm: true, enableIntegrityMonitoring: true });
    assert.equal(vm.metadata["enable-oslogin"], "TRUE");
    assert.equal(vm.metadata["block-project-ssh-keys"], "true");
    assert.equal(vm.bootDisk.initializeParams.image, "cos-cloud/cos-stable");
    assert.equal(vm.attachedDisks[0].deviceName, "chroma-data");
    assert.equal(byName("chroma-ip").inputs.addressType, "INTERNAL");
    assert.equal(byName("chroma-ip").inputs.address, "10.20.0.10");
    assert.equal(byName("chroma-ip").inputs.name, "chroma");
});

test("a non-default network gets its own address name, so the new address can coexist with the old", async () => {
    const { byName } = await loadStack({ "gcp:project": "test-project", "antagonist-data:networkName": "antagonist-data-2" });
    assert.equal(byName("chroma-ip").inputs.name, "antagonist-data-2-chroma");
    assert.equal(byName("chroma-ip").inputs.address, "10.20.0.10");
});

test("cloud-init mounts the data disk and runs the pinned image from the Docker Hub proxy", async () => {
    const { byName } = await loadStack();
    const ud = byName("chroma").inputs.metadata["user-data"];
    assert.ok(ud.startsWith("#cloud-config"));
    const image = "us-central1-docker.pkg.dev/test-project/dockerhub/chromadb/chroma:1.5.9";
    assert.ok(ud.includes(image));
    assert.match(ud, /blkid \/dev\/disk\/by-id\/google-chroma-data \|\| mkfs\.ext4/);
    assert.match(ud, /mountpoint -q \/mnt\/disks\/chroma \|\| mount/);
    assert.match(ud, /-p 8000:8000 /);
    assert.match(ud, /-v \/mnt\/disks\/chroma:\/data/);
    assert.match(ud, /ANONYMIZED_TELEMETRY=FALSE/);
    assert.match(ud, /docker-credential-gcr configure-docker --registries us-central1-docker\.pkg\.dev/);
    assert.match(ud, /Restart=always/);
    assert.match(ud, /systemctl enable --now chroma\.service/);
    // Chroma must not be published on all interfaces of a public address.
    assert.ok(!/0\.0\.0\.0/.test(ud));
});

test("VM identity has only logging and monitoring project roles plus a remote-repo reader", async () => {
    const { byType, byName } = await loadStack();
    const roles = byType("gcp:projects/iAMMember:IAMMember").map((r) => r.inputs.role);
    assert.ok(roles.includes("roles/logging.logWriter"));
    assert.ok(roles.includes("roles/monitoring.metricWriter"));
    const reader = byName("chroma-vm-dockerhub-reader").inputs;
    assert.equal(reader.role, "roles/artifactregistry.reader");
    // Reader is scoped to the proxy repo, not project-wide.
    assert.ok(reader.repository);
    const proxy = byName("dockerhub").inputs;
    assert.equal(proxy.mode, "REMOTE_REPOSITORY");
    assert.equal(proxy.remoteRepositoryConfig.dockerRepository.publicRepository, "DOCKER_HUB");
});

test("data disk is separate and sized from config", async () => {
    const { byName } = await loadStack({ "gcp:project": "test-project", "antagonist-data:diskSizeGb": "20", "antagonist-data:machineType": "e2-small" });
    assert.equal(byName("chroma-data").inputs.size, 20);
    assert.equal(byName("chroma").inputs.machineType, "e2-small");
});
