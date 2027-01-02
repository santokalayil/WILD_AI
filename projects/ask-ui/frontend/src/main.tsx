import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import './theme.css'
import App from './App.tsx'
import { Chats } from './Chats'
import { DiagramView } from './diagram/DiagramView'
import { Shell } from './shell/Shell'
import { DEFAULT_THEME, initialTheme } from './theme'

// ?theme=classic shows the plain light page; any other look is picked in the chat panel (theme.ts).
const theme = new URLSearchParams(window.location.search).get('theme') ?? DEFAULT_THEME
if (theme !== 'classic') document.documentElement.dataset.theme = initialTheme(new URLSearchParams(window.location.search).get('theme'))

// Dock places that are only reserved for now: what each will do is still to be planned.
const soon = theme === 'classic' ? [] : ['Tasks', 'Files', 'Devices'].map((label) => ({
  id: label.toLowerCase(), label,
  content: <div className="soon"><h2>{label}</h2><p>Coming soon.</p></div>,
}))

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Shell
      panels={[
        { id: 'chat', label: 'Chat', content: theme === 'classic' ? <App /> : <Chats /> },
        { id: 'how-it-works', label: 'How it works', content: <DiagramView /> },
        ...soon,
      ]}
    />
  </StrictMode>,
)
