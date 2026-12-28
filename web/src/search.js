import data from './data.json';

const LIMIT_PER_GROUP = 6;

export const VIEWS = [
  {id: 'decisions', label: 'Decisions', about: 'Buy, sell and stay-out calls with reasons'},
  {id: 'overview', label: 'Overview', about: 'Headline result, targets and limits'},
  {id: 'performance', label: 'Performance', about: 'Returns, drawdown, monthly results'},
  {id: 'factors', label: 'Factors', about: 'Five factors, ablations, luck test'},
  {id: 'trades', label: 'Trades', about: 'Every trade and why it was made'},
  {id: 'rules', label: 'Rules and caveats', about: 'How it decides and what to distrust'},
];

const item = (id, group, label, detail, target, words = '') => ({
  id,
  label,
  auxiliaryData: {group, detail, target, words: `${label} ${detail} ${words}`.toLowerCase()},
});

function stockItems(period) {
  const trades = new Map();
  period.trades.forEach(trade => trades.set(trade.stock, (trades.get(trade.stock) ?? 0) + 1));
  period.decisions.rows.forEach(row => trades.set(row.stock, trades.get(row.stock) ?? 0));
  return [...trades].map(([stock, count]) =>
    item(`stock-${period.id}-${stock}`, 'Stocks', `${stock} (${period.label})`,
      count ? `${count} trade${count > 1 ? 's' : ''}` : 'Decision only',
      {view: count ? 'trades' : 'decisions', period: period.id, stock}));
}

const START = [
  item('view-home', 'Go to', 'PENTALGO home', 'Landing page', {view: 'home'}),
  ...VIEWS.map(view => item(`view-${view.id}`, 'Go to', view.label, view.about, {view: view.id})),
  item('action-theme', 'Actions', 'Switch light or dark mode', 'Theme', {toggle: true}, 'dark light theme mode'),
];

const EVERYTHING = [
  ...START,
  ...data.verdicts.map((verdict, index) =>
    item(`factor-${index}`, 'Factors', verdict.factor, verdict.role,
      {view: 'factors', focus: `factor-${index}`}, verdict.why)),
  ...data.tiles.map((tile, index) =>
    item(`metric-${index}`, 'Headline numbers', tile.label, tile.value,
      {view: 'overview', focus: `metric-${index}`}, tile.note)),
  ...data.rules.map((rule, index) =>
    item(`rule-${index}`, 'Rules', rule.rule, rule.setting, {view: 'rules'})),
  ...data.caveats.map((text, index) =>
    item(`caveat-${index}`, 'Caveats', text, 'Caveat', {view: 'rules', focus: `caveat-${index}`})),
  ...data.periods.flatMap(stockItems),
];

export const searchSource = {
  bootstrap: () => START,
  search(query) {
    const words = query.toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return START;
    const taken = {};
    return EVERYTHING.filter(entry => {
      const {group, words: haystack} = entry.auxiliaryData;
      if (!words.every(word => haystack.includes(word))) return false;
      taken[group] = (taken[group] ?? 0) + 1;
      return taken[group] <= LIMIT_PER_GROUP;
    });
  },
};

export const findTarget = id => EVERYTHING.find(entry => entry.id === id)?.auxiliaryData.target;
