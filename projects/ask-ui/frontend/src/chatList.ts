// The list of chats at the left of the page, as plain data so its rules can be tested alone. It lives in the page:
// a reload starts again with one empty chat.

export interface Chat {
  id: string;
  title: string;
  /** Has a question been asked here? A chat is empty until then, whatever its title says. */
  asked: boolean;
}

const EMPTY_TITLE = 'New chat';

/** The first chat. Its id is '' because it uses this tab's own session. */
export const FIRST_CHAT: Chat = {id: '', title: EMPTY_TITLE, asked: false};

/** "+ New chat" was pressed. An empty chat that is already there is opened again, so pressing twice does not pile up empty
 *  ones; otherwise a new one is put on top. `makeId` is given so that tests do not need random ids. */
export function addChat(chats: Chat[], makeId: () => string): {chats: Chat[]; open: string} {
  const empty = chats.find((chat) => !chat.asked);
  if (empty) return {chats, open: empty.id};
  const chat: Chat = {id: makeId(), title: EMPTY_TITLE, asked: false};
  return {chats: [chat, ...chats], open: chat.id};
}

/** A question was asked in a chat. Its first question names it; later ones leave the name alone. */
export function askedIn(chats: Chat[], id: string, question: string): Chat[] {
  const at = chats.findIndex((chat) => chat.id === id);
  if (at < 0 || chats[at].asked) return chats;
  return chats.map((chat, index) => (index === at ? {...chat, title: question, asked: true} : chat));
}
