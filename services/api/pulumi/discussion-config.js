"use strict";

// Pure validation: safe to run without cloud credentials, including in CI.
function integer(config, key, fallback, minimum, maximum) {
    const value = config.getNumber(key) ?? fallback;
    if (!Number.isInteger(value) || value < minimum || value > maximum) {
        throw new Error(`${key} must be an integer between ${minimum} and ${maximum}.`);
    }
    return value;
}

function imageDigest(value) {
    if (value && (value.includes("://") || !/^[a-z0-9][a-z0-9./:_-]*@sha256:[a-f0-9]{64}$/.test(value))) {
        throw new Error("imageDigest must be a full registry image reference pinned by sha256 digest.");
    }
    return value;
}

function readDiscussionSettings(config, { authStackName, serviceName }) {
    const provision = config.getBoolean("discussionInfrastructure") ?? false;
    const enabled = config.getBoolean("discussionEnabled") ?? false;
    const synthesis = config.getBoolean("discussionSynthesisEnabled") ?? false;
    const preparation = config.getBoolean("discussionPreparationEnabled") ?? false;
    const claimPreparation = config.getBoolean("claimPreparationEnabled") ?? false;
    const caseReports = config.getBoolean("phase5ReportsEnabled") ?? false;
    const claimAssessment = config.getBoolean("claimAssessmentEnabled") ?? false;
    if ((enabled || synthesis || preparation || claimPreparation || caseReports || claimAssessment) && !provision) throw new Error("Discussion flags require discussionInfrastructure=true.");
    if (caseReports && (!enabled || !synthesis)) throw new Error("Case reports require enabled Discussion synthesis.");
    if (claimAssessment && !claimPreparation) throw new Error("Claim assessment requires claimPreparationEnabled.");
    if (!provision) return { provision: false, enabled: false, synthesis: false };
    if (!authStackName) throw new Error("Hosted Discussion requires authStack; development identities are local only.");
    if (preparation && !enabled) throw new Error("Discussion preparation requires discussionEnabled.");
    // Standby: users are served by another copy (infra/gke-apps), so no jobs reach
    // this one and its reconciler may pause. Unpause it before users return.
    const standby = config.getBoolean("discussionStandby") ?? false;
    if ((preparation || claimPreparation) && (!(config.getBoolean("discussionDispatchEnabled") ?? false) || ((config.getBoolean("discussionReconcilerPaused") ?? true) && !standby))) {
        throw new Error("Preparation requires enabled dispatch and an unpaused reconciler.");
    }
    const prefix = config.get("discussionName") || `${serviceName}-discussion`;
    if (!/^[a-z][a-z0-9-]{2,37}$/.test(prefix)) throw new Error("discussionName must be 3-38 lowercase letters, digits or hyphens.");
    const database = config.get("discussionDatabase") || `${prefix}-jobs`;
    if (!/^[a-z][a-z0-9-]{2,61}[a-z0-9]$/.test(database)) {
        throw new Error("discussionDatabase must be a named database (4-63 lowercase letters, digits or hyphens), never (default).");
    }
    const provider = config.get("discussionGenerationProvider") || "disabled";
    const baseUrl = config.get("discussionGenerationBaseUrl") || "";
    const model = config.get("discussionGenerationModel") || "";
    if (!["disabled", "openai_compatible", "vertex"].includes(provider)) throw new Error("Cloud generation supports disabled, vertex or openai_compatible; Ollama is local only.");
    if (synthesis || preparation || claimPreparation) {
        if (provider === "disabled" || !model) throw new Error("Synthesis requires a configured hosted provider and model.");
    }
    if ((synthesis || preparation || claimPreparation) && provider === "openai_compatible") {
        let url;
        try { url = new URL(baseUrl); } catch { throw new Error("discussionGenerationBaseUrl must be an HTTPS URL."); }
        if (url.protocol !== "https:" || url.username || url.password || url.search || url.hash) {
            throw new Error("discussionGenerationBaseUrl must be HTTPS without credentials, query or fragment.");
        }
    }
    const alertsEnabled = config.getBoolean("discussionAlertsEnabled") ?? false;
    const notificationChannels = config.getObject("discussionNotificationChannels") ?? [];
    if (!Array.isArray(notificationChannels) || notificationChannels.some((value) =>
        typeof value !== "string" || !/^projects\/[a-z0-9-]+\/notificationChannels\/[0-9]+$/.test(value))) {
        throw new Error("discussionNotificationChannels must be a JSON array of existing Google Monitoring channel resource names.");
    }
    if (alertsEnabled && notificationChannels.length === 0) throw new Error("Enabled discussion alerts require an existing notification channel.");
    return {
        provision, enabled, synthesis, preparation, claimPreparation, caseReports, claimAssessment, prefix, database, provider, baseUrl, model,
        preparationGenerationCalls: integer(config, "discussionPreparationGenerationCalls", 8, 1, 40),
        alertsEnabled, notificationChannels,
        vertexProject: config.get("discussionVertexProject"),
        vertexLocation: config.get("discussionVertexLocation") || "global",
        collection: "discussion_jobs",
        maxInstances: integer(config, "discussionMaxInstances", 2, 1, 10),
        stageSeconds: integer(config, "discussionStageSeconds", 900, (preparation || claimPreparation) ? 360 : 30, 900),
        retentionSeconds: integer(config, "discussionRetentionSeconds", 604800, 3600, 2592000),
        maxActiveJobs: integer(config, "discussionMaxActiveJobs", 2, 1, 20),
        maxDailyJobs: integer(config, "discussionMaxDailyJobs", 20, 1, 1000),
        maxAttempts: integer(config, "discussionMaxAttempts", 2, 1, 3),
        jobSeconds: integer(config, "discussionJobSeconds", 7200, 900, 14400),
        leaseSeconds: integer(config, "discussionLeaseSeconds", 120, 60, 300),
        dispatchEnabled: config.getBoolean("discussionDispatchEnabled") ?? false,
        generationSeconds: integer(config, "discussionGenerationSeconds", 240, 10, 600),
        maxOutputTokens: integer(config, "discussionMaxOutputTokens", 4096, 128, 8192),
        contextTokens: integer(config, "discussionContextTokens", 131072, 8192, 131072),
        reconcilerPaused: config.getBoolean("discussionReconcilerPaused") ?? true,
        cpu: config.get("discussionCpu") || "1",
        memory: config.get("discussionMemory") || "1Gi",
    };
}

module.exports = { readDiscussionSettings, imageDigest };
