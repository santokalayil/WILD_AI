# Client bundles for ask-agent: design

Status: draft for approval. Not built. Written 2026-12-30.

## Intent and why

ask-agent is one codebase that should become a different product for each client, with only small changes: new prompt wording, different tools, different sub-agents, another model. The owner makes each switch before a client's server starts. Today the agent is built for one job (a customer and sales demo called SanAI), so changing the job means editing shared code.

The fix: each product is a **bundle**, a small folder that says what this agent is. The shared code stays the same for everyone. A bundle called `demo` switches on every feature, so it can be shown to clients and also serves as the showcase and the test bed.

## Goals

- Start the server with one bundle and get that client's agent. No edit to shared code to add a client.
- A bundle changes five things: the persona and prompt wording, which shared features are on, its own tools, its own sub-agents, the model.
- `demo` enables every shared feature and at least one example sub-agent, and a test makes sure it stays that way.
- A bundle can also use tools from **MCP servers**, and sub-agents that are **remote A2A agents**, next to its own Python tools and local sub-agents. Both kinds are kept simple in this first build (see "MCP tools and A2A sub-agents").
- A bad bundle fails at startup with a clear message (unknown feature, missing tool, bad sub-agent, unreachable server), not in the middle of a chat.

## Non-goals (for this build)

- Several bundles in one running server, or switching a bundle while it runs.
- A screen for editing bundles.
- Sub-agents on a remote Agent Protocol server (the kind Deep Agents calls `AsyncSubAgent`). The profile keeps a slot for it; the loader says "not built yet".
- MCP servers started from a command (stdio). Only servers reached by URL in this build.
- An A2A agent that asks the user for more input. In this build its message comes back to the main agent as text; mapping it to our questions is later work.
- Passing the trace identity on to A2A agents.
- Installable per-client Python packages (approach B below). We can move there later.
- Any change to the page (ask-ui) or to the AG-UI route.
- Who the user is. The user name and id keep coming from the server settings and later the sign-in.

## Anti-goals (a failure even if it works)

- A client bundle that quietly changes shared behaviour for other clients.
- The demo's made-up customers and sales leaking into a client's product.
- Real client bundles, prompts or data code ending up in this public repo.

## Constraints

- This repo is public. AGENTS.md forbids client or employer information in tracked files. So **only `demo` ships in the repo.** Real client bundles live outside it, and the server must load a bundle from a folder path.
- Python with `uv`, tests first, and the port and adapter split stays: the routes and the page must not know about bundles.
- The existing test suite (about 3,500 lines) must keep passing, now running against the `demo` bundle.
- Secrets stay in environment variables, never in a bundle file.
- New packages: `a2a-sdk` (1.4.1, Apache-2.0) and `langchain-mcp-adapters`. In a trial in a throwaway copy of the project the resolver found a working set, but with adapters 0.3.1, not 0.3.2: 0.3.2 asks for `mcp` below 2.0, and our model library (`litellm`, through `langchain-litellm[mcp]`) brings `mcp` 2.4.1. Not checked: whether adapters 0.3.1 really works with `mcp` 2.4.1 when run. The builder must check that first, before building on it. The fallback is to call the `mcp` client directly and wrap the tools ourselves.

## Approaches considered

| | Idea | Trade-off |
|---|---|---|
| **A (picked)** | A settings file per bundle switches shared features on by name. Prompt text, client-only tools and sub-agents sit in the same folder. | Easy to read and switch. Features and tools are named in one place. |
| B | Settings only; tools come from separate installable packages named by import path. | Cleaner for many clients, heavier to set up for the first few. |
| C | Each bundle is a Python function that returns the agent setup. | Most flexible, but a prompt change or sub-agent switch becomes a code edit, which is what we want to avoid. |

The owner picked A. If many clients later need their own installable code, B can replace how tools are found without changing the shared part.

## The design

### What a bundle is

```
<bundle folder>/
  profile.toml     the settings (below)
  prompt.md        the client's wording and rules, in plain text
  tools.py         client-only tools; exposes a list called TOOLS (may be absent)
  subagents/       one prompt file per sub-agent (optional)
```

`profile.toml` holds: `name` (the persona's name), `model`, `features` (a list of shared feature names), an optional `[widgets]` section (same keys as today's `widgets.toml`), any number of `[[mcp_servers]]` entries, and any number of `[[subagents]]` entries. A sub-agent has a `kind`: `local` (`name`, `description`, `prompt` file, `tools` by name, optional `model`), `a2a` (`name`, `description`, `url`) or `agent-protocol` (reserved, not built).

