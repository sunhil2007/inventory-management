# Target layout

```
+-----------+--------------------------------------------+
| Sidebar   | Toolbar (sticky): filters / global actions |
| 240px or  +--------------------------------------------+
| 64px rail | Page content (max 1600px, centered)        |
|           |   page header                              |
| nav items |   stat cards grid                          |
| ...       |   tables, charts                           |
| footer:   |                                            |
| lang,     |                                            |
| profile   |                                            |
+-----------+--------------------------------------------+
```

## Shell CSS (root component)

```css
.app {
  display: grid;
  grid-template-columns: var(--sidebar-w) 1fr;
  min-height: 100vh;
  transition: grid-template-columns 150ms ease;
}
/* The collapsed class is set on .app so the grid column and the sidebar
   width change together; changing only the sidebar would leave a gap. */
.app.sidebar-collapsed { grid-template-columns: var(--sidebar-w-collapsed) 1fr; }
.app-content { min-width: 0; /* lets wide tables scroll instead of stretching the grid */ }
.toolbar { position: sticky; top: 0; z-index: 50; min-height: var(--toolbar-h);
  background: var(--color-surface); border-bottom: 1px solid var(--color-border);
  padding: var(--space-3) var(--space-6); }
.main-content { max-width: var(--content-max); margin: 0 auto; padding: var(--space-6); }
```

## Spacing rules

| Where | Token |
| --- | --- |
| Page padding | `--space-6` |
| Gap between page sections | `--space-6` |
| Card padding | `--space-5` |
| Grid/flex gap between cards | `--space-4` |
| Inline gap (icon + label, badge groups) | `--space-2` |
| Table cell padding | `--space-3` `--space-4` |

## Conventions

- **Card**: surface background, 1px `--color-border`, `--radius-md`, `--shadow-sm`, no heavy shadows
- **Page header**: title `--text-xl` weight 700, subtitle `--text-sm` muted, `--space-6` below
- **Table**: header row muted `--text-xs` uppercase, row hover `--color-hover`, borders on rows only
- **Badge**: `--radius-sm`, `--text-xs`, soft background + matching text color from status tokens
- **Sidebar item**: 40px tall, `--radius-sm`, muted text; hover `--color-hover`; active `--color-primary-soft` background with `--color-primary` text and a 3px left indicator
- **Focus**: 2px `--color-primary` outline with 2px offset on every interactive element
- No emojis in UI. Icons are 20px inline SVG, `stroke="currentColor"`, 1.75 stroke width
