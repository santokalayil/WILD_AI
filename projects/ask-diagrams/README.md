# ask-diagrams

Draws this workspace's architecture diagrams with [OpenPencil](https://github.com/open-pencil/open-pencil) and exports them as SVG. It is build-time only and shares no code with `ask-agent` or `ask-ui`: it reads diagram sources from `src/` (Mermaid flowcharts and OpenPencil design JSX) and writes SVG files into a folder you name.

## Use it

Needs Node 22.12 or later (OpenPencil's requirement).

```bash
./commands.sh install                 # installs the OpenPencil CLI into node_modules
./commands.sh build ./out             # draws every src/*.mmd into ./out/<name>.svg
./commands.sh to-ask-ui               # same, straight into ask-ui's public folder
./commands.sh test                    # builds into a temporary folder and checks the SVGs
```

`build` needs an output folder on purpose, so it never writes into another project by itself. `to-ask-ui` is the one place that names ask-ui; after it, rebuild ask-ui's page (`./commands.sh build` there). The SVG that ask-ui shows is checked in over there, so building ask-ui does not need this project.

## How it works

For each source the script makes an empty OpenPencil document (from a one-pixel HTML file), draws the source into it, exports an SVG, and adds sans-serif fallbacks to the font name. OpenPencil is limited to a scratch folder with `OPENPENCIL_MCP_ROOT`.

- `src/<name>.mmd` is a Mermaid flowchart, drawn with the `import_mermaid` tool. Good for boxes and arrows (`architecture.mmd`).
- `src/<name>.jsx` is OpenPencil design JSX (`Frame`, `Text`, colors, rounded cards), drawn with the `render` tool. Good for an explanation with color and layout (`turn.jsx`). It is a function body that ends in `return (<Frame>...</Frame>)`. OpenPencil's own guide for this JSX is the skill's `get_authoring_reference` tool; in headless mode, read upstream's `design-authoring.md`.

To add a diagram, add a file to `src/`; the script builds every `.mmd` and `.jsx` there.

## Known limits

- Mermaid `subgraph` blocks fail in OpenPencil 0.19 (an ELK layout error), so diagrams are flat boxes.
- Only `flowchart` and `graph` Mermaid diagrams are supported by `import_mermaid`.
- `npm audit` reports high-severity issues from OpenPencil's own dependencies (`pptxgenjs` and `image-size`). They only run here, on our own Mermaid files. Do not run `npm audit fix --force`.
