# ask-ui: A Side Rail for Wide Screens and a Settings Tab

> Sources: Android developer documentation on adaptive navigation (search excerpts), read 2027-01-02; measurements on the ask-ui page in headless Chrome, 2027-01-02
> Raw: [ask-ui layout and spark measurements](../../raw/agent-building/2027-01-02-ask-ui-layout-and-spark-measurements.md)
> Updated: 2027-01-02

## Overview
On a wide screen the bottom dock of ask-ui was a small pill in a long empty strip, and the strip cost the chat card height. From 900 px wide up, the tabs now sit in a slim strip at the left and the cards use the full height. A new Settings tab (it replaced the "Devices" placeholder) lets the user choose Automatic, Side rail or Bottom dock. Below 900 px the bottom dock is always used, whatever is chosen, so a phone never changes.

## The problem
At 1920 x 1000 the strip for the dock was about 92 px tall, and the visible pill of tabs in it was 402 px wide, so most of the strip was empty. The chat card lost that height: 896 px tall with the dock, 976 px without it. An early figure of 680 px for the dock was wrong as a width: it was the dock's container, which has a maximum width; the pill itself is 402 px.

## What we built
- **The rail.** From 900 px wide up, a strip 68 px wide at the top left holds the five tabs one above another; the list of chats moves to x 92 and the chat card follows it.
- **The layout setting.** Automatic (the default) and Side rail both give the rail from 900 px up; Bottom dock keeps the old dock. Below 900 px all three give the dock. Measured at 899 px and at 390 px, the three layouts came out identical.
- **The Settings tab.** It replaced the Devices placeholder and holds two pickers, the look (moved from the foot of the chat list) and the layout. Tasks and Files are still "Coming soon" placeholders.
- **Remembering.** The choices are kept in the browser (`ask-ui-layout` and `ask-ui-theme`). `?layout=auto|rail|dock` sets the layout for one visit and leaves the saved choice alone; we checked that a reload keeps a saved choice and that the address parameter overrides it only for that visit.

## Why these choices
- **900 px.** It is where the list of chats already moves to the left of the chat, so the page has one wide layout and one narrow one.
- **What the guidance says.** Android's documentation says that on standard phones an app might show a bottom navigation bar and on large screens a navigation rail, and that in compact windows the destinations are typically displayed in a navigation bar at the bottom of the window. Its table gives a rail for a few items at medium width and a persistent drawer at expanded width; our five tabs count as few. This is Android guidance, not a web standard, and we took the idea, not the numbers.
- **Resizing must be harmless.** The same documentation says navigation should not occur as a side-effect of window size changes, and that size changes should be reversible. Our move is done in the stylesheet only, so resizing across 900 px moves the strip and nothing else. That follows from how it is built; we did not test the resize separately.
- **Wide screens only for the setting.** A side rail on a phone would take too much of its width, so the setting is a choice for wide screens only, and the Settings page says so.

## The numbers
Chat card (width x height in px), measured in headless Chrome:

| Screen width | With the rail | With the dock |
|---|---|---|
| 1920 | 1544 x 976 | 1624 x 896 |
| 1280 | 904 x 776 | 984 x 696 |
| 900 | 524 x 776 | 604 x 696 |

The rail costs 80 px of width and gives back 80 px of height.

## How it is built
- **One marked block.** All the rail rules are in one block of `theme.css`, inside a single `@media (min-width: 900px)` query. A test checks that the block is the only place the stylesheet mentions the layout, that it holds no other width query, and that it applies to every layout except the dock. That is what guarantees a phone never gets the rail.
- **One selector for two layouts.** The rules use `:not([data-layout='dock'])`, so Automatic and Side rail share them, and the extra specificity beats the older dock rules without `!important`.
- **Room for the strip.** The page shell gets 80 px of left padding, and the cards are 24 px shorter than the screen instead of the dock's 104 px.
- **Hover.** The dock's lift on hover becomes a small slide to the right for the rail.
- **The list of places.** It is its own small function with a test: Tasks, Files and Settings after Chat and How it works, and none on the classic page.

## Limits
- At exactly 900 px the chat card is 524 px wide, against 604 px with the dock. Tight but usable.
- Only the look and the layout are in Settings; the other page options (where progress shows, reasoning, tool calls, staggering) are still address parameters.
- Tasks and Files are placeholders.

## See Also
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
- [The Spark Mark: Choosing an Icon for an AI Chat](the-spark-mark-and-ai-icons.md)
