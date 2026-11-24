"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const { loadStack } = require("./helpers");

test("firewall admits only the client tag to the Chroma port on the Chroma tag", async () => {
    const { byName, byType } = await loadStack();
    const fw = byName("chroma-ingress").inputs;
    assert.equal(fw.direction, "INGRESS");
    assert.deepEqual(fw.sourceTags, ["chroma-client"]);
    assert.deepEqual(fw.targetTags, ["chroma-server"]);
    assert.deepEqual(fw.allows, [{ protocol: "tcp", ports: ["8000"] }]);
    assert.equal(fw.sourceRanges, undefined, "no CIDR sources");
    assert.equal(fw.logConfig.metadata, "INCLUDE_ALL_METADATA");
    // IAP SSH is off by default, so the ingress rule is the only firewall.
    assert.equal(byType("gcp:compute/firewall:Firewall").length, 1);
});

test("VPC is custom mode with a private-access subnet", async () => {
    const { byName } = await loadStack();
    assert.equal(byName("data-network").inputs.autoCreateSubnetworks, false);
    const subnet = byName("data-subnet").inputs;
    assert.equal(subnet.privateIpGoogleAccess, true);
    assert.equal(subnet.ipCidrRange, "10.20.0.0/24");
    assert.equal(subnet.name, "antagonist-data-us-central1");
});
