import {Icon} from './Icon';
import {Markdown} from './Markdown';

// One message of the agent. The main agent's has no name above it. A sub-agent's says who is speaking, with the agent
// icon; the name is plain text (React escapes it).
export function AgentBubble({text, speaker}: {text: string; speaker?: string}) {
  return (
    <div className={`bubble agent markdown${speaker ? ' sub' : ''}`}>
      {speaker && (
        <div className="who">
          <Icon name="agent" /> {speaker}
        </div>
      )}
      <Markdown text={text} />
    </div>
  );
}
