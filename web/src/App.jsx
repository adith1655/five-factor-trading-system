import {useState} from 'react';
import {VStack, HStack, Layout, LayoutContent, LayoutHeader} from '@astryxdesign/core/Layout';
import {useMediaQuery} from '@astryxdesign/core/hooks';
import {Grid} from '@astryxdesign/core/Grid';
import {Text, Heading} from '@astryxdesign/core/Text';
import {Card} from '@astryxdesign/core/Card';
import {Button} from '@astryxdesign/core/Button';
import {Link} from '@astryxdesign/core/Link';
import {Table, proportional} from '@astryxdesign/core/Table';
import {Token} from '@astryxdesign/core/Token';
import {Banner} from '@astryxdesign/core/Banner';
import {Collapsible} from '@astryxdesign/core/Collapsible';
import {MetadataList, MetadataListItem} from '@astryxdesign/core/MetadataList';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {
  LineChart, Line, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ReferenceLine,
  ResponsiveContainer,
} from 'recharts';
import data from './data.json';

const SECTIONS = [
  ['overview', 'Overview'],
  ['performance', 'Performance'],
  ['factors', 'Factors'],
  ['trades', 'Trades'],
  ['rules', 'Rules'],
  ['caveats', 'Caveats'],
];

const SERIES = [
  {key: 'system', name: 'This system', color: 'var(--color-data-categorical-blue)', width: 2.5},
  {key: 'nifty', name: 'NIFTYBEES buy and hold', color: 'var(--color-data-categorical-orange)', width: 1.5},
  {key: 'equal', name: 'Equal-weight universe', color: 'var(--color-data-categorical-purple)', width: 1.5, dash: '6 3'},
];

const TONES = {
  Met: 'green', Within: 'green', 'Not triggered': 'green', Helped: 'green', BUY: 'green',
  Missed: 'red', Breached: 'red', Triggered: 'red', SELL: 'red', HOLD: 'blue',
};

const AXIS = {fontSize: 'var(--font-size-sm)', fill: 'var(--color-text-secondary)'};
const TIP = {
  background: 'var(--color-background-card)',
  border: 'var(--border-width) solid var(--color-border)',
  borderRadius: 'var(--radius-container)',
};

const toneOf = text => (text.startsWith('+') ? 'green' : text.startsWith('-') ? 'red' : 'default');

const WIDE = {name: 220, result: 260, target: 220, reason: 300, run: 200, held: 210, rule: 160, setting: 320, bought: 260, sold: 170, stock: 140};

const column = (key, header, renderCell) => ({
  key,
  header,
  width: proportional(key in WIDE ? 2 : 1, {minWidth: WIDE[key] ?? (key.startsWith('m') && key.length < 4 ? 72 : 110)}),
  ...(renderCell ? {renderCell} : {}),
});

const signedColumn = (key, header) =>
  column(key, header, row => <Token size="sm" color={toneOf(row[key])} label={row[key]} />);

const statusColumn = (key, header) =>
  column(key, header, row => <Token size="sm" color={TONES[row[key]] ?? 'default'} label={row[key]} />);

const reasonColumn = (key, header) =>
  column(key, header, row => (
    <Collapsible trigger={<Text type="supporting">Show reason</Text>} defaultIsOpen={false}>
      <Text type="supporting" color="secondary">{row[key]}</Text>
    </Collapsible>
  ));

function Panel({title, note, children}) {
  return (
    <Card padding={5}>
      <VStack gap={4}>
        <VStack gap={1}>
          <Heading level={3}>{title}</Heading>
          {note ? <Text type="supporting" color="secondary">{note}</Text> : null}
        </VStack>
        {children}
      </VStack>
    </Card>
  );
}

function Section({id, title, hint, children}) {
  return (
    <VStack gap={4} id={id}>
      <VStack gap={1}>
        <Heading level={2}>{title}</Heading>
        {hint ? <Text color="secondary">{hint}</Text> : null}
      </VStack>
      {children}
    </VStack>
  );
}

function Figures({items}) {
  return (
    <Grid columns={{minWidth: 150, repeat: 'fit'}} gap={3}>
      {items.map(item => (
        <Card key={item.label} padding={4} variant={item.tone ?? 'default'}>
          <VStack gap={1}>
            <Text type="supporting" color="secondary">{item.label}</Text>
            <Text type="display-3" weight="bold" hasTabularNumbers>{item.value}</Text>
            {item.note ? <Text type="supporting" color="secondary">{item.note}</Text> : null}
          </VStack>
        </Card>
      ))}
    </Grid>
  );
}

