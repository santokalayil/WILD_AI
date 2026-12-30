import {Icon} from './Icon';
import {Markdown} from './Markdown';

// One message of the agent. The main agent's has no name above it. A sub-agent's says who is speaking, with the agent
// icon, and what it was asked when that is known; both are plain text (React escapes them).
export function AgentBubble({text, speaker, task}: {text: string; speaker?: string; task?: string}) {
  return (
    <div className={`bubble agent markdown${speaker ? ' sub' : ''}`}>
      {speaker && (
        <div className="who">
          <Icon name="agent" /> {speaker}
          {task && <span className="task" title={task}>{task}</span>}
        </div>
      )}
      <Markdown text={text} />
    </div>
  );
}
