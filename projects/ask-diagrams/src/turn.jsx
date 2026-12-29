const layers = {
  page: {name: 'Page', color: '#2563eb', tint: '#eff6ff'},
  ui: {name: 'ask-ui', color: '#0d9488', tint: '#f0fdfa'},
  agent: {name: 'ask-agent', color: '#7c3aed', tint: '#f5f3ff'},
  model: {name: 'Model', color: '#ea580c', tint: '#fff7ed'},
  trace: {name: 'LangSmith', color: '#16a34a', tint: '#f0fdf4'},
}

const steps = [
  {layer: 'page', title: 'You type or click', body: 'The page sends your words, your session id, and the kinds of widgets it can draw.'},
  {layer: 'ui', title: 'ask-ui passes it on', body: 'It forwards the request and streams the answer back as it arrives. It holds no model and no agent.'},
  {layer: 'agent', title: 'SanAgent gets ready', body: 'It cuts the prompt and the tool list down to what this page can draw, so it never offers a widget the page cannot show.'},
  {layer: 'model', title: 'The model decides', body: 'It reads the conversation, then picks: answer in text, call a tool, or ask you for a missing detail.'},
  {layer: 'agent', title: 'Tools run', body: 'Data tools look things up. Chart, table and number-card tools draw a widget, and the turn ends right after.'},
  {layer: 'agent', title: 'Missing a detail? It asks', body: 'A form is built in code and the run pauses. Your answer resumes it exactly where it stopped.'},
  {layer: 'page', title: 'The page draws it', body: 'Text and widgets stream in. An answered form is locked so it cannot be sent twice.'},
]

return (
  <Frame name="One turn, step by step" w={680} flex="col" gap={14} p={24} bg="#f8fafc" rounded={20}>
    <Frame name="Header" flex="col" gap={4} w="fill">
      <Text size={24} weight={700} color="#0f172a">One turn, step by step</Text>
      <Text size={14} color="#475569" w="fill">What happens between your message and the answer on screen. The color shows which part does the work.</Text>
    </Frame>
    <Frame name="Legend" flex="row" gap={8} wrap w="fill">
      {Object.values(layers).map((l) => (
        <Frame name={l.name} flex="row" gap={6} px={10} py={5} rounded={999} bg={l.tint} stroke={l.color} strokeWidth={1.5} items="center">
          <Frame w={10} h={10} rounded={5} bg={l.color} />
          <Text size={12} weight={600} color={l.color}>{l.name}</Text>
        </Frame>
      ))}
    </Frame>
    {steps.map((s, i) => {
      const l = layers[s.layer]
      return (
        <Frame name={`Step ${i + 1}`} w="fill" flex="row" gap={14} p={14} bg="#ffffff" rounded={14} stroke={l.color} strokeWidth={2} items="start">
          <Frame name="Number" w={34} h={34} rounded={17} bg={l.color} flex="row" justify="center" items="center">
            <Text size={16} weight={700} color="#ffffff">{String(i + 1)}</Text>
          </Frame>
          <Frame name="Words" flex="col" gap={5} w="fill">
            <Frame flex="row" gap={8} items="center" w="fill">
              <Text size={16} weight={700} color="#0f172a">{s.title}</Text>
              <Frame flex="row" px={8} py={2} rounded={999} bg={l.tint}>
                <Text size={11} weight={600} color={l.color}>{l.name}</Text>
              </Frame>
            </Frame>
            <Text size={14} color="#334155" lineHeight={20} w="fill">{s.body}</Text>
          </Frame>
        </Frame>
      )
    })}
    <Frame name="LangSmith note" w="fill" flex="row" gap={12} p={14} bg="#f0fdf4" rounded={14} stroke="#16a34a" strokeWidth={2} strokeDash="6 4" items="start">
      <Frame w={34} h={34} rounded={17} bg="#16a34a" flex="row" justify="center" items="center">
        <Text size={16} weight={700} color="#ffffff">+</Text>
      </Frame>
      <Frame flex="col" gap={5} w="fill">
        <Text size={16} weight={700} color="#14532d">Behind every step: LangSmith</Text>
        <Text size={14} color="#334155" lineHeight={20} w="fill">When tracing is on, each turn is recorded: your session id groups the conversation into one thread, every turn is one run, and the user id rides along in the metadata.</Text>
      </Frame>
    </Frame>
  </Frame>
)
