---
name: saas-redesign
description: Redesign a Vue 3 app's UI into a modern SaaS-style interface with a vertical left sidebar instead of a top nav bar, consistent spacing tokens, and a polished professional look. Use when asked to redesign the UI, add sidebar navigation, replace the top nav, modernize the look, or make the app look like a SaaS product.
---

# SaaS-Style UI Redesign

Turns a Vue 3 + vue-router app with a top nav bar into a SaaS-style shell: a
collapsible left sidebar, a content column with a sticky toolbar, and one set of
design tokens (spacing, color, radius, shadow) used everywhere. Works on any
Vue 3 project; it detects the router, root component and style location first.

This skill **applies** the redesign. Confirm the plan with the user (Step 2)
before editing anything.

## Bundled files

- `scripts/detect.py`: read-only project scan, prints JSON
- `templates/tokens.css`: design tokens to merge into the global stylesheet
- `templates/AppSidebar.vue`: reference sidebar component (copy and adapt, do not import from here)
- `reference/layout.md`: target layout, spacing rules, card/table/badge conventions

## Step 1: Detect

```bash
python3 .claude/skills/saas-redesign/scripts/detect.py client/src
```

The report gives: router file and routes, root component, where nav markup
lives, the global style location, i18n usage, existing CSS variables, UI/icon
libraries in `package.json`, and hardcoded color/spacing counts per file.
Save this output; Step 6 compares against it.

Read the root component and the router file yourself to confirm. The script is
heuristic. If it found no `router-link`, the app may use a different nav
pattern; stop and ask the user.

## Step 2: Plan and confirm

Tell the user, in a few lines: the nav items found, where the sidebar will
mount, which file receives the tokens, and which files get spacing cleanup.
Wait for a go-ahead.

## Step 3: Add tokens

Merge `templates/tokens.css` into the global stylesheet (the root component's
unscoped `<style>` or the project's global CSS file). Rules:

- Map tokens onto the project's existing palette. If `CLAUDE.md` or the existing CSS defines a palette (for example slate/gray with green/blue/yellow/red status colors), use those values for `--color-*`; do not introduce a new brand color.
- Do not delete existing global selectors yet; Step 5 migrates them.

## Step 4: Build the shell

1. Create `AppSidebar.vue` from `templates/AppSidebar.vue` in the project's components folder.
2. In the root component, drive nav items from **one array** (`{ to, labelKey|label, icon }`) built from the routes found in Step 1. Remove the repeated `router-link` blocks and the top nav markup and CSS.
3. Move global controls (language switcher, profile menu) into the sidebar `footer` slot.
4. Restructure the root layout per `reference/layout.md`: CSS grid `sidebar | content`; content column holds a sticky toolbar (existing filter bar goes here) and the `<router-view>` area.
5. Keep route paths, modal wiring, and data logic unchanged. Keep existing i18n keys. A hardcoded nav label becomes a new key in every locale file.

Per CLAUDE.md, creating or significantly modifying a `.vue` file **must be
delegated to the `vue-expert` subagent**. Give it the detect output, the
template file path, and the constraints below.

## Step 5: Normalize spacing and style

Work in small batches (one or two views at a time), using the per-file counts
from Step 1 to pick the worst offenders first:

- Replace hardcoded padding, margin, gap values with `var(--space-*)`
- Replace hardcoded hex colors with `var(--color-*)` where an exact or near match exists; leave one-off chart colors alone
- Normalize card radius, border and shadow to `--radius-md`, `--border`, `--shadow-sm`
- Remove rules in view styles that duplicate the shared page-header, card, or grid rules
- Do not change templates or logic in views for styling reasons alone

## Step 6: Verify

1. `npm run build` in the client directory passes.
2. Start the dev servers (the `start` skill) and use the Playwright MCP tools to visit every route, expanded and collapsed. Screenshot each. Check: active link highlight, no horizontal overflow at 1280px and 1024px, no console errors.
3. Exercise behavior that moved: filters still change data, profile menu and modals still open, language switch still works.
4. Re-run `detect.py` and report before/after: nav markup blocks in the root component, hardcoded color count, hardcoded spacing count.

## Constraints

- Honor `CLAUDE.md`: its palette, "no emojis in UI", unique `v-for` keys (never the index), comments on non-obvious logic
- No new dependencies. Icons are inline SVG in the sidebar component
- Accessibility: `<nav aria-label>`, `aria-current="page"` on the active link, visible focus ring, collapse button has `aria-expanded` and a label
- Collapsed state persists in `localStorage`; guard access so SSR or blocked storage does not throw
- Keep the public npm registry config (`client/.npmrc`) untouched
- Out of scope unless asked: mobile drawer, grouped nav sections, dark mode
