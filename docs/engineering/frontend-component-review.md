# Frontend component and CSS review

Status: user-approved cleanup completed. **53 unused components were removed; `navigation-menu.tsx` is retained for possible future use.** The baseline before cleanup is commit `e5d11b3`.

The canonical frontend is `apps/web`. The previous frontend is recoverable from Git at `a9f62a7:apps/web-legacy`; the original external MVP is unchanged. Import reachability was checked from application entry points, including both live and demo flows.

## Directory walkthrough and font cleanup (2026-10-17)

The subsequent frontend walkthrough removed six Cyrillic, extended Cyrillic and Vietnamese font files, their `@font-face` rules and their manifest entries (`e702174`). Five files remain: Latin and extended Latin for Geist and Geist Mono, plus Geist Mono symbols. Both licenses remain. Other characters use available fallback fonts; accepted input text is not restricted.

The empty local `hooks/` directory, obsolete `.vinext/` font cache and `tsconfig.tsbuildinfo` cache were also removed. These paths contained no tracked changes to publish. Framework/type caches can reappear when tools run. Existing custom hooks remain in `state/` and `demo/`; reports, tests and versioned screenshot references were retained.

The [frontend guide](../../apps/web/README.md#frontend-root-files) now inventories root configuration files and explains [generated files and safe cleanup](../../apps/web/README.md#generated-files-and-safe-cleanup). No application workflow, backend integration, dependency version or screenshot baseline changed during this walkthrough.

## Components currently used

Six UI files remain in active use: `button`, `checkbox`, `collapsible`, `progress`, `sheet`, and `tabs`. Shared styling/utilities and the Base UI library support these components. They are retained.

## Decisions on the original 54 unused components

The following inventory records the decisions. The removed files had no application import path from either live or demo entry points. Seven files remain under `apps/web/components/ui/`: the six active primitives above and the reserved navigation menu.

The interface can still contain the corresponding kind of control: for example, the current input screens use HTML inputs and textareas, while verdicts use dedicated presentation code. An unused reusable template does not mean that the visible feature was removed.

### Disclosure and overlays

| Component | Possible use | Decision |
| --- | --- | --- |
| `accordion.tsx` | Expandable sections for longer content. | Removed as approved |
| `alert.tsx` | Inline notices and warnings. | Removed as approved |
| `alert-dialog.tsx` | Confirmation dialog for consequential actions. | Removed as approved |
| `dialog.tsx` | General modal dialogs. | Removed as approved |
| `drawer.tsx` | Drawer variant for secondary content. | Removed as approved |
| `hover-card.tsx` | Rich previews shown near a hovered item. | Removed as approved |
| `popover.tsx` | Small anchored panels. | Removed as approved |
| `tooltip.tsx` | Short contextual hints. | Removed as approved |
| `toast.tsx` | Temporary notification messages. | Removed as approved |

### Forms and controls

| Component | Possible use | Decision |
| --- | --- | --- |
| `calendar.tsx` | Calendar/date selection. | Removed as approved |
| `combobox.tsx` | Searchable selection with text input. | Removed as approved |
| `command.tsx` | Command palette or searchable action list. | Removed as approved |
| `field.tsx` | Field grouping, labels and validation messages. | Removed as approved |
| `input.tsx` | Reusable text input. | Removed as approved |
| `input-group.tsx` | Inputs with attached buttons or icons. | Removed as approved |
| `input-otp.tsx` | One-time-code input. | Removed as approved |
| `label.tsx` | Reusable form label. | Removed as approved |
| `native-select.tsx` | Native HTML selection control. | Removed as approved |
| `radio-group.tsx` | Choose one option from a set. | Removed as approved |
| `select.tsx` | Custom selection menu. | Removed as approved |
| `slider.tsx` | Choose a value on a range. | Removed as approved |
| `switch.tsx` | On/off setting. | Removed as approved |
| `textarea.tsx` | Reusable multiline text input. | Removed as approved |
| `toggle.tsx` | Single pressed/unpressed action. | Removed as approved |
| `toggle-group.tsx` | Related toggle buttons. | Removed as approved |

### Navigation and layout

| Component | Possible use | Decision |
| --- | --- | --- |
| `aspect-ratio.tsx` | Keep media at a fixed aspect ratio. | Removed as approved |
| `breadcrumb.tsx` | Hierarchical navigation trail. | Removed as approved |
| `button-group.tsx` | Group related action buttons. | Removed as approved |
| `card.tsx` | Reusable content container. | Removed as approved |
| `context-menu.tsx` | Actions opened from a context menu. | Removed as approved |
| `direction.tsx` | Direction provider for left-to-right/right-to-left interfaces. | Removed as approved |
| `dropdown-menu.tsx` | Menu of actions attached to a trigger. | Removed as approved |
| `menubar.tsx` | Desktop-style menu bar. | Removed as approved |
| [navigation-menu.tsx](../../apps/web/components/ui/navigation-menu.tsx) | Top-level navigation with menus. | Retained for future use |
| `pagination.tsx` | Navigate pages of a larger result set. | Removed as approved |
| `resizable.tsx` | Resizable panels. | Removed as approved |
| `scroll-area.tsx` | Custom scrolling container. | Removed as approved |
| `separator.tsx` | Visual separator. | Removed as approved |
| `sidebar.tsx` | Sidebar navigation layout. | Removed as approved |

### Data and feedback

| Component | Possible use | Decision |
| --- | --- | --- |
| `avatar.tsx` | User or contributor identity image. | Removed as approved |
| `badge.tsx` | Small status/category label. | Removed as approved |
| `carousel.tsx` | Scrollable sequence of items. | Removed as approved |
| `chart.tsx` | Chart wrappers and tooltip/legend helpers. | Removed as approved |
| `empty.tsx` | Empty-state presentation. | Removed as approved |
| `item.tsx` | Reusable content/list item. | Removed as approved |
| `kbd.tsx` | Keyboard-shortcut hint. | Removed as approved |
| `skeleton.tsx` | Loading placeholder shapes. | Removed as approved |
| `spinner.tsx` | Loading activity indicator. | Removed as approved |
| `table.tsx` | Reusable table markup. | Removed as approved |

### Conversation and attachments

| Component | Possible use | Decision |
| --- | --- | --- |
| `attachment.tsx` | File/attachment presentation. | Removed as approved |
| `bubble.tsx` | Conversation bubble presentation. | Removed as approved |
| `marker.tsx` | Small inline visual marker. | Removed as approved |
| `message.tsx` | Conversation message presentation. | Removed as approved |
| `message-scroller.tsx` | Conversation scrolling behavior. | Removed as approved |

The unused `hooks/use-mobile.ts` hook was removed with its only consumer, the sidebar template. The live and demo implementations, evidence drawer, review controls and Perspectives scaffolding remain part of the active application.

## Dependencies removed

Twelve direct dependencies were removed and the lockfile regenerated:

| Packages | Reason |
| --- | --- |
| `recharts`, `react-day-picker`, `embla-carousel-react`, `cmdk`, `input-otp`, `react-resizable-panels`, `@shadcn/react` | Their only application consumers were removed UI templates |
| `date-fns` | No direct application consumer; npm retains it only as an optional peer of `@base-ui/react` |
| `@cloudflare/vite-plugin`, `@cloudflare/workers-types`, `wrangler`, `@openai/sites-vite-plugin` | Unused hosting tooling; production uses a static export and Nginx |

The unused Cloudflare ambient type registration was removed from `tsconfig.json`. The lockfile contains 127 fewer package entries, with no upgrades to retained package versions.

Shared dependencies remain where needed: `@base-ui/react`, `class-variance-authority`, `clsx`, `lucide-react`, `tailwind-merge`, Tailwind, `tw-animate-css` and the local `app/control-variants.css` support active components or the reserved navigation menu. Vinext, React and its Vite/RSC peers remain required by the current framework. The type-aware lint and browser-test dependencies also remain.

## Obsolete layout CSS removed

The cleanup removes 42 selector occurrences in 41 rule blocks (203 lines), including their responsive variants. Rules shared with the current screens retain their original order and declarations.

| Removed classes | Previous purpose |
| --- | --- |
| `.stats-strip` | Separate summary-statistics row |
| `.review-grid` | Earlier split review layout |
| `.claim-card`, `.claim-text-button`, `.repeat-note` | Earlier claim cards and repetition indicator |
| `.evidence-layout`, `.ledger`, `.ledger-row`, `.filter-tabs` | Earlier ledger/detail layout |
| `.claim-detail`, `.reason`, `.scope-line`, `.empty-evidence` | Earlier standalone claim-detail panel |
| `.source-list`, `.source-segment.highlighted`, `.avatar`, `.wrap` | Unused source-list presentation and utility rules |

The active combined claim review, original-comment disclosure, evidence drawer/map, forms, verdict colors, responsive behavior and demo styles remain. Dynamic `.step-0` and `.step-2` selectors are retained because the workspace creates their class names at runtime. Existing screenshot references are compared without updating them to accept cleanup changes.

## Quality checks

Visual comparison exposed an existing build-time font download failure on Windows. The retained validated Geist assets are now served locally from `public/fonts/`, with their licenses and hashes. `app/fonts.css` preserves the original font metrics for the retained subsets, so fresh builds no longer silently change their typography when Google Fonts is unavailable. The subsequent approved subset cleanup is recorded in the directory walkthrough above.

The previous active-import-only lint script has been removed. `npm run lint` now checks the whole remaining frontend with warnings treated as failures, including the reserved navigation menu. The redundant `lint:all` alias was removed; there is no longer a deferred unused-template lint exception. TypeScript, unit/render tests, builds and the desktop/mobile browser checks continue to run in CI.

## Follow-up cleanup and robustness (2026-10-17)

`apps/web-legacy` had no active imports, CI consumers or Compose service references and was removed. Its 38 tracked files remain recoverable at `a9f62a7:apps/web-legacy`. The external MVP was untouched. `shadcn`, its generator-only `components.json`, and the redundant `lint:all` alias were removed. Five used control variants were retained with their MIT notice in `apps/web/app/control-variants.css`; the reserved navigation menu remains. WebMCP is deliberately retained in `demo/use-demo-tools.ts` for future use.

Before and immediately after this removal, the existing 55 unit/render tests, build, lint, typecheck and 14 Windows Chromium workflows passed with unchanged screenshots. The subsequent reliability work adds schema-derived transport types, request deadlines, a client render recovery boundary, typed workflow transitions, a formatting gate, an isolated production HTTP smoke test and security checks. See the canonical [frontend maintenance instructions](../../apps/web/README.md#reliability-and-maintenance) for commands, scope and the temporary build-dependency exception. No backend feature integration or browser-engine expansion is included.

Final local validation: 63 frontend unit/render tests; all 14 existing browser workflows on both Windows and Linux, with no screenshot baseline updates; 26 backend contract/integration tests; and the isolated Nginx/API browser smoke test passed. The updated runtime image had zero high/critical Trivy findings. A separate browser submission through the refreshed local Compose frontend returned a live FRED-backed Supported receipt with no browser errors. This is local validation, not a completed remote CI run. The lockfile decreased from 574 to 319 package entries, including the added development-only schema generator and targeted security updates. Pre-existing documentation edits were preserved.
