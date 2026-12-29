// OpenUI against A2UI in the benchmark run by Thesys, the maker of OpenUI. Six rows, a bar for each format.
// The page (ask-ui, diagram/openui.ts) lays a button over each row, so these numbers must match it:
// the drawing is 680 wide and 742 high, padding 24, gap 10 between blocks, the first row starts at y=126
// and every row is 84 high. The jobs, units and values are also checked by the page's tests.
const PINK = '#db2777'
const PURPLE = '#7c3aed'
const BAR = 240 // the longer bar of a row, in pixels; the shorter one is scaled from it

const verdictColor = { openui: PINK, close: '#64748b', caution: '#ea580c' }

const rows = [
  { job: 'Valid output', unit: 'share of tries that were valid', verdict: 'close', o: ['96.9%', 96.9], a: ['95.6%', 95.6] },
  { job: 'Blank screens', unit: 'of 1,104 runs, fewer is better', verdict: 'openui', o: ['1 of 1,104', 1], a: ['37 of 1,104', 37] },
  { job: 'System prompt size', unit: 'tokens, fewer is better', verdict: 'openui', o: ['5,031', 5031], a: ['12,610', 12610] },
  { job: 'Output per screen', unit: 'tokens written for one screen', verdict: 'openui', o: ['1,362', 1362], a: ['2,823', 2823] },
  { job: 'Cost per 46 screens', unit: 'GPT-5.6 Sol, in dollars', verdict: 'openui', o: ['$3.08', 3.08], a: ['$6.84', 6.84] },
  { job: 'Who ran it', unit: 'and how it was scored', verdict: 'caution' },
]

const bar = (name, color, [label, value], max) => (
  <Frame name={name} flex="row" gap={8} items="center" w="fill">
    <Frame w={52} flex="col"><Text size={12} weight={600} color={color}>{name}</Text></Frame>
    <Frame w={Math.max(6, Math.round((BAR * value) / max))} h={12} rounded={6} bg={color} />
    <Text size={13} weight={700} color="#0f172a">{label}</Text>
  </Frame>
)

return (
  <Frame name="OpenUI against A2UI" w={680} flex="col" gap={10} p={24} bg="#f8fafc" rounded={20}>
    <Frame name="Header" h={56} flex="col" gap={4} w="fill">
      <Text size={24} weight={700} color="#0f172a">OpenUI against A2UI</Text>
      <Text size={14} color="#475569" w="fill">The benchmark run by Thesys, the maker of OpenUI.</Text>
    </Frame>
    <Frame name="Key" h={26} flex="row" gap={14} w="fill" items="center" px={14}>
      <Frame flex="row" gap={6} items="center"><Frame w={10} h={10} rounded={5} bg={PINK} /><Text size={12} color="#475569">OpenUI</Text></Frame>
      <Frame flex="row" gap={6} items="center"><Frame w={10} h={10} rounded={5} bg={PURPLE} /><Text size={12} color="#475569">A2UI</Text></Frame>
      <Text size={12} color="#64748b" w="fill">Border: pink OpenUI ahead, grey about even, orange read with care</Text>
    </Frame>
    {rows.map((r) => (
      <Frame name={r.job} h={84} w="fill" flex="row" gap={12} px={14} bg="#ffffff" rounded={14} stroke={verdictColor[r.verdict]} strokeWidth={2} items="center">
        <Frame w={190} flex="col" gap={2}>
          <Text size={15} weight={700} color="#0f172a" w="fill">{r.job}</Text>
          <Text size={12} color="#64748b" w="fill">{r.unit}</Text>
        </Frame>
        {r.o ? (
          <Frame w="fill" flex="col" gap={8}>
            {bar('OpenUI', PINK, r.o, Math.max(r.o[1], r.a[1]))}
            {bar('A2UI', PURPLE, r.a, Math.max(r.o[1], r.a[1]))}
          </Frame>
        ) : (
          <Frame w="fill" flex="col">
            <Text size={13} color="#334155" lineHeight={19} w="fill">Run by Thesys, scored with its own parser.</Text>
          </Frame>
        )}
      </Frame>
    ))}
    <Frame name="Footer" h={28} w="fill" flex="col" justify="center">
      <Text size={12} color="#64748b" w="fill">6 models, 46 briefs, 1,104 runs per format. Bars start at zero.</Text>
    </Frame>
  </Frame>
)
