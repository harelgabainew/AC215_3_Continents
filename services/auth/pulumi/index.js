"use strict";

// Firebase Authentication (Identity Platform) for The Antagonist.
//
// The frontend signs users in with Google through the Firebase JS SDK and gets a
// Firebase ID token (a JWT signed by Google, valid for one hour, refreshed by the
// SDK). The API verifies that token on each request:
//   issuer   https://securetoken.google.com/<project>
//   audience <project>
// and then applies accessPolicy to the user's verified Google email.
//
// Public access admits all verified Google accounts; allowlist access admits only
// allowedEmails. This stack owns the policy and publishes it as an output for
// the API stack, so access is changed here with `pulumi config` + `pulumi up`.
//
// Firebase was already added to the project and Identity Platform was already
// enabled outside Pulumi, so the existing config is adopted with a one-time
// `pulumi import` (see README.md). Both are kept on `pulumi destroy`.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");

const gcpConfig = new pulumi.Config("gcp");
const project = gcpConfig.require("project");

const config = new pulumi.Config();
// Web OAuth client from APIs & Services > Credentials (see README.md); Google
// sign-in cannot be configured without one, and it cannot be created by API.
const googleClientId = config.require("googleClientId");
const googleClientSecret = config.requireSecret("googleClientSecret");
// Extra domains that may host the sign-in flow (for example the frontend's).
const extraDomains = config.getObject("authorizedDomains") || [];
const webAppName = config.get("webAppName") || "antagonist-web";

// ---- Allowlist ---------------------------------------------------------------
// Google accounts allowed to use the API. Set with, for example:
//   pulumi config set --path 'allowedEmails[0]' someone@gmail.com
const allowedEmails = (config.getObject("allowedEmails") || []).map((email) => String(email).trim().toLowerCase());
const accessPolicy = config.get("accessPolicy") || "allowlist";
if (!["allowlist", "public"].includes(accessPolicy)) {
    throw new pulumi.RunError("accessPolicy must be allowlist or public");
}
const invalid = allowedEmails.filter((email) => !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email));
if (invalid.length > 0) {
    throw new pulumi.RunError(`allowedEmails has entries that are not email addresses: ${invalid.join(", ")}`);
}
if (accessPolicy === "allowlist" && allowedEmails.length === 0) {
    pulumi.log.warn("allowedEmails is empty: users can sign in, but the API will admit no one.");
}

// ---- Required Google APIs ----------------------------------------------------
const apis = [
    "identitytoolkit.googleapis.com",
    "securetoken.googleapis.com",
    "firebase.googleapis.com",
    // Firebase creates the web app's browser API key through the API Keys API.
    "apikeys.googleapis.com",
].map(
    (service) =>
        new gcp.projects.Service(service.split(".")[0], {
            project,
            service,
            disableOnDestroy: false,
        }),
);

// ---- Identity Platform -------------------------------------------------------
// Google is the only sign-in method. The Firebase domains are required for the
// sign-in redirect handler; localhost is for local development.
const authorizedDomains = [
    `${project}.firebaseapp.com`,
    `${project}.web.app`,
    "localhost",
    ...extraDomains,
];

const authConfig = new gcp.identityplatform.Config(
    "auth",
    {
        project,
        authorizedDomains,
        signIn: {
            allowDuplicateEmails: false,
            email: { enabled: false, passwordRequired: false },
            anonymous: { enabled: false },
            phoneNumber: { enabled: false },
        },
        client: { permissions: { disabledUserSignup: false, disabledUserDeletion: false } },
    },
    // Adopted with `pulumi import`; destroying the stack must not touch the
    // project's existing Identity Platform configuration or its users.
    { dependsOn: apis, retainOnDelete: true },
);

const google = new gcp.identityplatform.DefaultSupportedIdpConfig(
    "google",
    {
        project,
        idpId: "google.com",
        clientId: googleClientId,
        clientSecret: googleClientSecret,
        enabled: true,
    },
    { dependsOn: [authConfig] },
);

// ---- Web app -------------------------------------------------------------------
// Registers the frontend with Firebase. Its config (including the browser API
// key, which identifies the project and is not a secret) goes into the frontend.
const webApp = new gcp.firebase.WebApp(
    "web",
    {
        project,
        displayName: webAppName,
        deletionPolicy: "DELETE",
    },
    { dependsOn: apis },
);
const webConfig = gcp.firebase.getWebAppConfigOutput({ project, webAppId: webApp.appId });

// ---- Outputs -------------------------------------------------------------------
exports.projectId = project;
// What the API checks in each Firebase ID token.
exports.issuer = `https://securetoken.google.com/${project}`;
exports.audience = project;
exports.allowedEmails = allowedEmails;
exports.accessPolicy = accessPolicy;
exports.authorizedDomains = authorizedDomains;
exports.googleProvider = google.enabled;
// Paste into the frontend's initializeApp(...).
exports.firebaseConfig = {
    apiKey: webConfig.apiKey,
    authDomain: webConfig.authDomain,
    projectId: project,
    appId: webApp.appId,
};