function evenTicks(curve) {
  const values = curve.flatMap(row => SERIES.map(line => row[line.key]));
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

function EquityChart({curve, halt}) {
  const ticks = evenTicks(curve);
  return (
    <ResponsiveContainer width="100%" height={340}>
      <LineChart data={curve} accessibilityLayer margin={{top: 8, right: 12, left: 0, bottom: 0}}>
        <CartesianGrid vertical={false} stroke="var(--color-border)" />
        <XAxis dataKey="date" tick={AXIS} tickLine={false} axisLine={false} minTickGap={70} />
        <YAxis tick={AXIS} tickLine={false} axisLine={false} width={48} domain={[ticks[0], ticks.at(-1)]}
          ticks={ticks} tickFormatter={value => `${value}L`} />
        <Tooltip contentStyle={TIP} formatter={value => `Rs ${value.toFixed(2)} lakh`} />
        <Legend />
        {haltLine(halt)}
        {SERIES.map(line => (
          <Line key={line.key} dataKey={line.key} name={line.name} stroke={line.color}
            strokeWidth={line.width} strokeDasharray={line.dash} dot={false} isAnimationActive={false} />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}

function DrawdownChart({curve, halt}) {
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
        <Area dataKey="drawdown" stroke="var(--color-data-categorical-blue)" strokeWidth={2}
          fill="var(--color-data-categorical-blue)" fillOpacity={0.12} isAnimationActive={false} />
      </AreaChart>
    </ResponsiveContainer>
  );
}

function monthRows(months) {
  const years = {};
  months.forEach(entry => {
    const [year, month] = entry.Month.split('-');
    years[year] ??= {year};
    years[year][`m${Number(month)}`] = entry.Return;
  });
  return Object.values(years);
}

const HEAT_COLUMNS = [
  column('year', 'Year'),
  ...['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'].map((name, index) => {
    const key = `m${index + 1}`;
    return column(key, name, row => {
      const text = row[key];
      if (!text) return null;
      const value = parseFloat(text);
      return <Token size="sm" color={value > 0 ? 'green' : value < 0 ? 'red' : 'gray'} label={text} />;
    });
  }),
];

function Performance({period}) {
  return (
    <Section id="performance" title="Performance" hint={`${period.label}: ${period.range}`}>
      {period.id === 'test' ? null : (
        <Banner status="warning" title={`${period.label} data, not the unseen test. The top summary is always the unseen test.`} />
      )}
      <Panel title="Returns">
        <Table data={period.returns} idKey="name" columns={[
          column('name', 'Portfolio'), signedColumn('total', 'Return'), signedColumn('annual', 'Per year'),
          column('drawdown', 'Worst drawdown'),
        ]} />
      </Panel>
      <Panel title="Value of Rs 10 lakh"><EquityChart curve={period.curve} halt={period.halt} /></Panel>
      <Panel title="Drawdown from the highest value so far"><DrawdownChart curve={period.curve} halt={period.halt} /></Panel>
      <Panel title="Results against targets and limits">
        <Table data={period.targets} idKey="target" columns={[
          column('target', 'Target or limit'), column('result', 'Result'), statusColumn('status', 'Status'),
        ]} />
        <MetadataList columns="multi">
          {period.statistics.map(item => (
            <MetadataListItem key={item.label} label={item.label}>{item.value}</MetadataListItem>
          ))}
        </MetadataList>
      </Panel>
      <Panel title="Monthly returns">
        <Table data={monthRows(period.months)} idKey="year" density="compact" columns={HEAT_COLUMNS} />
        <Table data={period.years} idKey="Year" columns={[
          column('Year', 'Year'), column('Profit (Rs)', 'Profit (Rs)'), signedColumn('Return', 'Return'),
        ]} />
      </Panel>
    </Section>
  );
}

const RUN_COLUMNS = [
  column('run', 'Run'), signedColumn('total', 'Return'), column('drawdown', 'Drawdown'), column('trades', 'Trades'),
];

function Factors({period}) {
  const luck = period.luck;
  return (
    <Section id="factors" title="Factors" hint="A factor helped only if removing it lowered return without reducing drawdown, in both validation and the unseen test.">
      <Banner status="warning" title="No factor passes robustly. Insider buying helped with loss limits on only." />
      <Grid columns={{minWidth: 250, repeat: 'fit'}} gap={3}>
        {data.verdicts.map(verdict => (
          <Card key={verdict.factor} padding={4}>
            <VStack gap={3}>
              <VStack gap={1}>
                <Heading level={4} accessibilityLevel={3}>{verdict.factor}</Heading>
                <HStack gap={2} wrap="wrap">
                  <Token size="sm" label={verdict.role} />
                  {verdict.custom ? <Token size="sm" color="purple" label="Custom factor" /> : null}
                </HStack>
                <Text type="supporting" color="secondary">{verdict.why}</Text>
              </VStack>
              <HStack gap={2} hAlign="between">
                <Text type="supporting" color="secondary">Limits on</Text>
                <Token size="sm" color={TONES[verdict.on] ?? 'default'} label={verdict.on} />
              </HStack>
              <HStack gap={2} hAlign="between">
                <Text type="supporting" color="secondary">Limits off</Text>
                <Token size="sm" color={TONES[verdict.off] ?? 'default'} label={verdict.off} />
              </HStack>
            </VStack>
          </Card>
        ))}
      </Grid>
      <Panel title="Remove one factor and rerun" note={period.label}>
        <Table data={period.runs} idKey="run" columns={[
          ...RUN_COLUMNS, signedColumn('totalOff', 'Return, limits off'),
          column('drawdownOff', 'Drawdown, off'), column('tradesOff', 'Trades, off'),
        ]} />
        <Collapsible trigger={<Text>Other runs (FPI-only and FII-only rows are confounded by slot count)</Text>} defaultIsOpen={false}>
          <Table data={period.otherRuns} idKey="run" columns={RUN_COLUMNS} />
        </Collapsible>
      </Panel>
      <Panel title={`Skill or luck: the real score beat ${luck.beaten} random-score runs`} note="Same rules, random scores.">
        <Figures items={[
          {label: 'Lowest random run', value: luck.low},
          {label: 'Median random run', value: luck.median},
          {label: 'Highest random run', value: luck.high},
          {label: 'This system', value: luck.mine},
        ]} />
      </Panel>
    </Section>
  );
}

function Trades({period}) {
  return (
    <Section id="trades" title="Trades and decisions" hint={`${period.label}: every trade keeps the reason it was made.`}>
      <Panel title={`One day of decisions: ${period.decisions.date}`}
        note={`Made at the close, filled at the next open. That day: ${period.decisions.counts}. Up to four of each are shown. Factor scores rank a stock against the others that day.`}>
        <Table data={period.decisions.rows} idKey="id" columns={[
          statusColumn('action', 'Decision'), column('stock', 'Stock'), column('reason', 'Reason'),
        ]} />
      </Panel>
      <Panel title="Trades that lost more than 1% of the account" note="The stop-loss sells at the next available price, so a price that jumps past it loses more.">
        <Table data={period.overLimit} idKey="id" columns={[
          column('stock', 'Stock'), column('held', 'Held'), column('loss', 'Loss of account'),
          signedColumn('move', 'Stock move'), column('sold', 'Why sold'),
        ]} />
      </Panel>
      <Panel title={`All ${period.trades.length} trades`}>
        <Collapsible trigger={<Text weight="semibold">Show the full trade list</Text>} defaultIsOpen={false}>
          <Table data={period.trades} idKey="id" density="compact" columns={[
            column('stock', 'Stock'), column('held', 'Held'), signedColumn('move', 'Result'),
            column('profit', 'Profit'), column('sold', 'Why sold'), reasonColumn('bought', 'Why bought'),
          ]} />
        </Collapsible>
      </Panel>
    </Section>
  );
}

export default function App() {
  const [id, setId] = useState('test');
  const period = data.periods.find(item => item.id === id);
  const isPhone = useMediaQuery('(max-width: 640px)');
  return (
    <Layout
      height="fill"
      contentWidth={1200}
      header={
        <LayoutHeader padding={4} hasDivider>
          <VStack gap={3}>
            <HStack gap={3} hAlign="between" vAlign="center" wrap="wrap">
              <VStack gap={1}>
                <Text weight="bold">Five-Factor System</Text>
                <Text type="supporting" color="secondary">NSE equities backtest research</Text>
              </VStack>
              <HStack gap={2} wrap="wrap">
                <Button label="Proposal (PDF)" variant="secondary" href="PROPOSAL.pdf" />
              </HStack>
            </HStack>
            <HStack gap={4} hAlign="between" vAlign="center" wrap="wrap">
              {isPhone ? null : (
                <HStack gap={4} wrap="wrap" as="nav" aria-label="Sections">
                  {SECTIONS.map(([target, label]) => (
                    <Link key={target} href={`#${target}`}>{label}</Link>
                  ))}
                </HStack>
              )}
              <SegmentedControl label="Period" value={id} onChange={setId} size="sm">
                {data.periods.map(item => (
                  <SegmentedControlItem key={item.id} value={item.id} label={item.label} />
                ))}
              </SegmentedControl>
            </HStack>
          </VStack>
        </LayoutHeader>
      }
      content={
        <LayoutContent role="main" padding={6}>
          <VStack gap={10}>
            <VStack gap={4} id="overview">
              <Card padding={8} variant="muted">
                <VStack gap={3}>
                  <Heading level={1} type="display-1">{data.hero.headline}</Heading>
                  <Text type="large">{data.hero.detail}</Text>
                </VStack>
              </Card>
              <Text weight="semibold">Unseen test summary</Text>
              <Figures items={data.tiles.map((tile, index) => (index === 0 ? {...tile, tone: 'red'} : tile))} />
            </VStack>
            <Performance period={period} />
            <Factors period={period} />
            <Trades period={period} />
            <Section id="rules" title="Rules and risk limits">
              <Panel title="How it decides">
                <Table data={data.rules} idKey="rule" columns={[column('rule', 'Rule'), column('setting', 'Setting')]} />
              </Panel>
            </Section>
            <Section id="caveats" title="Read before trusting these numbers">
              <VStack gap={2}>
                {data.caveats.map(text => (
                  <Banner key={text} status="info" title={text} />
                ))}
              </VStack>
            </Section>
            <Text type="supporting" color="secondary">
              Data: <Link href="https://www.kaggle.com/datasets/timontunes/nse-india-adjusted-equity-panel">NSE India Adjusted Equity Panel</Link> by
              timontunes, CC BY-NC 4.0 (non-commercial). Historical simulation only, no real money. Not investment advice.
            </Text>
          </VStack>
        </LayoutContent>
      }
    />
  );
}