### What the shared code owns

A **feature registry** of named features. First set, taken from what exists today: `ask_user`, `charts`, `tables`, `stats`. Each feature brings its tool, its piece of the prompt, and its status label. Turning a feature off removes all three.

What moves out of the shared code into the `demo` bundle: the customer and sales tools and their fixtures, the `agent_name` and `user_name` tools, and the "SanAI" persona. The shared prompt pieces stop mentioning customers (two of them do today, as examples).

### How a bundle is chosen

One setting, `ASK_CLIENT_DIR`, holds the path of the bundle folder. If it is not set, the shipped `demo` bundle is used. The loader reads the folder once at startup and builds the agent from it.

### How the prompt is put together (my call)

Persona line from `profile.toml`, then the client's `prompt.md`, then the shared pieces for the enabled features. The per-turn step that adapts the prompt to what the page can draw (`PageSupport`) keeps working: it receives the assembled prompt instead of the fixed constant.

### Sub-agents (my call)

Sub-agents in `profile.toml` are passed to Deep Agents as declarative sub-agents (`name` and `description` are required there; the rest is optional). Today the agent hides Deep Agents' built-in file and sub-agent tools to save tokens (`hide_builtin_tools`). When a bundle has sub-agents, the hiding must leave the sub-agent tool visible. The `demo` bundle gets one small example sub-agent, so there is something to show.

### MCP tools and A2A sub-agents (my calls)

- **MCP:** each `[[mcp_servers]]` entry has `name`, `url`, `headers_env` (the names of environment variables that hold any auth headers, never the values) and `tools`, an **allow-list** of the tool names to use. No "allow all". The loader turns each allowed MCP tool into an ordinary agent tool, named `<server>_<tool>` so two servers cannot clash. Its status label is "Using <server>: <tool>…" unless the bundle gives a better one.
- **A2A:** an `a2a` sub-agent is wrapped so the main agent calls it like any sub-agent: it sends a task as text, and the remote agent's final text comes back. The loader reads the remote agent's card at startup to check it is there.
- **Outside input.** Replies from MCP tools and A2A agents are outside input, like any tool result today: they never change the rules, and the allow-list keeps a server from adding tools the owner did not choose.
- **Timeouts.** Every call to a server has a time limit, so a slow server cannot hang a chat.
- **`optional`.** Each MCP or A2A entry may say `optional = true`. If it cannot be reached at startup the agent starts without it and logs a warning. Without it, an unreachable server stops the start. The `demo` bundle marks its remote entries optional so it still starts with nothing else running.

### Checks at startup (my call)

The loader validates the profile (unknown feature, tool name not found, sub-agent naming a tool that does not exist, missing prompt file, an MCP tool in the allow-list that the server does not offer, an A2A agent whose card cannot be read) and stops with a message that names the bundle file and the problem.

## Tests

- All current tests keep passing against `demo`.
- New: a bundle loads from a path outside the repo; each kind of bad profile gives its clear error; turning a feature off removes its tool, prompt piece and label; a bundle with sub-agents keeps the sub-agent tool visible.
- New: a test that lists the registry's features and checks `demo` enables all of them, so the showcase cannot fall behind.
- New: tests use a small in-process fake MCP server and a fake A2A agent, so they need no network. They cover: an allowed MCP tool is callable, a tool outside the allow-list is not, an A2A sub-agent returns its text, an unreachable entry stops the start unless it is `optional`, and a slow server hits its time limit.
- The `demo` bundle's remote entries point at tiny example servers shipped for showing the feature (an MCP server and an A2A agent, run separately), and are `optional`.

## Left to the builder

- Folder and module names for the loader and the registry.
- How the settings file is parsed and checked (a Pydantic model is the likely choice).
- The order of the migration, so the suite stays green at every step. Suggestion: first add the loader with `demo` equal to today's behaviour, then move the customer and sales tools out, then add the sub-agent example.
- First checks before building MCP: that `langchain-mcp-adapters` works with `mcp` 2.4.1. First checks before building A2A: the current client API of `a2a-sdk` 1.4.1 (not read yet) and what the remote agent's reply looks like.
- Where the small example MCP server and A2A agent live, and how they are started for a demo.
- How a sub-agent's work shows in the status lines. The agent already streams nested runs; check how the labels look and keep them readable.
- The wiki: record the decisions and anything costly to find (for example the public-repo rule for client bundles), after the build.

## Open items

None that block the plan. One to confirm with the owner when the first real client arrives: where that client's bundle folder will live outside this repo.
