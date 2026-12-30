// Our old way: the path of a turn until 2026-12-30, and where our own translator sat.
const box = (name, color, tint, title, body, strong) => (
  <Frame name={name} w="fill" flex="col" gap={4} p={14} bg={strong ? tint : '#ffffff'} rounded={14} stroke={color} strokeWidth={strong ? 3 : 2}>
    <Text size={16} weight={700} color="#0f172a" w="fill">{title}</Text>
    <Text size={14} color="#334155" lineHeight={20} w="fill">{body}</Text>
  </Frame>
)
const arrow = (label) => (
  <Frame name="Arrow" w="fill" flex="row" gap={8} justify="center" items="center">
    <Text size={18} weight={700} color="#94a3b8">↓</Text>
    <Text size={12} color="#64748b">{label}</Text>
  </Frame>
)
const events = ['status', 'text_delta', 'text', 'a2ui', 'error', 'done']

return (
  <Frame name="Our old way" w={680} flex="col" gap={8} p={24} bg="#f8fafc" rounded={20}>
    <Frame name="Header" flex="col" gap={4} w="fill">
      <Text size={24} weight={700} color="#0f172a">Our old way</Text>
      <Text size={14} color="#475569" w="fill">The path of one turn until 2026-12-30. The purple box is our own translator of six events.</Text>
    </Frame>
    {box('Page', '#2563eb', '#eff6ff', 'The page', 'React, with the A2UI renderer that draws widgets.')}
    {arrow('POST /turn')}
    {box('ask-ui', '#0d9488', '#f0fdfa', 'ask-ui', 'Passes the request on and streams the answer back. Holds no agent.')}
    {arrow('POST /turn, answered as a stream of events')}
    {box('Translator', '#7c3aed', '#f5f3ff', 'ask-agent: SanAgent and stream.py', 'Our translator. It reads what LangGraph streams and turns it into the few events we made up.', true)}
    {arrow('graph.astream: messages, updates, tasks, custom')}
    {box('LangGraph', '#ea580c', '#fff7ed', 'The Deep Agent on LangGraph', 'The model, the tools and the memory of the conversation.')}
    <Frame name="Events" w="fill" flex="col" gap={6} pt={6}>
      <Text size={13} weight={600} color="#475569">What streams back to the page</Text>
      <Frame flex="row" gap={6} wrap w="fill">
        {events.map((e) => (
          <Frame name={e} px={10} py={4} rounded={999} bg="#f5f3ff" stroke="#7c3aed" strokeWidth={1.5}>
            <Text size={12} weight={600} color="#7c3aed">{e}</Text>
          </Frame>
        ))}
      </Frame>
      <Text size={12} color="#64748b" w="fill">Retired on 2026-12-30. The page and the agent now speak AG-UI.</Text>
    </Frame>
  </Frame>
)
