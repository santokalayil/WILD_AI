import {AguiCompare} from './AguiCompare';
import {OpenuiCompare} from './OpenuiCompare';
import {ProtocolMap} from './ProtocolMap';
import './diagram.css';

// Shows pictures that the ask-diagrams project draws. This file does not know about the chat or the agent.
// Each SVG is a plain file in public/diagrams, copied there by `./commands.sh to-ask-ui` in ask-diagrams.
export function DiagramView() {
  return (
    <div className="diagram">
      <section>
        <h2>Architecture</h2>
        <img
          src="/diagrams/architecture.svg"
          alt="The browser page talks to ask-ui on port 8000, which relays over SSE to ask-agent on port 9000. ask-agent runs on Deep Agents and LangGraph, uses tools and an Azure OpenAI model through LiteLLM, and sends traces to LangSmith."
        />
      </section>
      <section>
        <h2>One turn, step by step</h2>
        <img
          className="plain"
          src="/diagrams/turn.svg"
          alt="Seven colored steps from a message to the answer on screen: you type or click, ask-ui passes it on, SanAgent gets ready, the model decides, tools run, a form asks for a missing detail, and the page draws the result. LangSmith records each turn behind every step."
        />
      </section>
      <section>
        <h2>Our old way vs AG-UI</h2>
        <AguiCompare />
      </section>
      <section>
        <h2>Where the protocols sit</h2>
        <ProtocolMap />
      </section>
      <section>
        <h2>OpenUI vs A2UI</h2>
        <OpenuiCompare />
      </section>
      <p className="hint">
        Drawn with OpenPencil by the <code>ask-diagrams</code> project. Redraw them there with <code>./commands.sh to-ask-ui</code>.
      </p>
    </div>
  );
}
