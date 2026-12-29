# A2UI Widgets Follow the System Colour Scheme

> Sources: A2UI web_core package, default theme source (version 0.19.1), 2026-12-29; our own measurements, 2026-12-29
> Raw: [Dark scheme measurements](../../raw/agent-building/2026-12-29-a2ui-dark-scheme-spike-results.md)
> Updated: 2026-12-29

## Overview

The A2UI web package turns its widgets dark when the system is in dark mode, even if your own page is light. It does this by injecting a rule that sets the page's colour scheme to "light dark" once the first surface is drawn. On a page with fixed light colours this gives a dark chart on a white page, and any native control (button, text box) without its own text colour can turn white on white. One line in your own CSS fixes it: `color-scheme: light` on `:root`.

## The symptoms, in the order they showed

- A fresh page looks fine. The problem only appears after a surface (a chart, table or form) is drawn, which is why a quick check of the empty page misses it.
- The tab label became invisible: white text on a white button.
- The message box turned dark grey with white text inside the light page.
- The chart, tables and forms drew in dark colours on the white page.

## Why

The package's default theme says it follows the user's `color-scheme` preference, and it sets `:where(:root) { color-scheme: light dark; }`. The `:where()` gives that rule zero specificity, so "page styles" can override it. Native form controls follow the colour scheme of the page, so in a dark system their text turns white. Our controls gave themselves white backgrounds but no text colour, so only the text changed.

## The fix, and what we tried first

- **Page-wide (kept):** `:root { color-scheme: light; }` in our own CSS. It beats the package's zero-specificity rule whatever the load order. The tab bar, message box, charts, tables and forms all stay light and agree with each other. A test reads the CSS and fails if the rule is removed.
- **Narrow (dropped):** `color-scheme: light` on only the tab bar and the message box. It fixed the invisible label and the dark box, but the chart stayed dark on the white page.
- **The package's own switch:** the same source says the `a2ui-light` and `a2ui-dark` classes on the root element force one variant. That is the documented way to pin the widgets to one theme; the plain `color-scheme` rule did the same job here with no class.
- **A real dark theme** (the whole page follows the system) is possible, since the widgets already support it, but every colour on our page is hard-coded light, so it is a design job of its own. Not done.

## Catches when reproducing it

- Emulating `prefers-color-scheme: dark` in the browser test tool changed nothing, because our own CSS has no dark rules. You need the real system setting in dark mode and a drawn surface.
- Chrome's forced dark mode or a dark-mode extension darkens the whole page and looks different (even the white diagram cards go dark). Do not mix it up with this bug.
- Reading the computed colours and working out the contrast ratio is a reliable measure. Reading pixels from a screenshot through a second page was not.

## See Also

- [A2UI: Showing UI from an Agent](a2ui-for-agents.md)
- [Own A2UI Widgets](own-a2ui-widgets.md)
- [A2UI Versions and Renderers](a2ui-versions-and-renderers.md)
