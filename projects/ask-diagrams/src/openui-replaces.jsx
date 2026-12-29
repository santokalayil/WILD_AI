// What OpenUI would replace in our stack: only the UI layer. Two columns, today and with OpenUI.
// The page (ask-ui, diagram/openui.ts) uses the size of this drawing, and its tests read the words in it.
const BLUE = '#2563eb'
const changed = (name, title, body) => (
  <Frame name={name} w="fill" flex="col" gap={3} p={12} bg="#fff7ed" rounded={14} stroke="#ea580c" strokeWidth={2}>
    <Text size={15} weight={700} color="#0f172a" w="fill">{title}</Text>
    <Text size={13} color="#334155" lineHeight={18} w="fill">{body}</Text>
  </Frame>
)
const same = (name, title, body) => (
  <Frame name={name} w="fill" flex="col" gap={3} p={12} bg="#ffffff" rounded={14} stroke="#94a3b8" strokeWidth={2}>
    <Text size={15} weight={700} color="#0f172a" w="fill">{title}</Text>
    <Text size={13} color="#64748b" lineHeight={18} w="fill">{body}</Text>
  </Frame>
)
const chip = (color, tint, label) => (
  <Frame flex="row" gap={6} items="center" px={10} py={4} rounded={999} bg={tint} stroke={color} strokeWidth={1.5}>
    <Text size={12} weight={600} color={color}>{label}</Text>
  </Frame>
)

return (
  <Frame name="What OpenUI would replace" w={680} flex="col" gap={10} p={24} bg="#f8fafc" rounded={20}>
    <Frame name="Header" flex="col" gap={4} w="fill">
      <Text size={24} weight={700} color="#0f172a">What OpenUI would replace</Text>
      <Text size={14} color="#475569" lineHeight={20} w="fill">Only the UI layer changes. The agent, the tools, the stream and the relay stay as they are.</Text>
    </Frame>
    <Frame name="Key" flex="row" gap={8} items="center" w="fill">
      {chip('#ea580c', '#fff7ed', 'Changes')}
      {chip('#64748b', '#ffffff', 'Stays')}
    </Frame>
    <Frame name="Columns" flex="row" gap={24} w="fill">
      <Frame name="Today" w="fill" flex="col" gap={10}>
        <Text size={18} weight={700} color="#7c3aed">Today: A2UI</Text>
        {changed('Page today', 'The page', 'Draws with @a2ui/react')}
        {same('ask-ui today', 'ask-ui', 'Unchanged: relays our own stream')}
        {changed('Layer today', 'A2UI layer in the agent', 'Our slim catalog, the A2UI Python SDK, and A2UI text from the model')}
        {same('Agent today', 'The agent', 'Unchanged: SanAgent, Deep Agents, LangGraph and the tools')}
        {same('Model today', 'The model', 'Unchanged: any model through LiteLLM')}
      </Frame>
      <Frame name="With OpenUI" w="fill" flex="col" gap={10}>
        <Text size={18} weight={700} color="#db2777">With OpenUI</Text>
        {changed('Page with', 'The page', 'Draws with @openuidev/react-lang')}
        {same('ask-ui with', 'ask-ui', 'Unchanged: relays our own stream')}
        {changed('Layer with', 'OpenUI layer in the agent', 'A component library, a generated prompt, and OpenUI Lang text from the model')}
        {same('Agent with', 'The agent', 'Unchanged: SanAgent, Deep Agents, LangGraph and the tools')}
        {same('Model with', 'The model', 'Unchanged: any model through LiteLLM')}
      </Frame>
    </Frame>
    <Text size={12} color="#64748b" lineHeight={17} w="fill">Also to redo: the widgets the page tells the agent it can draw, and the form that resumes from a click. From the documentation; we have not tried OpenUI.</Text>
  </Frame>
)
