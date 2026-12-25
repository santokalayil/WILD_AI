import type {ReactNode} from 'react';

// An answered form stays on the page as a record, but cannot be used again. `inert` stops
// clicks, typing and focus for everything inside it, and the CSS class fades it so the user
// can see why (MDN warns that an inert section must also look inert).
//
// NOTE: this lock is done in the browser on purpose. A2UI 1.0 has no way to lock a form from
// the agent: inputs have no disabled flag, and a Button is disabled only when its `@checks`
// fail. The A2UI maintainers call this a feature for a version after 1.0, and a 1.1 design
// (`@disabled` on any component plus `Action.event.localUpdates`) is only a proposal so far:
// https://github.com/a2ui-project/a2ui/issues/2932
// When A2UI ships that, replace this wrapper with it. The lock is also not kept after a page
// reload, which is the same gap that issue describes.
export function SurfaceFrame({answered, children}: {answered: boolean; children: ReactNode}) {
  return (
    <div className={answered ? 'surface answered' : 'surface'} inert={answered}>
      {children}
    </div>
  );
}
