"use strict";

// The Chroma server on a small Compute Engine VM. Container-Optimized OS runs
// the same image as compose.yaml under systemd; the VM has no external IP, and
// the network.js firewall admits only tagged Cloud Run workloads.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");

// Device name of the data disk; the guest sees /dev/disk/by-id/google-<name>.
const DATA_DEVICE = "chroma-data";
const DATA_MOUNT = "/mnt/disks/chroma";
// Chroma's port inside the container (the image default).
const CONTAINER_PORT = 8000;

// cloud-init for Container-Optimized OS. Its root filesystem is read-only
// except /etc, /var, /home and /mnt/stateful_partition; /mnt/disks is writable.
// bootcmd runs on every boot: format the data disk only if it has no
// filesystem yet, then mount it. The unit stores Docker's registry credentials
// under /var because the default HOME is not writable.
function cloudInit({ registryServer, imageRef, hostPort }) {
    const unit = [
        "[Unit]",
        "Description=Chroma vector database",
        "Wants=gcr-online.target docker.service network-online.target",
        "After=gcr-online.target docker.service network-online.target",
        "",
        "[Service]",
        "Environment=HOME=/var/lib/chroma-docker",
        "ExecStartPre=/bin/mkdir -p /var/lib/chroma-docker",
        `ExecStartPre=/usr/bin/docker-credential-gcr configure-docker --registries ${registryServer}`,
        "ExecStartPre=-/usr/bin/docker rm -f chroma",
        `ExecStart=/usr/bin/docker run --rm --name chroma -p ${hostPort}:${CONTAINER_PORT} ` +
            `-e ANONYMIZED_TELEMETRY=FALSE -v ${DATA_MOUNT}:/data --log-driver=gcplogs ${imageRef}`,
        "ExecStop=/usr/bin/docker stop chroma",
        "Restart=always",
        "RestartSec=5",
        "",
        "[Install]",
        "WantedBy=multi-user.target",
    ];
    const device = `/dev/disk/by-id/google-${DATA_DEVICE}`;
    return [
        "#cloud-config",
        "",
        "bootcmd:",
        `  - 'mkdir -p ${DATA_MOUNT}'`,
        `  - 'blkid ${device} || mkfs.ext4 -m 0 -E lazy_itable_init=0,lazy_journal_init=0,discard ${device}'`,
        `  - 'mountpoint -q ${DATA_MOUNT} || mount -o discard,defaults ${device} ${DATA_MOUNT}'`,
        "",
        "write_files:",
        "  - path: /etc/systemd/system/chroma.service",
        "    permissions: '0644'",
        "    owner: root",
        "    content: |",
        // Blank lines inside a literal block are kept; indent the rest.
        ...unit.map((line) => (line ? `      ${line}` : "")),
        "",
        "runcmd:",
        "  - systemctl daemon-reload",
        "  - systemctl enable --now chroma.service",
        "",
    ].join("\n");
}

function createChroma({ project, region, apis, network, registryServer, settings }) {
    // ---- Image source --------------------------------------------------------------
    // A remote repository proxies Docker Hub through Google, so the VM pulls over
    // Private Google Access without Cloud NAT. Official images would need a
    // `library/` prefix; chromadb/chroma is a user repository, so its path is
    // used as-is. The tag matches compose.yaml's chroma service and must stay in
    // step with chromadb in services/rag_api/pyproject.toml.
    const dockerHub = new gcp.artifactregistry.Repository(
        "dockerhub",
        {
            project,
            location: region,
            repositoryId: "dockerhub",
            format: "DOCKER",
            mode: "REMOTE_REPOSITORY",
            description: "Docker Hub pull-through cache for the Chroma VM",
            remoteRepositoryConfig: {
                description: "Docker Hub",
                dockerRepository: { publicRepository: "DOCKER_HUB" },
            },
        },
        { dependsOn: apis },
    );
    const imageRef = `${registryServer}/${project}/dockerhub/${settings.chromaImage}`;

    // ---- Runtime identity ------------------------------------------------------------
    // Writes container logs and VM metrics; reads only the Docker Hub proxy.
    const account = new gcp.serviceaccount.Account("chroma-vm", {
        project,
        accountId: "chroma-vm",
        displayName: "The Antagonist Chroma VM",
    });
    const member = pulumi.interpolate`serviceAccount:${account.email}`;

    // Non-authoritative grants, so other project bindings are left alone.
    const grants = ["roles/logging.logWriter", "roles/monitoring.metricWriter"].map(
        (role) =>
            new gcp.projects.IAMMember(`chroma-vm-${role.split("/")[1]}`, {
                project,
                role,
                member,
            }),
    );
    grants.push(
        new gcp.artifactregistry.RepositoryIamMember("chroma-vm-dockerhub-reader", {
            project,
            location: region,
            repository: dockerHub.name,
            role: "roles/artifactregistry.reader",
            member,
        }),
    );

    // ---- Address and data disk -------------------------------------------------------
    // A reserved internal address keeps CHROMA_URL stable across VM replacement.
    const address = new gcp.compute.Address("chroma-ip", {
        project,
        name: settings.addressName,
        region,
        addressType: "INTERNAL",
        subnetwork: network.subnetwork.id,
        address: settings.internalIp,
        description: "Chroma VM internal address (CHROMA_URL)",
    });
    const url = pulumi.interpolate`http://${address.address}:${network.chromaPort}`;

    // A separate disk keeps the index across VM replacement. It is not protected:
    // the ingest job can rebuild the index from scratch.
    const disk = new gcp.compute.Disk(
        "chroma-data",
        {
            project,
            name: "chroma-data",
            zone: settings.zone,
            type: settings.diskType,
            size: settings.diskSizeGb,
        },
        { dependsOn: apis },
    );

    // ---- VM ------------------------------------------------------------------------------
    // cloud-init reads user-data only at boot, so a metadata change replaces the
    // VM rather than updating it in place. The data disk and the static IP can
    // attach to only one VM, so the old one is deleted first.
    const instance = new gcp.compute.Instance(
        "chroma",
        {
            project,
            name: "chroma",
            zone: settings.zone,
            machineType: settings.machineType,
            bootDisk: {
                initializeParams: { image: "cos-cloud/cos-stable", size: 10, type: settings.diskType },
            },
            attachedDisks: [{ source: disk.selfLink, deviceName: DATA_DEVICE }],
            // No accessConfigs: no external IP.
            networkInterfaces: [{ subnetwork: network.subnetwork.id, networkIp: address.address }],
            // Firewall target; see network.js.
            tags: [network.chromaTag],
            shieldedInstanceConfig: {
                enableSecureBoot: true,
                enableVtpm: true,
                enableIntegrityMonitoring: true,
            },
            serviceAccount: { email: account.email, scopes: ["cloud-platform"] },
            metadata: {
                "user-data": cloudInit({ registryServer, imageRef, hostPort: network.chromaPort }),
                "google-logging-enabled": "true",
                "block-project-ssh-keys": "true",
                "enable-oslogin": "TRUE",
            },
            allowStoppingForUpdate: true,
        },
        {
            dependsOn: [...apis, ...grants],
            replaceOnChanges: ["metadata"],
            deleteBeforeReplace: true,
        },
    );

    return { instance, url, imageRef, account, disk, address };
}

module.exports = { createChroma };
