// Where the four protocols sit. Not a chain: three links (AG-UI, A2A, MCP) and one payload (A2UI) that rides inside them.
// Every box has a fixed height so the page can put a spotlight over each protocol band (see ask-ui diagram/protocols.ts).
const actor = (name, title, body) => (
  <Frame name={name} h={64} w="fill" flex="col" gap={2} px={14} justify="center" bg="#ffffff" rounded={14} stroke="#94a3b8" strokeWidth={2}>
    <Text size={16} weight={700} color="#0f172a" w="fill">{title}</Text>
    <Text size={13} color="#475569" w="fill">{body}</Text>
  </Frame>
)
const band = (id, h, color, tint, name, words) => (
  <Frame name={id} h={h} w="fill" flex="row" gap={12} px={14} items="center" bg={tint} rounded={14} stroke={color} strokeWidth={2}>
    <Text size={20} weight={700} color={color}>{name}</Text>
    <Text size={14} color="#334155" w="fill">{words}</Text>
  </Frame>
)

return (
  <Frame name="Protocols" w={680} flex="col" gap={12} p={24} bg="#f8fafc" rounded={20}>
    <Frame name="Header" h={84} flex="col" gap={4} w="fill">
      <Text size={24} weight={700} color="#0f172a">Where the protocols sit</Text>
      <Text size={14} color="#475569" w="fill" lineHeight={20}>Boxes are the parts of an agent app. Coloured bands are the protocols that link them. A2UI is not a link: it is what gets written, and it rides inside the others.</Text>
    </Frame>
    {actor('Page', 'The page', 'What the user looks at and clicks')}
    {band('AG-UI', 64, '#2563eb', '#eff6ff', 'AG-UI', 'Agent and the user app')}
    {actor('Orchestrator', 'The orchestrator agent', 'Plans the work and talks to the user')}
    <Frame name="Below" h={140} w="fill" flex="row" gap={24}>
      <Frame name="Left" w="fill" flex="col" gap={12}>
        {band('A2A', 64, '#ea580c', '#fff7ed', 'A2A', 'Agent and other agents')}
        {actor('Sub-agents', 'Sub-agents', 'Specialists the orchestrator asks')}
      </Frame>
      <Frame name="Right" w="fill" flex="col" gap={12}>
        {band('MCP', 64, '#0d9488', '#f0fdfa', 'MCP', 'Agent and its tools')}
        {actor('Tools', 'Tools and data', 'Files, search, databases, services')}
      </Frame>
    </Frame>
    <Frame name="A2UI" h={72} w="fill" flex="col" gap={2} px={14} justify="center" bg="#f5f3ff" rounded={14} stroke="#7c3aed" strokeWidth={2} strokeDash={[6, 4]}>
      <Frame flex="row" gap={12} items="center" w="fill">
        <Text size={20} weight={700} color="#7c3aed">A2UI</Text>
        <Text size={14} color="#334155" w="fill">The UI the agent writes</Text>
      </Frame>
      <Text size={12} color="#64748b" w="fill">Rides inside AG-UI, A2A or MCP. Never a link of its own.</Text>
    </Frame>
  </Frame>
)
