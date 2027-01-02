import {describe, expect, it} from 'vitest';

import {extraPanels} from './panels';

describe('the places after Chat and How it works', () => {
  it('are Tasks, Files and Settings, and Devices is gone', () => {
    const ids = extraPanels('flat').map((panel) => panel.id);
    expect(ids).toEqual(['tasks', 'files', 'settings']);
    expect(ids).not.toContain('devices');
  });

  it('are labelled for the tab', () => {
    expect(extraPanels('flat').map((panel) => panel.label)).toEqual(['Tasks', 'Files', 'Settings']);
  });

  it('are none on the classic page, which has no pickers', () => {
    expect(extraPanels('classic')).toEqual([]);
  });
});
