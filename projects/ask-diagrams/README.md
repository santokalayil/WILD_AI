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
- **`image-size` override.** OpenPencil's CLI exports PowerPoint files through `pptxgenjs`, which pins `image-size` to the 1.x line. Two advisories (GHSA-5p2g-fcmc-qvqq and GHSA-w3rx-r6r6-pgpr, denial of service through an infinite loop in the JXL, HEIF and ICNS parsers) cover every 1.x release and everything up to 2.0.2, and 1.x has no fix. Upstream says `pptxgenjs` never calls it (PptxGenJS issue 1474, with a pull request, 1473, to drop it). `package.json` therefore has `"overrides": {"image-size": "^2.4.0"}`, and `npm audit` reports 0 vulnerabilities. It works for anyone who clones this repo and runs `npm install` here, because the override and the lockfile are committed; it does **not** carry over to a project that installs `@open-pencil/cli` itself, since npm only reads overrides from the project doing the install. `tests/smoke.sh` fails if an `image-size` 1.x comes back. Remove the override once `pptxgenjs` releases without the dependency. Do not run `npm audit fix --force`.
