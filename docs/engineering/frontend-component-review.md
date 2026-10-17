# Frontend component and CSS review

Status: awaiting the user's component/style decisions. **Nothing listed here has been deleted.**

The canonical frontend is `apps/web`. The previous frontend is preserved in `apps/web-legacy`; the original external MVP is unchanged. Import reachability was checked from application entry points, including both live and demo flows.

## Components currently used

Six of the 60 UI files are used: `button`, `checkbox`, `collapsible`, `progress`, `sheet`, and `tabs`. Shared styling/utilities and the Base UI library support these components. They are retained.

## The 54 unused components

Unused means no current application import path reaches the file. It does not mean the component is unsuitable for future features. All remain under `apps/web/components/ui/`.

The interface can still contain the corresponding kind of control: for example, the current input screens use HTML inputs and textareas, while verdicts use dedicated presentation code. An unused reusable template does not mean that the visible feature was removed.

### Disclosure and overlays

| Component | Possible use | Decision |
| --- | --- | --- |
| [accordion.tsx](../../apps/web/components/ui/accordion.tsx) | Expandable sections for longer content. | Retained; awaiting review |
| [alert.tsx](../../apps/web/components/ui/alert.tsx) | Inline notices and warnings. | Retained; awaiting review |
| [alert-dialog.tsx](../../apps/web/components/ui/alert-dialog.tsx) | Confirmation dialog for consequential actions. | Retained; awaiting review |
| [dialog.tsx](../../apps/web/components/ui/dialog.tsx) | General modal dialogs. | Retained; awaiting review |
| [drawer.tsx](../../apps/web/components/ui/drawer.tsx) | Drawer variant for secondary content. | Retained; awaiting review |
| [hover-card.tsx](../../apps/web/components/ui/hover-card.tsx) | Rich previews shown near a hovered item. | Retained; awaiting review |
| [popover.tsx](../../apps/web/components/ui/popover.tsx) | Small anchored panels. | Retained; awaiting review |
| [tooltip.tsx](../../apps/web/components/ui/tooltip.tsx) | Short contextual hints. | Retained; awaiting review |
| [toast.tsx](../../apps/web/components/ui/toast.tsx) | Temporary notification messages. | Retained; awaiting review |

### Forms and controls

| Component | Possible use | Decision |
| --- | --- | --- |
| [calendar.tsx](../../apps/web/components/ui/calendar.tsx) | Calendar/date selection. | Retained; awaiting review |
| [combobox.tsx](../../apps/web/components/ui/combobox.tsx) | Searchable selection with text input. | Retained; awaiting review |
| [command.tsx](../../apps/web/components/ui/command.tsx) | Command palette or searchable action list. | Retained; awaiting review |
| [field.tsx](../../apps/web/components/ui/field.tsx) | Field grouping, labels and validation messages. | Retained; awaiting review |
| [input.tsx](../../apps/web/components/ui/input.tsx) | Reusable text input. | Retained; awaiting review |
| [input-group.tsx](../../apps/web/components/ui/input-group.tsx) | Inputs with attached buttons or icons. | Retained; awaiting review |
| [input-otp.tsx](../../apps/web/components/ui/input-otp.tsx) | One-time-code input. | Retained; awaiting review |
| [label.tsx](../../apps/web/components/ui/label.tsx) | Reusable form label. | Retained; awaiting review |
| [native-select.tsx](../../apps/web/components/ui/native-select.tsx) | Native HTML selection control. | Retained; awaiting review |
| [radio-group.tsx](../../apps/web/components/ui/radio-group.tsx) | Choose one option from a set. | Retained; awaiting review |
| [select.tsx](../../apps/web/components/ui/select.tsx) | Custom selection menu. | Retained; awaiting review |
| [slider.tsx](../../apps/web/components/ui/slider.tsx) | Choose a value on a range. | Retained; awaiting review |
| [switch.tsx](../../apps/web/components/ui/switch.tsx) | On/off setting. | Retained; awaiting review |
| [textarea.tsx](../../apps/web/components/ui/textarea.tsx) | Reusable multiline text input. | Retained; awaiting review |
| [toggle.tsx](../../apps/web/components/ui/toggle.tsx) | Single pressed/unpressed action. | Retained; awaiting review |
| [toggle-group.tsx](../../apps/web/components/ui/toggle-group.tsx) | Related toggle buttons. | Retained; awaiting review |

### Navigation and layout

| Component | Possible use | Decision |
| --- | --- | --- |
| [aspect-ratio.tsx](../../apps/web/components/ui/aspect-ratio.tsx) | Keep media at a fixed aspect ratio. | Retained; awaiting review |
| [breadcrumb.tsx](../../apps/web/components/ui/breadcrumb.tsx) | Hierarchical navigation trail. | Retained; awaiting review |
| [button-group.tsx](../../apps/web/components/ui/button-group.tsx) | Group related action buttons. | Retained; awaiting review |
| [card.tsx](../../apps/web/components/ui/card.tsx) | Reusable content container. | Retained; awaiting review |
| [context-menu.tsx](../../apps/web/components/ui/context-menu.tsx) | Actions opened from a context menu. | Retained; awaiting review |
| [direction.tsx](../../apps/web/components/ui/direction.tsx) | Direction provider for left-to-right/right-to-left interfaces. | Retained; awaiting review |
| [dropdown-menu.tsx](../../apps/web/components/ui/dropdown-menu.tsx) | Menu of actions attached to a trigger. | Retained; awaiting review |
| [menubar.tsx](../../apps/web/components/ui/menubar.tsx) | Desktop-style menu bar. | Retained; awaiting review |
| [navigation-menu.tsx](../../apps/web/components/ui/navigation-menu.tsx) | Top-level navigation with menus. | Retained; awaiting review |
| [pagination.tsx](../../apps/web/components/ui/pagination.tsx) | Navigate pages of a larger result set. | Retained; awaiting review |
| [resizable.tsx](../../apps/web/components/ui/resizable.tsx) | Resizable panels. | Retained; awaiting review |
| [scroll-area.tsx](../../apps/web/components/ui/scroll-area.tsx) | Custom scrolling container. | Retained; awaiting review |
| [separator.tsx](../../apps/web/components/ui/separator.tsx) | Visual separator. | Retained; awaiting review |
| [sidebar.tsx](../../apps/web/components/ui/sidebar.tsx) | Sidebar navigation layout. | Retained; awaiting review |

