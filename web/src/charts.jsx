import {
  ComposedChart, LineChart, AreaChart, Line, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ReferenceLine, ResponsiveContainer, BarChart, Bar,
} from 'recharts';

const SYSTEM = 'var(--color-data-categorical-green)';

const OTHERS = [
  {key: 'nifty', name: 'NIFTYBEES buy and hold', color: 'var(--color-data-categorical-orange)'},
  {key: 'equal', name: 'Equal-weight universe', color: 'var(--color-data-categorical-purple)', dash: '6 3'},
];

const AXIS = {fontSize: 'var(--font-size-sm)', fill: 'var(--color-text-secondary)'};
const TIP = {
  background: 'var(--color-background-card)',
  border: 'var(--border-width) solid var(--color-border)',
  borderRadius: 'var(--radius-container)',
};

function evenTicks(curve) {
  const values = curve.flatMap(row => [row.system, row.nifty, row.equal]);
  const low = Math.min(...values);
  const high = Math.max(...values);
  const step = [0.5, 1, 2, 5, 10].find(size => (high - low) / size <= 6) ?? 20;
  const first = Math.floor(low / step) * step;
  return Array.from({length: Math.ceil(high / step) - first / step + 1}, (_, index) => first + index * step);
}

const haltLine = halt =>
  halt ? (
    <ReferenceLine x={halt} stroke="var(--color-text-secondary)" strokeDasharray="2 3"
      label={{value: `Trading halted ${halt}`, position: 'insideBottomLeft', ...AXIS}} />
  ) : null;

export function EquityChart({curve, halt, height = 340}) {
  const ticks = evenTicks(curve);
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={curve} accessibilityLayer margin={{top: 8, right: 12, left: 0, bottom: 0}}>
        <defs>
          <linearGradient id="system-fill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={SYSTEM} stopOpacity={0.28} />
            <stop offset="100%" stopColor={SYSTEM} stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} stroke="var(--color-border)" />
        <XAxis dataKey="date" tick={AXIS} tickLine={false} axisLine={false} minTickGap={70} />
        <YAxis tick={AXIS} tickLine={false} axisLine={false} width={48} domain={[ticks[0], ticks.at(-1)]}
          ticks={ticks} tickFormatter={value => `${value}L`} />
        <Tooltip contentStyle={TIP} formatter={value => `Rs ${value.toFixed(2)} lakh`} />
        <Legend />
        {haltLine(halt)}
        <Area dataKey="system" name="This system" stroke={SYSTEM} strokeWidth={2.5} fill="url(#system-fill)"
          isAnimationActive={false} />
        {OTHERS.map(line => (
          <Line key={line.key} dataKey={line.key} name={line.name} stroke={line.color} strokeWidth={1.5}
            strokeDasharray={line.dash} dot={false} isAnimationActive={false} />
        ))}
      </ComposedChart>
    </ResponsiveContainer>
  );
}

export function DrawdownChart({curve, halt}) {
  return (
    <ResponsiveContainer width="100%" height={220}>
      <AreaChart data={curve} accessibilityLayer margin={{top: 8, right: 12, left: 0, bottom: 0}}>
        <CartesianGrid vertical={false} stroke="var(--color-border)" />
        <XAxis dataKey="date" tick={AXIS} tickLine={false} axisLine={false} minTickGap={70} />
        <YAxis tick={AXIS} tickLine={false} axisLine={false} width={48} tickFormatter={value => `${value}%`} />
        <Tooltip contentStyle={TIP} formatter={value => [`${value.toFixed(1)}%`, 'Drawdown']} />
        <ReferenceLine y={-10} stroke="var(--color-error)" strokeDasharray="6 4"
          label={{value: '10% trigger', position: 'insideTopRight', ...AXIS}} />
        {haltLine(halt)}
        <Area dataKey="drawdown" stroke={SYSTEM} strokeWidth={2} fill={SYSTEM} fillOpacity={0.12}
          isAnimationActive={false} />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function Sparkline({curve, field, domain}) {
  return (
    <ResponsiveContainer width="100%" height={36}>
      <LineChart data={curve} margin={{top: 2, right: 2, left: 2, bottom: 2}}>
        <YAxis hide domain={domain} />
        <Line dataKey={field} stroke={SYSTEM} strokeWidth={1.5} dot={false} isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function ReplayChart({days, index}) {
  const shown = days.map((row, at) => (at <= index ? row : {date: row.date}));
  return (
    <ResponsiveContainer width="100%" height={280}>
      <LineChart data={shown} margin={{top: 8, right: 12, left: 0, bottom: 0}}>
        <CartesianGrid vertical={false} stroke="var(--color-border)" />
        <XAxis dataKey="date" tick={AXIS} tickLine={false} axisLine={false} minTickGap={70} />
        <YAxis tick={AXIS} tickLine={false} axisLine={false} width={48} domain={[8.5, 10.5]} ticks={[8.5, 9, 9.5, 10, 10.5]}
          allowDataOverflow tickFormatter={value => `${value}L`} />
        <Line dataKey="nifty" stroke={OTHERS[0].color} strokeWidth={1.5} dot={false} isAnimationActive={false} />
        <Line dataKey="system" stroke={SYSTEM} strokeWidth={3} dot={false} isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function FactorBars({rows}) {
  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={rows} layout="vertical" accessibilityLayer margin={{top: 8, right: 16, left: 0, bottom: 0}}>
        <CartesianGrid horizontal={false} stroke="var(--color-border)" />
        <XAxis type="number" tick={AXIS} tickLine={false} axisLine={false}
          tickFormatter={value => `${value > 0 ? '+' : ''}${value}`} />
        <YAxis type="category" dataKey="factor" tick={AXIS} tickLine={false} axisLine={false} width={130} />
        <Tooltip contentStyle={TIP} cursor={{fill: 'var(--color-border)', fillOpacity: 0.3}}
          formatter={value => `${value > 0 ? '+' : ''}${value.toFixed(1)} points`} />
        <Legend />
        <ReferenceLine x={0} stroke="var(--color-text-secondary)" />
        <Bar dataKey="on" name="Loss limits on" fill={SYSTEM} isAnimationActive={false} />
        <Bar dataKey="off" name="Loss limits off" fill={OTHERS[1].color} isAnimationActive={false} />
      </BarChart>
    </ResponsiveContainer>
  );
}
