import {useEffect, useState} from 'react';
import {createRoot} from 'react-dom/client';
import '@astryxdesign/core/reset.css';
import '@astryxdesign/core/astryx.css';
import '@astryxdesign/theme-neutral/theme.css';
import {Theme} from '@astryxdesign/core/theme';
import {themes, defaultThemeSlug} from './astryx-themes';
import App from './App';

const STORAGE_KEY = 'dashboard-mode';

function savedMode() {
  try {
    return localStorage.getItem(STORAGE_KEY) === 'dark' ? 'dark' : 'light';
  } catch {
    return 'light';
  }
}

function Root() {
  const [mode, setMode] = useState(savedMode);
  useEffect(() => {
    document.documentElement.dataset.theme = mode;
    document.documentElement.style.colorScheme = mode;
    try {
      localStorage.setItem(STORAGE_KEY, mode);
    } catch {
      return;
    }
  }, [mode]);
  return (
    <Theme theme={themes[defaultThemeSlug]} mode={mode}>
      <App mode={mode} onToggleMode={() => setMode(current => (current === 'dark' ? 'light' : 'dark'))} />
    </Theme>
  );
}

createRoot(document.getElementById('root')).render(<Root />);
