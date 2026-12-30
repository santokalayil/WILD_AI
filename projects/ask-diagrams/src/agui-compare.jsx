// Same job, side by side: what AG-UI sends and what our old stream sent for each moment of a turn.
// The page (ask-ui, diagram/compare.ts) lays a button over each row, so these numbers must match it:
// the drawing is 680 wide and 834 high, padding 24, gap 10 between blocks, the first row starts at y=126
// and every row is 72 high. The words in the first column are also used by the page's tests.
const verdicts = {
  same: {label: 'Same idea', color: '#16a34a', tint: '#f0fdf4'},
  different: {label: 'Different way', color: '#2563eb', tint: '#eff6ff'},
  adds: {label: 'AG-UI adds', color: '#ea580c', tint: '#fff7ed'},
}

const rows = [
  {job: 'Run ends or fails', verdict: 'same', agui: 'RunFinished, RunError', ours: 'done, error'},
  {job: 'Words as they are written', verdict: 'same', agui: 'TextMessageStart, Content, End', ours: 'text_delta (an id and a piece of text)'},
  {job: 'A tool is running', verdict: 'different', agui: 'ToolCall events, sent raw to the page', ours: 'A status line built on the server'},
  {job: 'A model step starts', verdict: 'same', agui: 'StepStarted, StepFinished', ours: 'A Thinking… status'},
  {job: 'Progress a tool reports', verdict: 'same', agui: 'A Custom event', ours: 'report_progress, shown as a status line'},
  {job: 'Asking the user', verdict: 'different', agui: 'Standard interrupts, with approve-with-edits', ours: 'An ask_user form, resumed by a button click'},
  {job: 'Agent state on the page', verdict: 'adds', agui: 'StateSnapshot, StateDelta', ours: 'None: state stays on the server'},
  {job: 'Reasoning and subagents', verdict: 'adds', agui: 'Reasoning events, Subagent events', ours: 'Not sent'},
]

return (
  <Frame name="Same job, side by side" w={680} flex="col" gap={10} p={24} bg="#f8fafc" rounded={20}>
    <Frame name="Header" h={56} flex="col" gap={4} w="fill">
      <Text size={24} weight={700} color="#0f172a">Same job, side by side</Text>
      <Text size={14} color="#475569" w="fill">What AG-UI sends and what our old stream sent. We now send AG-UI.</Text>
    </Frame>
    <Frame name="Columns" h={26} flex="row" gap={12} w="fill" items="center" px={14}>
      <Frame w={150} flex="col"><Text size={12} weight={700} color="#64748b">MOMENT</Text></Frame>
      <Frame w="fill" flex="col"><Text size={12} weight={700} color="#7c3aed" w="fill">AG-UI SENDS</Text></Frame>
      <Frame w="fill" flex="col"><Text size={12} weight={700} color="#0d9488" w="fill">OUR OLD STREAM SENT</Text></Frame>
    </Frame>
    {rows.map((r) => {
      const v = verdicts[r.verdict]
      return (
        <Frame name={r.job} h={72} w="fill" flex="row" gap={12} px={14} bg="#ffffff" rounded={14} stroke={v.color} strokeWidth={2} items="center">
          <Frame w={150} flex="col" gap={6}>
            <Text size={14} weight={700} color="#0f172a" w="fill">{r.job}</Text>
            <Frame flex="row" px={8} py={2} rounded={999} bg={v.tint}>
              <Text size={11} weight={600} color={v.color}>{v.label}</Text>
            </Frame>
          </Frame>
          <Frame w="fill" flex="col" justify="center"><Text size={13} color="#334155" lineHeight={18} w="fill">{r.agui}</Text></Frame>
          <Frame w="fill" flex="col" justify="center"><Text size={13} color="#334155" lineHeight={18} w="fill">{r.ours}</Text></Frame>
        </Frame>
      )
    })}
    <Frame name="Legend" h={28} flex="row" gap={8} w="fill" items="center">
      {Object.values(verdicts).map((v) => (
        <Frame name={v.label} flex="row" gap={6} px={10} py={5} rounded={999} bg={v.tint} stroke={v.color} strokeWidth={1.5} items="center">
          <Frame w={10} h={10} rounded={5} bg={v.color} />
          <Text size={12} weight={600} color={v.color}>{v.label}</Text>
        </Frame>
      ))}
    </Frame>
  </Frame>
)
