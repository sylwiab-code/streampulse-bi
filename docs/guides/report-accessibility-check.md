# How to Check a Power BI Report for Accessibility

A step-by-step check for keyboard, screen reader, contrast, and colour, for any Power BI report. Power BI has no built-in accessibility checker, so part of this check is manual. Run it before merging a report change, on every changed page. The rules the reports must meet are in [docs/standards/report-design.md](../standards/report-design.md#accessibility); this guide is how to verify them.

Plan about 5 minutes per page the first time, less once you know the keys.

## What Is Checked Automatically

Run these first; they catch the mechanical problems, so the manual pass can focus on what only a person can judge.

| Check | Tool | Command |
|---|---|---|
| Alt text on every visual (except text boxes), titles on charts and tables, a tab order on every visual, no colours outside the theme, no drop shadows | Fab Inspector | `uv run python semantic/powerbi/run_inspector.py` |
| Text contrast at least 4.5:1, chart marks at least 3:1 against their backgrounds (WCAG 2.1, 1.4.3 and 1.4.11) | pytest | `uv run pytest tests/powerbi` |

What the tools cannot tell you: whether the tab order follows the reading order, whether the alt text and titles make sense when read aloud, whether everything works with the keyboard, and whether the page stays usable in high contrast and for colour vision deficiency. That is the manual pass below.

## Prepare

1. Close Power BI Desktop (without saving if you have not changed anything).
2. Start the screen reader **before** opening Desktop; Microsoft recommends this order. For Windows Narrator: **Win + Ctrl + Enter** starts and stops it.
3. Turn scan mode off: **Caps Lock + Space** in Narrator ("Scan off"). Leave it off while reading reports.
4. Open the report and close the Filters, Visualizations, and Data panes, so that only the page remains.
5. Open a note for the results: one line per page (see [Record the Result](#record-the-result)).

## 1. Tab Order

**View** > **Selection** pane > **Tab order**. On every page the order should follow the reading order, top to bottom and left to right: page title, slicers, card row, then each row of visuals from left to right. Decorative shapes and images are removed from the tab order (select their number).

Moving a visual on the canvas does not change its tab order, so recheck pages whose layout changed. When you edit PBIR by hand: Desktop tabs from the highest `position.tabOrder` value down, so the first visual in reading order gets the highest number.

## 2. Keyboard

Without the mouse, on every page:

| Step | Keys | Pass when |
|---|---|---|
| Reach the page | **Ctrl + F6** (repeat) | Focus moves between the page tabs and the page |
| Move between visuals | **Tab** / **Shift + Tab** | Every visual is reached, in reading order, and none is skipped |
| Enter a visual | **Ctrl + Right Arrow**, then **Tab** through its areas (plot area, axis, legend), **Enter** to go into one | Data points can be reached |
| Move through data points | **Tab**; **Up/Down Arrow** for another series | Each point can be reached |
| Select a data point | **Enter** or **Space** (**Ctrl + Enter** adds to the selection) | Other visuals filter or highlight as with the mouse |
| Leave a layer or visual | **Esc** | Focus returns one level up |
| Show the data as a table | **Alt + Shift + F11**, **Esc** to close | The table is readable and in a sensible sort order |
| Slicers | **Enter**, **Up/Down Arrow**, **Home/End**, **Space** to select | Every slicer can be changed |
| Tooltips | **Ctrl + H** on a data point | The tooltip appears |
| Context menu, drillthrough | **Shift + F10** on a data point | The menu opens, and drillthrough reaches its target page (Microsoft does not document keyboard drillthrough; note whether it works) |
| Visual header (sort, export, focus mode) | **Alt + Shift + F10** | The header menu can be used |
| Change page | **Ctrl + F6** to the page tabs, **Arrow keys**, **Enter** | The page opens |
| All shortcuts | **Shift + ?** | The shortcut list opens |

## 3. Screen Reader

Repeat the **Tab** path of step 2 with Narrator on, and listen:

- Each visual is announced with its type, its title, and its alt text. The alt text says what the visual shows, not how it looks, and is not cut off (at most 250 characters).
- Titles and labels have no unexplained jargon or abbreviations.
- Card values are read out.
- Nothing important is silent: screen readers cannot read report tooltips, so a tooltip must never be the only place where a piece of information appears.
- In the **Alt + Shift + F11** table, Narrator has some limits; turning scan mode on (**Caps Lock + Space**) inside the table gives you the screen reader's table keys.

## 4. High Contrast

1. Turn on a Windows contrast theme: **Left Alt + Left Shift + Print Screen**, or **Settings** > **Accessibility** > **Contrast themes**. Power BI Desktop picks it up by itself.
2. On every page: text, axes, and data points stay visible, and series remain distinguishable by their legend, labels, or markers.
3. Turn the contrast theme off again with the same keys.

## 5. Colour Vision and Low Vision

- **Colour vision deficiency:** turn on a Windows colour filter (**Settings** > **Accessibility** > **Color filters**, for example red-green) and check that no information depends on colour alone: series still have a legend or labels, gains and losses are still told apart (in this project by blue and orange, never green and red). Turn the filter off afterwards.
- **Low vision:** zoom the page to 200 % (or squint at it, or lower the screen brightness) and check that the titles and the main numbers stay readable.

## 6. Interactions That Need Care

- **Bookmarks** used for navigation must work with the keyboard; this project has none.
- **Drillthrough and tooltip pages** are reached as above; their own visuals need alt text and titles like any page.
- **Auto-playing** content (video, animation) is not used.

## Record the Result

Put the result in the pull request description, one line per page and one for high contrast and colour:

```
Accessibility walkthrough (keyboard, Narrator, high contrast, colour filter) on <date>:
- <Report> / <Page>: OK
- <Report> / <Page>: tab order: <visual> comes before <visual>
- High contrast: OK
- Colour filter (red-green): OK
```

Every finding gets fixed in the same pull request, or gets a short reason why it is accepted.

## References

- Microsoft Learn: [Design accessible reports](https://learn.microsoft.com/power-bi/create-reports/desktop-accessibility-creating-reports), [Use accessibility tools to view reports](https://learn.microsoft.com/power-bi/explore-reports/desktop-accessibility-consuming-tools), [Keyboard shortcuts in Power BI Desktop](https://learn.microsoft.com/power-bi/create-reports/desktop-accessibility-keyboard-shortcuts).
- [WCAG 2.1](https://www.w3.org/TR/WCAG21/): 1.4.1 Use of colour, 1.4.3 Contrast (minimum), 1.4.11 Non-text contrast, 2.1.1 Keyboard, 2.4.3 Focus order.
