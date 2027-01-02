import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import './theme.css'
import App from './App.tsx'
import { Chats } from './Chats'
import { DiagramView } from './diagram/DiagramView'
import { initialLayout } from './layout'
import { extraPanels } from './panels'
import { Shell } from './shell/Shell'
import { DEFAULT_THEME, initialTheme } from './theme'

// ?theme=classic shows the plain light page; any other look is picked in Settings (theme.ts).
const theme = new URLSearchParams(window.location.search).get('theme') ?? DEFAULT_THEME
if (theme !== 'classic') {
  document.documentElement.dataset.theme = initialTheme(new URLSearchParams(window.location.search).get('theme'))
  // where the tabs sit on a wide screen (layout.ts); ?layout=rail|dock|auto wins for one visit
  document.documentElement.dataset.layout = initialLayout(new URLSearchParams(window.location.search).get('layout'))
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Shell
      panels={[
        { id: 'chat', label: 'Chat', content: theme === 'classic' ? <App /> : <Chats /> },
        { id: 'how-it-works', label: 'How it works', content: <DiagramView /> },
        ...extraPanels(theme),
      ]}
    />
  </StrictMode>,
)
