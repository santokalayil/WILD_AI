import {describe, expect, it} from 'vitest';
import {AguiSession} from './agui';
import {AgentSession, type Session, type SessionHandlers} from './session';

const handlers: SessionHandlers = {
  onText: () => {},
  onTextDelta: () => {},
  onStatus: () => {},
  onA2ui: () => {},
  onError: () => {},
  onBusy: () => {},
};

// The page picks one transport and uses it through `Session`. If a transport stops fitting, `tsc -b` fails here,
// not at the place in App.tsx that picks one.
describe('the two transports are interchangeable', () => {
  it('each can be used as a Session', () => {
    const sessions: Session[] = [new AgentSession('s1', handlers), new AguiSession('s2', handlers)];
    for (const session of sessions) {
      expect(typeof session.sendText).toBe('function');
      expect(typeof session.sendAction).toBe('function');
    }
  });
});
