# A2UI Versions and Renderers: What Runs Where

> Sources: A2UI project documentation (ecosystem renderers page, SDKs page, v1.0 specification page, v0.9.1 specification page), a pull request discussion about a React Native renderer, the google/a2ui README and a CopilotKit post (2026-11-11), all collected 2026-12-25
> Raw: [CopilotKit generative UI docs (excerpts)](../../raw/agent-building/copilotkit-generative-ui-docs.md); [Community renderers page](../../raw/agent-building/a2ui-community-renderers.md); [SDKs page](../../raw/agent-building/a2ui-sdks-official-renderers.md); [React Native pull request](../../raw/agent-building/a2ui-pr-430-react-native-renderer.md); [Which version is current](../../raw/agent-building/a2ui-which-version-is-current.md); [v1.0 protocol specification](../../raw/agent-building/a2ui-v1-0-protocol-specification.md)
> Updated: 2026-12-28

## Overview
Our agent speaks A2UI v1.0, and the page uses the official React renderer, which lists v1.0. Mobile is the sticking point. React Native has no official renderer, and the one community React Native renderer on the ecosystem page lists only `v0.8`. This article records which renderers speak which version, so the mobile choice is not made blind later. The ecosystem page is a snapshot; its cache date was 2026-12-24.

## Which version is current
> **Status: Disputed**
> The v0.9.1 specification page says new projects should target v1.0, "the current version". The README of the google/a2ui repository says the current production release is v0.9.1 and calls v1.0 a release candidate. A CopilotKit post dated November 11, 2026 says A2UI 1.0 is the first stable version. We follow the specification page and the launch post. The README looks like the older of the pages, but that is our reading, not something the sources say.
>
> CopilotKit's own integration docs (collected 2026-12-28) say the same thing from the other side: its support table is for A2UI 1.0 "as of spec revision `cbaa5ee` (October 2026)" and "upstream still calls 1.0 a candidate", and its standard components render DOM, so React Native has no standard catalog yet.

## Official renderers and the versions they list
| Framework | Package | Versions listed |
|---|---|---|
| React | `@a2ui/react` | v0.8, v0.9.1, v1.0 |
| Lit | `@a2ui/lit` | v0.8, v0.9.1, v1.0 |
| Angular | `@a2ui/angular` | v0.8, v0.9.1, v1.0 |
| Flutter | `a2ui_flutter` | v0.9.1, v1.0 |
| SwiftUI | `A2UISwiftUIBasicCatalogSwiftUI` | v0.9.1, v1.0 |
| Jetpack Compose | `androidx.a2ui.composematerial3-a2ui` | v0.9.1 |

The table has no React Native row. On the web, `@a2ui/web_core` holds the shared basic catalog that React, Lit and Angular use.

## React Native
- The community renderer `a2ui-react-native` is listed as active, for iOS and Android from one TypeScript codebase, and lists `v0.8`.
- A pull request that offered a React Native renderer to the main repository was closed. The maintainers said React Native is a separate effort from React on the web, that the core team likely could not give regular reviews or maintenance for it, and that a standalone repository linked from the docs was easier. When they closed it, they said the repository layout had changed so much that it would need substantial rework, and pointed to the community listing.
- v1.0 renamed the wire envelopes to `agent_to_renderer` and `renderer_to_agent`, among other changes. The sources do not say whether a v0.8 renderer can read v1.0 messages. The rename suggests it cannot, so treat a `v0.8` renderer as unable to draw what our agent sends until tested.

## Mobile options that list v1.0
- Official: Flutter and SwiftUI.
- Community: `a2ui-compose`, a Compose Multiplatform renderer for Android, iOS, desktop, macOS and the web, lists `v1.0`.
- Different framework: Vercel's `json-render` supports React Native and has an A2UI adapter, but it uses its own JSON schema. We have not tried it.

## What we decided
Web first, with the official React renderer on v1.0, because the agent sends v1.0 only. When a mobile app is needed, pick a renderer that states v1.0 support (Flutter, SwiftUI or the Compose Multiplatform one), or write a React Native renderer on top of `@a2ui/web_core`. Reusing `web_core` is our guess; the sources do not say it works. The listing rules ask every project to state its supported protocol versions, so check the ecosystem page again before choosing.

## See Also
- [A2UI: Showing UI from an Agent](a2ui-for-agents.md)
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