### Data and feedback

| Component | Possible use | Decision |
| --- | --- | --- |
| [avatar.tsx](../../apps/web/components/ui/avatar.tsx) | User or contributor identity image. | Retained; awaiting review |
| [badge.tsx](../../apps/web/components/ui/badge.tsx) | Small status/category label. | Retained; awaiting review |
| [carousel.tsx](../../apps/web/components/ui/carousel.tsx) | Scrollable sequence of items. | Retained; awaiting review |
| [chart.tsx](../../apps/web/components/ui/chart.tsx) | Chart wrappers and tooltip/legend helpers. | Retained; awaiting review |
| [empty.tsx](../../apps/web/components/ui/empty.tsx) | Empty-state presentation. | Retained; awaiting review |
| [item.tsx](../../apps/web/components/ui/item.tsx) | Reusable content/list item. | Retained; awaiting review |
| [kbd.tsx](../../apps/web/components/ui/kbd.tsx) | Keyboard-shortcut hint. | Retained; awaiting review |
| [skeleton.tsx](../../apps/web/components/ui/skeleton.tsx) | Loading placeholder shapes. | Retained; awaiting review |
| [spinner.tsx](../../apps/web/components/ui/spinner.tsx) | Loading activity indicator. | Retained; awaiting review |
| [table.tsx](../../apps/web/components/ui/table.tsx) | Reusable table markup. | Retained; awaiting review |

### Conversation and attachments

| Component | Possible use | Decision |
| --- | --- | --- |
| [attachment.tsx](../../apps/web/components/ui/attachment.tsx) | File/attachment presentation. | Retained; awaiting review |
| [bubble.tsx](../../apps/web/components/ui/bubble.tsx) | Conversation bubble presentation. | Retained; awaiting review |
| [marker.tsx](../../apps/web/components/ui/marker.tsx) | Small inline visual marker. | Retained; awaiting review |
| [message.tsx](../../apps/web/components/ui/message.tsx) | Conversation message presentation. | Retained; awaiting review |
| [message-scroller.tsx](../../apps/web/components/ui/message-scroller.tsx) | Conversation scrolling behavior. | Retained; awaiting review |

The unused `hooks/use-mobile.ts` hook is also retained. The live and demo implementations, evidence drawer, review controls and Perspectives scaffolding remain part of the active application.

## Dependencies: no removals approved

All original dependency declarations and versions are retained. Only the Playwright test dependency was added. Candidate groups for a later decision are charting (`recharts`), calendars (`react-day-picker`), carousel (`embla-carousel-react`), command UI (`cmdk`), OTP (`input-otp`), panels (`react-resizable-panels`), message scrolling (`@shadcn/react`), and the unused direct `date-fns` declaration. Hosting packages and framework changes are also deferred.

Do not remove a shared package solely because one component is unused. `@base-ui/react`, `shadcn/tailwind.css`, Tailwind utilities and current Vinext peers still have consumers.

## CSS review: no rules removed or reorganized yet

`apps/web/app/globals.css` retains the baseline stylesheet. The following selectors describe older layouts and have no reference in the current screen markup:

| Candidate selectors | Previous purpose | Why they are candidates |
| --- | --- | --- |
| `.stats-strip` | A separate row of summary statistics | Current counts sit in the review toolbar |
| `.review-grid` | Earlier split review layout | Current claims and evidence use the combined review layout |
| `.claim-card`, `.claim-text-button`, `.repeat-note` | Earlier claim cards and repetition indicator | Current claim rows use different markup |
| `.evidence-layout`, `.ledger`, `.ledger-row`, `.filter-tabs` | Earlier ledger and details split | Current review uses `.combined-claims` and `.claim-filters` |
| `.claim-detail`, `.reason`, `.scope-line` | Earlier standalone claim-detail panel | Current explanation and evidence appear together |

These are candidates for review, not approval to delete. Before any later deletion, check dynamic classes, demo states, responsive rules and the screenshot baselines. Removing these rules should not remove controls or screens.

A later organization-only change could separate design tokens/base styles, application shell, input, claims, evidence, Perspectives and responsive overrides. It must preserve CSS order and specificity. The current change does not perform that work.

## Quality-check boundary

`npm run lint` follows imports from all app screens, state, API, demo, tests and configuration. This includes the six used UI components; importing another retained component automatically adds it to the lint gate. `npm run lint:all` additionally audits the whole retained template library, where 19 pre-existing findings remain. Full TypeScript checking still covers the retained components. This distinction is deliberate until the component inventory is reviewed.
