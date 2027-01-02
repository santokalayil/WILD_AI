// Which widgets are laid out together. A widget made only to be looked at (a chart, a table, a number, a picture) can sit
// beside another when the chat is wide; a widget that asks the user something never does, so a form keeps its own place.
const LOOK_ONLY = ['Chart', 'Table', 'Stat', 'Image'];
const ASKS = ['Button', 'TextField', 'CheckBox', 'ChoicePicker', 'Slider', 'DateTimeInput', 'Select'];

/** `types` are the component types inside one widget. */
export function isLookOnly(types: string[]): boolean {
  return types.some((type) => LOOK_ONLY.includes(type)) && !types.some((type) => ASKS.includes(type));
}
