# Pinned interface fonts

These are the unmodified Geist and Geist Mono WOFF2 subsets served by the validated frontend at commit `e5d11b3`. They were originally downloaded by Vinext's Google Fonts integration. Their SHA-256 hashes are recorded in `manifest.json`.

Keeping the exact assets locally prevents fresh builds from silently falling back to a different font when Google Fonts cannot be reached. `app/fonts.css` preserves the original weight ranges and fallback metrics for the retained subsets. Font loading no longer needs an external network request during a build or browser session.

The retained subsets are Latin and extended Latin for both families, plus the Geist Mono symbols subset. On October 17, 2026, the Cyrillic, extended Cyrillic and Vietnamese subsets were removed at the user's request, together with their CSS rules and manifest entries. Characters outside the retained coverage use available fallback fonts; this does not restrict what users may type. The obsolete local .vinext font cache was also removed. Keep both font licenses.

Upstream: [Geist](https://github.com/vercel/geist-font). The licenses are copied from the [Google Fonts Geist directory](https://github.com/google/fonts/tree/main/ofl/geist) and [Geist Mono directory](https://github.com/google/fonts/tree/main/ofl/geistmono), and are included alongside these assets. Keep the license files with any redistribution.
