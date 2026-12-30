import {useState} from 'react';

import {PROTOCOLS, REGION_IDS, regionBox, type ProtocolId} from './protocols';

// A picture, drawn by OpenPencil (see ask-diagrams), of where AG-UI, A2UI, A2A and MCP sit. Choose a protocol with
// a button or by clicking its band: the rest of the picture is dimmed and a few plain words say what the protocol
// connects, what travels over it, and whether we use it. It does not know about the chat or the agent.
type Props = {initial?: ProtocolId};

const ALT =
  'A page at the top, linked by AG-UI to an orchestrator agent. Below the orchestrator, A2A links it to sub-agents on the left and MCP links it to tools and data on the right. At the bottom, A2UI is drawn as the UI the agent writes, riding inside AG-UI, A2A or MCP instead of being a link of its own.';

export function ProtocolMap({initial = 'all'}: Props) {
  const [chosen, setChosen] = useState<ProtocolId>(initial);
  const current = PROTOCOLS.find((p) => p.id === chosen) ?? PROTOCOLS[0];

  return (
    <div className="agui protocols">
      <div className="seg" role="group" aria-label="Choose a protocol">
        {PROTOCOLS.map((p) => (
          <button type="button" key={p.id} aria-pressed={p.id === chosen} onClick={() => setChosen(p.id)}>
            {p.label}
          </button>
        ))}
      </div>
      <div className="stage">
        <img className="plain" src="/diagrams/protocols.svg" alt={ALT} />
        {chosen !== 'all' && <div className="spot" style={regionBox(chosen)} />}
        {REGION_IDS.map((id) => (
          <button
            type="button"
            key={id}
            className={id === chosen ? 'region-hit active' : 'region-hit'}
            aria-label={PROTOCOLS.find((p) => p.id === id)?.name}
            aria-pressed={id === chosen}
            style={regionBox(id)}
            onClick={() => setChosen(chosen === id ? 'all' : id)}
          />
        ))}
      </div>
      <div className="row-detail" aria-live="polite">
        <p className="row-count">
          <strong>{current.label === 'Overview' ? 'The big picture' : current.name}</strong>
          {current.used !== null && (
            <span className={current.used ? 'use yes' : 'use no'}>{current.used ? 'We use it' : 'We do not use it'}</span>
          )}
        </p>
        <p>
          <strong>Connects.</strong> {current.connects}
        </p>
        <p>
          <strong>Carries.</strong> {current.carries}
        </p>
        <p>
          <strong>In our stack.</strong> {current.useNote}
        </p>
        {current.rides && (
          <div>
            <p>
              <strong>How it travels.</strong>
            </p>
            <ul className="rides">
              {current.rides.map((r) => (
                <li key={r.on}>
                  <strong>{r.on}:</strong> {r.how}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
