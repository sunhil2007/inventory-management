---
name: vue-optimize
description: Analyze Vue 3 component structure and suggest performance and code-reuse optimizations. Use whenever the user asks to review, audit, optimize, refactor, or find duplication in Vue components, views, or composables, asks why a page is slow or a component is too big, wants to know what to extract into a shared component or composable, or wants a pre-PR check of frontend code, even if they never say "optimize". Produces a ranked report with file:line references; does not edit code.
---

# Vue Optimize

Audit Vue 3 SFCs and composables and report the changes most worth making, ranked by payoff. The point is a short list of high-value findings a developer will act on, not an exhaustive lint dump. Findings the reader dismisses as noise cost more trust than they earn, so every item must be verified in the source and be specific.

This skill only reports. If the user then wants fixes, apply them, and delegate any creation or significant modification of a `.vue` file to the `vue-expert` subagent (a project rule in CLAUDE.md).

## Scope

Default: everything under `client/src` (views, components, composables). If the user names a file or directory, analyze only that, but still scan the rest for existing components or composables that could be reused. If they ask for "my changes", use `git diff --name-only main...HEAD -- client/src`.

## Workflow

1. **Collect metrics.** Run the bundled script so size and mechanical flags come from measurement, not guesswork:
   ```bash
   python3 .claude/skills/vue-optimize/scripts/vue_metrics.py [path ...]
   ```
   It outputs per-file line counts (template/script/style), oversized flags, directive counts, mechanical red flags with line numbers, and pairs of templates with heavy overlap.

2. **Pick targets.** Start from the largest files, files with flags, and the top `template_overlap` pairs. Read those files in full. Metrics tell you where to look; they don't tell you what's wrong. The overlap score in particular only says two templates share lines, so read both before calling it duplication.

3. **Analyze** against the checklist below. Skim `client/src/composables/` and `client/src/components/` first so reuse suggestions point at things that exist rather than reinventing them.

4. **Report** in the format below. Verify each finding against the code before including it; drop anything you can't point to a line for.

## Checklist

### Performance
- **Methods used as derived data.** A method called from the template re-runs on every render; if it only derives values from reactive state, it belongs in `computed`. Check this by finding what is called in `{{ }}` or bound attributes.
- **Heavy work in templates.** `.filter/.map/.reduce/.sort` inside `{{ }}` or `v-for` expressions recompute each render. Move to a computed.
- **`v-if` vs `v-show`.** Use `v-show` for content toggled often (tabs, panels, chart switches); `v-if` for rarely shown or expensive-to-mount content (modals).
- **v-for keys.** Keys must be stable unique ids (`sku`, `month`, `id`), never the index. Without good keys Vue patches the wrong DOM nodes when lists change.
- **Watchers.** Flag `deep: true` on large objects, watchers that could be computed, and several watchers that fire the same reload (consider one watcher on a combined source).
- **Redundant fetching.** Overlapping `loadData` calls on filter change, or fetches repeated across sibling components that could share state through a composable.
- **Heavy modals always mounted.** Large modal components rendered with `v-show` or always present are candidates for `v-if` or `defineAsyncComponent`.
- **Chart code.** SVG calculations should live in computed properties, not run per render.

### Code reuse
- **Near-duplicate components** (the `*DetailModal.vue` family is a likely case): identify the shared shell (overlay, header, close button, footer, escape-key handling) versus the parts that differ, and propose a base component with slots or props.
- **Repeated logic** in several scripts (formatting currency/dates, loading/error state, filter plumbing, modal open/close state): propose a composable and name it by project convention (`useX` in `client/src/composables/`).
- **Repeated markup** (stat cards, status badges, tables, empty/loading/error states): propose a small component with props.
- **Existing-but-unused abstractions.** Prefer pointing to a component or composable that already exists over proposing a new one.

### Structure
- **Size thresholds** from project guidance: extract when a template exceeds ~100 lines or logic exceeds ~150 lines. For oversized files, propose concrete split points (named sections/blocks with line ranges), not just "split this up".
- **Mixed APIs.** Options API (`data()`, `methods:`) mixed with `setup()` in one component; the project standard is Composition API throughout.
- **Props and events.** Mutating props, missing prop types, events not declared.

### Project conventions (CLAUDE.md)
- Dates parsed with `new Date(...)` must be validated (`isNaN(date.getTime())`) before `.getMonth()` and similar.
- No emojis in UI.
- Colors and styling follow the design system and theme tokens (slate/gray palette, status green/blue/yellow/red); flag hard-coded colors that bypass the token variables.

## Report format

Lead with the answer, then the detail. Keep it scannable.

```
# Vue optimization report
Scope: <paths analyzed> (<N> files, <M> lines)

## Top recommendations
1. <one-line action> - <why it pays off> [effort: S/M/L, impact: high/med/low]
2. ...
(3 to 7 items, ordered by impact divided by effort)

## Findings
### <Short finding title>  [performance | reuse | structure | convention]
- Where: `client/src/views/Dashboard.vue:412`, `client/src/views/Spending.vue:230`
- Problem: <what is wrong, in one or two sentences>
- Suggestion: <concrete change; sketch the new component/composable API if proposing one>
- Evidence: <the measurement or the snippet that shows it>

## Checked, no issues
<categories you checked that were clean, one line each, so the reader knows they were covered>
```

Guidance for writing it well:
- Quantify where you can (line counts, how many files repeat a pattern, how many call sites) so the reader can judge payoff quickly.
- Group a pattern that appears in many places into one finding listing all locations, instead of repeating it.
- Say which suggestions are safe mechanical changes (computed instead of method, a key fix) and which are design decisions that need the user's input (new base component API).
- Distinguish real problems from stylistic preference; omit the latter.
- End by offering to apply specific findings. Applying them is a separate step.
