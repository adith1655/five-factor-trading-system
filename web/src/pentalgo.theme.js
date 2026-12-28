import {defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral';

export const pentalgoTheme = defineTheme({
  name: 'pentalgo',
  extends: neutralTheme,
  tokens: {
    '--color-hero': ['#0D4A3A', '#0D3B30'],
    '--color-accent': ['#0B7A55', '#2FBF8A'],
    '--color-data-categorical-green': ['#0B7A55', '#1FA874'],
    '--color-data-categorical-orange': ['#D4700C', '#CC7A26'],
    '--color-data-categorical-purple': ['#7A5AF0', '#8B74F0'],
  },
});
