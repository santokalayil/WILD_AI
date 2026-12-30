// The ready-made AG-UI way with LangGraph, as the documentation describes it. We did not take it.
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
const events = ['RunStarted', 'StepStarted', 'TextMessage', 'ToolCall', 'StateSnapshot', 'StateDelta', 'Interrupt', 'Activity', 'Reasoning', 'Subagent', 'Custom', 'RunFinished']

return (
  <Frame name="AG-UI way" w={680} flex="col" gap={8} p={24} bg="#f8fafc" rounded={20}>
    <Frame name="Header" flex="col" gap={4} w="fill">
      <Text size={24} weight={700} color="#0f172a">The AG-UI way, with LangGraph</Text>
      <Text size={14} color="#475569" w="fill">The same path with a ready-made translator. The purple box is code you install, not code you write.</Text>
    </Frame>
    {box('Page', '#2563eb', '#eff6ff', 'The page', 'React, with an AG-UI client (usually CopilotKit) that understands the standard events.')}
    {arrow('POST: an AG-UI run request')}
    {box('Translator', '#7c3aed', '#f5f3ff', 'add_langgraph_fastapi_endpoint', 'A FastAPI route from the ag-ui-langgraph package. It reads what LangGraph streams and sends AG-UI events.', true)}
    {arrow('LangGraph stream')}
    {box('LangGraph', '#ea580c', '#fff7ed', 'The LangGraph agent', 'The model, the tools and the memory of the conversation. The same as ours.')}
    <Frame name="Events" w="fill" flex="col" gap={6} pt={6}>
      <Text size={13} weight={600} color="#475569">What streams back to the page: a standard set, grouped here</Text>
      <Frame flex="row" gap={6} wrap w="fill">
        {events.map((e) => (
          <Frame name={e} px={10} py={4} rounded={999} bg="#f5f3ff" stroke="#7c3aed" strokeWidth={1.5}>
            <Text size={12} weight={600} color="#7c3aed">{e}</Text>
          </Frame>
        ))}
      </Frame>
      <Text size={12} color="#64748b" w="fill">From the documentation. We use AG-UI, but not this package: we kept our own translator and added AG-UI output to it (ask_agent/ag_ui.py). Our page uses the official client without CopilotKit.</Text>
    </Frame>
  </Frame>
)
