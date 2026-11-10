"use strict";

// The private network for the data layer. Chroma has no authentication of its
// own, so this firewall is its only access boundary: the VM has no external IP
// and accepts the Chroma port only from workloads carrying the client tag.

const gcp = require("@pulumi/gcp");

function createNetwork({ project, region, apis, settings }) {
    // ---- VPC and subnet ----------------------------------------------------------
    // Custom mode: one subnet we control, no auto-created regional subnets.
    const network = new gcp.compute.Network(
        "data-network",
        {
            project,
            name: settings.networkName,
            autoCreateSubnetworks: false,
            description: "The Antagonist data layer (private Chroma)",
        },
        { dependsOn: apis },
    );

    // The Chroma VM has no external IP and pulls its image from Artifact
    // Registry over Private Google Access. Cloud Run Direct VPC egress (the
    // ingest job and the API) takes its addresses from this same subnet.
    const subnetwork = new gcp.compute.Subnetwork("data-subnet", {
        project,
        name: `${settings.networkName}-${region}`,
        region,
        network: network.id,
        ipCidrRange: settings.subnetCidr,
        privateIpGoogleAccess: true,
    });

    // ---- Firewall ------------------------------------------------------------------
    // Cloud Run Direct VPC egress supports network tags, and the tag is what
    // these rules match: a workload reaches Chroma only if it carries
    // `chromaClientTag`. A custom VPC already denies all other ingress through
    // its implied rule (priority 65535), so no explicit deny rule is added; one
    // would only override allow rules with an even lower priority, and none exist.
    new gcp.compute.Firewall("chroma-ingress", {
        project,
        name: `${settings.networkName}-allow-chroma`,
        network: network.id,
        description: "Chroma port from tagged Cloud Run workloads only",
        direction: "INGRESS",
        priority: 1000,
        allows: [{ protocol: "tcp", ports: [String(settings.chromaPort)] }],
        sourceTags: [settings.chromaClientTag],
        targetTags: [settings.chromaTag],
        // Logs every allowed connection, so access can be audited.
        logConfig: { metadata: "INCLUDE_ALL_METADATA" },
    });

    // SSH only through IAP's TCP forwarding range, for debugging; off by default.
    if (settings.allowIapSsh) {
        new gcp.compute.Firewall("chroma-iap-ssh", {
            project,
            name: `${settings.networkName}-allow-iap-ssh`,
            network: network.id,
            description: "SSH to the Chroma VM through IAP TCP forwarding",
            direction: "INGRESS",
            priority: 1000,
            allows: [{ protocol: "tcp", ports: ["22"] }],
            sourceRanges: ["35.235.240.0/20"],
            targetTags: [settings.chromaTag],
        });
    }

    return {
        network,
        subnetwork,
        chromaTag: settings.chromaTag,
        chromaClientTag: settings.chromaClientTag,
        chromaPort: settings.chromaPort,
    };
}

module.exports = { createNetwork };
