# Pinned interface fonts

These are the unmodified Geist and Geist Mono WOFF2 subsets served by the validated frontend at commit `e5d11b3`. They were originally downloaded by Vinext's Google Fonts integration. Their SHA-256 hashes are recorded in `manifest.json`.

Keeping the exact assets locally prevents fresh builds from silently falling back to a different font when Google Fonts cannot be reached. `app/fonts.css` preserves the original weight ranges, Unicode subsets and fallback metrics. Font loading no longer needs an external network request during a build or browser session.

Upstream: [Geist](https://github.com/vercel/geist-font). The licenses are copied from the [Google Fonts Geist directory](https://github.com/google/fonts/tree/main/ofl/geist) and [Geist Mono directory](https://github.com/google/fonts/tree/main/ofl/geistmono), and are included alongside these assets. Keep the license files with any redistribution.
