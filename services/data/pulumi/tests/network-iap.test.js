"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const { loadStack } = require("./helpers");

test("allowIapSsh adds an IAP-range SSH rule limited to the Chroma tag", async () => {
    const { byName, byType } = await loadStack({
        "gcp:project": "test-project",
        "antagonist-data:allowIapSsh": "true",
        "antagonist-data:chromaClientTag": "custom-client",
    });
    const ssh = byName("chroma-iap-ssh").inputs;
    assert.deepEqual(ssh.sourceRanges, ["35.235.240.0/20"]);
    assert.deepEqual(ssh.targetTags, ["chroma-server"]);
    assert.deepEqual(ssh.allows, [{ protocol: "tcp", ports: ["22"] }]);
    assert.equal(byType("gcp:compute/firewall:Firewall").length, 2);
    // Custom client tag flows into the Chroma rule.
    assert.deepEqual(byName("chroma-ingress").inputs.sourceTags, ["custom-client"]);
});
