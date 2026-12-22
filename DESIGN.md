# Design guide · Evidence first

> **Phase 7 · Local integration**
> The original React wallet links to the investigator workspace. Ring queue links each witness to its ledger row, with a competing settlement explanation beside the graph. [Desktop](reports/phase7/case-1440.png) and [phone](reports/phase7/case-320.png) show the layouts.

The investigator should be able to answer three questions without leaving a case. Where did the money move? Which links are uncertain? What will be recorded if I make a decision? Treat the transfer ledger as a primary view. The graph is a second way to read the same evidence.

Show the data source and synthetic status near every run. Separate the teaching illustration, benchmark counts and actual predictions. Use “Connected” only for service availability. Identify simulated offline actors separately from signed-in investigators. Preserve the interaction and accessibility rules through any visual redesign.

## Visual language

Use a quiet paper background, fine dividers, generous margins and a single strong action. The case title reads like a file heading. Money, time and IDs line up like a ledger. Keep the visible “Synthetic data only” scope close to the title. Avoid decorative maps, risk gauges, pulsing nodes and invented trend charts.

[Tokens](ring_review/web/tokens.css) are the source of truth. [Workspace styles](ring_review/web/workspace.css) and the [native components](ring_review/web/index.html) show usage.

| Purpose | Tokens and default |
| --- | --- |
| Page, evidence surface, divider | paper #f7f7f2, surface #ffffff, rule #c5d3d0 |
| Reading text, secondary text | ink #142e34, muted #45606a |
| Action, hover, scope | action #08655a, action-hover #014a43, tint #e3f2eb |
| Failure, focus | error #9a341e, focus #165bba |
| Type | Georgia display 42–78 px for the starter title, Segoe UI or system sans 16 px body and 18 px section headings, Consolas or monospace 15 px for figures |
| Layout | 4, 8, 12, 16, 24, 32 and 48 px spacing steps. Use an 8 px control radius and rules between related sections. |

Use smaller case titles when space is needed for evidence. Use tabular numbers, right-align amounts and always state currency and time zone. Display paise as rupees with exact decimals when needed. Do not round a comparison before thresholding. Show priority as “76 of 100” with an explanation of the scale. Never call the value a probability. Show the GraphSAGE version and the two core scores used to calculate priority. Label temporal witnesses separately from model contributions. Clearly identify comparator scores.

## Screen handoff

| Stage | Visible evidence | Recovery |
| --- | --- | --- |
| Current workspace | Connection status and four illustrative transfers | Keep the illustration available on failure and offer retry |
| F01 preview | Selected view, UTC cutoff, feed coverage, totals and bounded ledger | Discard stale responses and distinguish empty from unavailable |
| F02 and F02G investigation | Run status, model version, core and context, dated witnesses | Label the prior complete run during retry and block partial rankings |
| F03 comparison | Matching unit, denominators, threshold and workload | Explain undefined metrics and missing truth |
| F04 review | Actor, reason, decision and original evidence | Preserve the draft and offer reload on conflict |

Follow the [investigation flow](SPEC.md#investigation-flow). Use the ledger as a keyboard-accessible alternative for every graph action.

## Components and behaviour

- **Scope label and service status** · A label states data provenance. A polite atomic status region announces meaningful changes. “Connected” refers only to the service. A busy button prevents duplicate requests and retains a useful label.
- **Action and disclosure** · Use native buttons and details/summary for independent disclosure. Keep actions at least 44 px high and show a visible 3 px focus ring with 4 px offset. Use normal tab order. No hover-only evidence. Return focus to the trigger after closing an overlay.
- **Alert list** · Include priority, time window, proposed member count, reason and review state. Keep the selected case and scroll position when returning. Show scenario, run time and method above results.
- **Case graph** · Use arrows for transfers, distinct parallel event IDs, dashed links for observed associations and visible shape labels for device and beneficiary nodes. Label proposed members and contextual payers separately. A shared device does not imply shared ownership. Begin with the witness paths. Show omitted counts and a reset control. Keep layout stable when selecting a row.
- **Chronological ledger** · Use captioned tables with scoped headers. Align UTC, payer, payee and amount. Selecting an event highlights its path and vice versa. Provide keyboard-operable next and previous transfers and a plain-text route with every ID, time and amount. An illustrative diagram can be hidden from assistive technology when this equivalent is available.
- **Threshold and decision** · Pair a labelled range with numeric entry and communicate results after movement settles. Announce the review count, precision, recall and denominator changes. Keep exploration apart from the saved decision form. Show disposition, reason, save result and conflict recovery together.

## Responsive and accessible layouts

The starter frame uses 90% width with a 1140 px maximum. Above 48 rem show service context then the example in a 2:3 split. In case review replace these with the queue and evidence. At 48 rem and below stack in reading order. On phones place the selected case summary and ledger before large interactive graph controls. A back action restores the queue. Keep rendered SVG labels at least 12 CSS px, with a full-size ledger equivalent. Allow IDs to wrap or offer a readable detail view. Avoid horizontal page scrolling and clipped amounts at 320 px and 200% zoom.

Target WCAG 2.2 AA. Require 4.5:1 contrast for normal copy and 3:1 for meaningful graphics, focus and large text. Color must always have a label, shape or line style partner. Reserve light rules for decoration. Use 140 ms color changes, avoid auto-pan and layout animation, and switch transitions off for reduced motion. Use local assets only.

## State contract for every screen

| State | What the investigator sees |
| --- | --- |
| Initial or empty | Describe the next valid action. Distinguish no selection, no records, no proposals and no alerts above threshold. Never infer absence of fraud. |
| Loading or processing | Name the stage, prevent duplicate actions and show the run identity. Keep a previous result visibly labelled with its time. Never substitute a zero count. |
| Ready | Show source, cutoff, coverage and a clear next action. Distinguish illustration, synthetic inference and recorded review. |
| Partial or unknown | Explain absent feeds, unresolved references, truncated witnesses or unavailable metrics and how they affect interpretation. |
| Invalid or denied | Preserve safe inputs, locate the field, explain recovery and withhold inaccessible data. Never echo internal logs. |
| Offline or failed | Keep available evidence readable. Provide retry with a safe explanation. Show interrupted runs separately from completed results. |
| Saving or conflict | Prevent duplicate submission, acknowledge only committed decisions and offer reload on a stale version. Preserve unsaved reasons safely. |

For each feature exercise the applicable rows with keyboard, narrow viewport and reduced motion. Review the synthetic screenshots in the Quality run. Automated checks supplement a manual pass with zoom and a screen reader.
