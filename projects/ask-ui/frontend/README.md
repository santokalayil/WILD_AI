# ask-ui frontend

React page for ask-ui, built with Vite. See the [project README](../README.md) for how to run it.

- `src/session.ts`: the two interfaces a transport fills in (no React or A2UI imports). `src/agui.ts` is the transport: it talks AG-UI to the relay.
- `src/a2ui.ts`: creates the A2UI processor.
- `src/App.tsx`: the chat page.
