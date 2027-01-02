import {useState} from 'react';

import App from './App';
import {FIRST_CHAT, addChat, askedIn, type Chat} from './chatList';
import {applyTheme, DEFAULT_THEME, THEMES} from './theme';

// The list of chats at the left. Every chat stays mounted and only the open one shows, so going
// back to a chat finds it as it was. The list and its rules are in chatList.ts: a reload starts again.
export function Chats() {
  const [chats, setChats] = useState<Chat[]>(() => [FIRST_CHAT]);
  const [active, setActive] = useState('');
  const [open, setOpen] = useState(false); // the drawer, on a narrow screen
  const [theme, setTheme] = useState(() => (typeof document === 'undefined' ? DEFAULT_THEME : document.documentElement.dataset.theme) ?? DEFAULT_THEME);
  const pick = (id: string) => {
    applyTheme(id);
    setTheme(id);
  };

  const show = (id: string) => {
    setActive(id);
    setOpen(false);
  };
  const add = () => {
    const made = addChat(chats, () => crypto.randomUUID());
    setChats(made.chats);
    show(made.open);
  };
  const name = (id: string, question: string) => setChats((list) => askedIn(list, id, question));

  return (
    <div className={open ? 'chats drawer-open' : 'chats'}>
      <button type="button" className="drawer-dot" aria-label="Show chats" aria-expanded={open} onClick={() => setOpen(true)} />
      <div className="drawer-shade" onClick={() => setOpen(false)} />
      <aside className="history" aria-label="Chats">
        <button type="button" className="history-new" onClick={add}>
          + New chat
        </button>
        <ul>
          {chats.map((chat) => (
            <li key={chat.id}>
              <button type="button" aria-current={chat.id === active} onClick={() => show(chat.id)}>
                {chat.title}
              </button>
            </li>
          ))}
        </ul>
        <label className="theme-pick">
          Theme
          <select value={theme} onChange={(event) => pick(event.target.value)}>
            {THEMES.map(({id, name: label}) => (
              <option key={id} value={id}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </aside>
      {chats.map((chat) => (
        <div className="chats-one" key={chat.id} hidden={chat.id !== active}>
          <App chatId={chat.id || undefined} onQuestion={(question) => name(chat.id, question)} />
        </div>
      ))}
    </div>
  );
}
