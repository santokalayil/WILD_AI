// The four protocols, what each one connects, and where each sits on the picture.
//
// The picture is drawn by OpenPencil from ask-diagrams/src/protocols.jsx. As with the comparison, its SVG has no
// ids on shapes, so the drawing uses fixed positions and the page lays a spotlight and a button over each band at
// the same place, as a percentage so it still fits when the picture is scaled. protocols.test.ts reads the
// checked-in SVG to make sure the size and the words match.
//
// The protocol facts come from the AG-UI, A2A and A2UI documentation (see the wiki article on the protocol map).
// The "In our stack" notes come from our own code: they say what ask-agent and ask-ui do today.

export const WIDTH = 680;
export const HEIGHT = 596;

export type ProtocolId = 'all' | 'agui' | 'a2ui' | 'a2a' | 'mcp';
export type RegionId = Exclude<ProtocolId, 'all'>;

export type Protocol = {
  id: ProtocolId;
  label: string; // on the button
  name: string; // written in the drawing
  band: string; // the words next to the name in the drawing
  connects: string;
  carries: string;
  useNote: string;
  used: boolean | null; // null for the overview
  rides?: readonly {on: string; how: string}[]; // only A2UI: how it travels inside each of the others
};

// Plain words in every text: no quote marks or angle brackets, so the page and the tests can compare them as they are.
export const PROTOCOLS: readonly Protocol[] = [
  {
    id: 'all',
    label: 'Overview',
    name: 'Overview',
    band: '',
    connects: 'Four protocols, four different jobs. They are not a chain: A2UI does not sit under AG-UI. It is the thing that gets written, and it rides inside the others.',
    carries: 'Pick a protocol to light up where it sits on the picture.',
    useNote: 'AG-UI and A2UI are used in our stack today. A2A and MCP are drawn so you can see where they would go.',
    used: null,
  },
  {
    id: 'agui',
    label: 'AG-UI',
    name: 'AG-UI',
    band: 'Agent and the user app',
    connects: 'The agent and the app the user looks at.',
    carries: 'A live stream of events: words as they are written, tool calls, state, and the questions the agent asks the user.',
    useNote: 'Used. The page reads it with @ag-ui/client, with no CopilotKit, and ask-agent sends it. The relay in ask-ui passes it through unchanged.',
    used: true,
  },
  {
    id: 'a2ui',
    label: 'A2UI',
    name: 'A2UI',
    band: 'The UI the agent writes',
    connects: 'What the agent wants the user to see.',
    carries: 'A description of a screen as plain data: forms, charts and tables. It travels inside AG-UI, A2A, MCP or any other transport.',
    useNote: 'Used. The agent writes it and the page draws it. It travels inside AG-UI as ACTIVITY_SNAPSHOT events.',
    used: true,
    // From the A2UI agent integration guide and the A2UI over MCP guide (see the wiki article on the protocol map).
    rides: [
      {
        on: 'AG-UI',
        how: 'As an ACTIVITY_SNAPSHOT event of type a2ui-surface, with the A2UI operations inside it. CopilotKit can send and read it, but it is not the only way. The example found is for version 0.9.',
      },
      {
        on: 'A2A',
        how: 'Sent as data parts of type application/a2ui+json. The agent announces A2UI on its agent card, and both sides agree on it for each request.',
      },
      {
        on: 'MCP',
        how: 'The layout is kept as a resource at an a2ui:// address. A tool call returns only the new data, plus a text summary for hosts that cannot draw UI.',
      },
    ],
  },
  {
    id: 'a2a',
    label: 'A2A',
    name: 'A2A',
    band: 'Agent and other agents',
    connects: 'One agent and another agent, for example an orchestrator and its sub-agents.',
    carries: 'Tasks handed down and results handed back. A sub-agent can also send an A2UI screen up, and the orchestrator passes it on to the page.',
    useNote: 'Not used. Our sub-agents run inside the same program as part of Deep Agents, so no network protocol is needed yet.',
    used: false,
  },
  {
    id: 'mcp',
    label: 'MCP',
    name: 'MCP',
    band: 'Agent and its tools',
    connects: 'One agent and its own tools and data.',
    carries: 'The list of tools, the calls to them and their results. Every agent uses it for what it can reach.',
    useNote: 'Not used. Our tools are plain local functions, not an MCP server.',
    used: false,
  },
];

export type Region = {x: number; y: number; w: number; h: number};

// Where each protocol band is drawn, in pixels of the drawing.
export const REGIONS: Record<RegionId, Region> = {
  agui: {x: 24, y: 196, w: 632, h: 64},
  a2a: {x: 24, y: 348, w: 304, h: 64},
  mcp: {x: 352, y: 348, w: 304, h: 64},
  a2ui: {x: 24, y: 500, w: 632, h: 72},
};

export const REGION_IDS = Object.keys(REGIONS) as RegionId[];

const pct = (pixels: number, of: number) => `${(pixels / of) * 100}%`;

/** Where the band of protocol `id` sits over the picture, as CSS percentages of the picture. */
export function regionBox(id: RegionId) {
  const r = REGIONS[id];
  return {left: pct(r.x, WIDTH), top: pct(r.y, HEIGHT), width: pct(r.w, WIDTH), height: pct(r.h, HEIGHT)};
}
