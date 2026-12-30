import {describe, expect, it} from 'vitest';
import {AguiSession} from './agui';
import type {Session, SessionHandlers} from './session';

const handlers: SessionHandlers = {
  onText: () => {},
  onSubagent: () => {},
  onToolCall: () => {},
  onToolResult: () => {},
  onTextDelta: () => {},
  onStatus: () => {},
  onReasoningDelta: () => {},
  onA2ui: () => {},
  onError: () => {},
  onBusy: () => {},
  onSkipped: () => {},
};

// The page holds a `Session`, not a class, so another transport (or a fake) can stand in. If the AG-UI one stops
// fitting, `tsc -b` fails here and not in App.tsx.
describe('the AG-UI transport is a Session', () => {
  it('has the two methods the page calls', () => {
    const session: Session = new AguiSession('s1', handlers);
    expect(typeof session.sendText).toBe('function');
    expect(typeof session.sendAction).toBe('function');
  });
});
