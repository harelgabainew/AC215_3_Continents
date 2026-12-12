"use strict";

// The cluster's own VPC. It is separate from the data stack's network
// (antagonist-data-2) on purpose: nothing here changes the Chroma VM's
// firewall, Cloud Run's Direct VPC egress or that network's routes, and GKE
// pods cannot reach the production Chroma VM at all. Cloud NAT is attached to
// this VPC only, so it gives outbound internet to GKE nodes and pods and to
// nothing else in the project.

const gcp = require("@pulumi/gcp");

function createNetwork({ project, region, apis, settings }) {
    const network = new gcp.compute.Network(
        "gke-network",
        {
            project,
            name: settings.networkName,
            autoCreateSubnetworks: false,
            description: "The Antagonist GKE copy (Autopilot cluster); separate from the Cloud Run data network",
        },
        { dependsOn: apis },
    );

    // Primary range for nodes; named secondary ranges for pods and Services
    // (VPC-native cluster). None overlaps the data network's 10.20.0.0/24.
    const subnetwork = new gcp.compute.Subnetwork("gke-subnet", {
        project,
        name: `${settings.networkName}-${region}`,
        region,
        network: network.id,
        ipCidrRange: settings.nodeCidr,
        privateIpGoogleAccess: true,
        secondaryIpRanges: [
            { rangeName: settings.podRangeName, ipCidrRange: settings.podCidr },
            { rangeName: settings.serviceRangeName, ipCidrRange: settings.serviceCidr },
        ],
    });

    // Private nodes have no external IPs. Pods need the internet for Jev, FRED
    // and the Cloud Run run.app URLs, so NAT covers every range of this VPC.
    const router = new gcp.compute.Router("gke-router", {
        project,
        name: `${settings.networkName}-router`,
        region,
        network: network.id,
    });

    const nat = new gcp.compute.RouterNat("gke-nat", {
        project,
        name: `${settings.networkName}-nat`,
        region,
        router: router.name,
        natIpAllocateOption: "AUTO_ONLY",
        sourceSubnetworkIpRangesToNat: "ALL_SUBNETWORKS_ALL_IP_RANGES",
        logConfig: { enable: true, filter: "ERRORS_ONLY" },
    });

    return { network, subnetwork, router, nat };
}

module.exports = { createNetwork };
