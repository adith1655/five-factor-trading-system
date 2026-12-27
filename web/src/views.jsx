import {VStack, HStack} from '@astryxdesign/core/Layout';
import {Grid} from '@astryxdesign/core/Grid';
import {Text, Heading} from '@astryxdesign/core/Text';
import {Card} from '@astryxdesign/core/Card';
import {Link} from '@astryxdesign/core/Link';
import {Table} from '@astryxdesign/core/Table';
import {Token} from '@astryxdesign/core/Token';
import {Divider} from '@astryxdesign/core/Divider';
import {Banner} from '@astryxdesign/core/Banner';
import {Collapsible} from '@astryxdesign/core/Collapsible';
import {TextInput} from '@astryxdesign/core/TextInput';
import {EmptyState} from '@astryxdesign/core/EmptyState';
import {MetadataList, MetadataListItem} from '@astryxdesign/core/MetadataList';
import {
  ArrowTrendingDownIcon, ChartBarIcon, ScaleIcon, ArrowDownCircleIcon, SparklesIcon, CheckCircleIcon,
} from '@heroicons/react/24/outline';
import {DrawdownChart, EquityChart, Sparkline} from './charts';
import {Panel, Stat, Stats, column, reasonColumn, signedColumn, statusColumn, tone} from './parts';
import data from './data.json';

const TILE_ICONS = [ArrowTrendingDownIcon, ChartBarIcon, ScaleIcon, ArrowDownCircleIcon, SparklesIcon, CheckCircleIcon];
const TILE_FIELDS = ['system', 'nifty', 'equal', 'drawdown'];
const DATASET = 'https://www.kaggle.com/datasets/timontunes/nse-india-adjusted-equity-panel';

const curveRange = curve => {
  const values = curve.flatMap(row => [row.system, row.nifty, row.equal]);
  return [Math.min(...values), Math.max(...values)];
};

const targetColumns = [column('target', 'Target or limit'), column('result', 'Result'), statusColumn('status', 'Status')];

export function Overview({focus}) {
  const test = data.periods.find(period => period.id === 'test');
  const range = curveRange(test.curve);
  return (
    <VStack gap={5}>
      <Card padding={6} variant="muted">
        <VStack gap={2}>
          <Heading level={1} type="display-2">{data.hero.headline}</Heading>
          <Text type="large">{data.hero.detail}</Text>
        </VStack>
      </Card>
      <Stats>
        {data.tiles.map((tile, index) => (
          <Stat key={tile.label} id={`metric-${index}`} isFocused={focus === `metric-${index}`} {...tile}
            icon={TILE_ICONS[index]} variant={index === 0 ? 'red' : undefined}>
            {TILE_FIELDS[index] ? (
              <Sparkline curve={test.curve} field={TILE_FIELDS[index]}
                domain={TILE_FIELDS[index] === 'drawdown' ? ['dataMin', 0] : range} />
            ) : null}
          </Stat>
        ))}
      </Stats>
      <Panel title="Value of Rs 10 lakh, unseen test"><EquityChart curve={test.curve} halt={test.halt} /></Panel>
      <Panel title="Results against targets and limits">
        <Table data={test.targets} idKey="target" columns={targetColumns} />
      </Panel>
      <Banner status="warning" title={data.caveats[0]} endContent={<Link href="#rules">All caveats</Link>} />
    </VStack>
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

export function Performance({period}) {
  return (
    <VStack gap={5}>
      <Panel title="Returns">
        <Table data={period.returns} idKey="name" columns={[
          column('name', 'Portfolio'), signedColumn('total', 'Return'), signedColumn('annual', 'Per year'),
          column('drawdown', 'Worst drawdown'),
        ]} />
        <MetadataList columns="multi">
          {period.statistics.map(item => (
            <MetadataListItem key={item.label} label={item.label}>{item.value}</MetadataListItem>
          ))}
        </MetadataList>
      </Panel>
      <Panel title="Value of Rs 10 lakh"><EquityChart curve={period.curve} halt={period.halt} /></Panel>
      <Panel title="Drawdown from the highest value so far">
        <DrawdownChart curve={period.curve} halt={period.halt} />
      </Panel>
      <Panel title="Results against targets and limits">
        <Table data={period.targets} idKey="target" columns={targetColumns} />
      </Panel>
      <Panel title="Monthly and yearly returns">
        <Table data={monthRows(period.months)} idKey="year" density="compact" columns={HEAT_COLUMNS} />
        <Table data={period.years} idKey="Year" columns={[
          column('Year', 'Year'), column('Profit (Rs)', 'Profit (Rs)'), signedColumn('Return', 'Return'),
        ]} />
      </Panel>
    </VStack>
  );
}

const RUN_COLUMNS = [
  column('run', 'Run'), signedColumn('total', 'Return'), column('drawdown', 'Drawdown'), column('trades', 'Trades'),
];

export function Factors({period, focus}) {
  const luck = period.luck;
  return (
    <VStack gap={5}>
      <Banner status="warning" title="No factor passes robustly. Insider buying helped with loss limits on only."
        description="A factor helped only if removing it lowered return without reducing drawdown, in both validation and the unseen test." />
      <Grid columns={{minWidth: 250, repeat: 'fit'}} gap={3}>
        {data.verdicts.map((verdict, index) => (
          <Card key={verdict.factor} padding={4} id={`factor-${index}`}
            variant={focus === `factor-${index}` ? 'green' : 'default'}>
            <VStack gap={3}>
              <VStack gap={2}>
                <Heading level={3} accessibilityLevel={2}>{verdict.factor}</Heading>
                <HStack gap={2} wrap="wrap">
                  <Token size="sm" label={verdict.role} />
                  {verdict.custom ? <Token size="sm" color="purple" label="Custom factor" /> : null}
                </HStack>
                <Text type="supporting" color="secondary">{verdict.why}</Text>
              </VStack>
              {[['Limits on', verdict.on], ['Limits off', verdict.off]].map(([label, value]) => (
                <HStack key={label} gap={2} hAlign="between">
                  <Text type="supporting" color="secondary">{label}</Text>
                  <Token size="sm" color={tone(value)} label={value} />
                </HStack>
              ))}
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
        <Stats>
          <Stat label="Lowest random run" value={luck.low} />
          <Stat label="Median random run" value={luck.median} />
          <Stat label="Highest random run" value={luck.high} />
          <Stat label="This system" value={luck.mine} />
        </Stats>
      </Panel>
    </VStack>
  );
}

export function Trades({period, stock, onStockChange}) {
  const wanted = stock.trim().toUpperCase();
  const match = rows => (wanted ? rows.filter(row => row.stock.toUpperCase().includes(wanted)) : rows);
  const decisions = match(period.decisions.rows);
  const trades = match(period.trades);
  const overLimit = match(period.overLimit);
  return (
    <VStack gap={5}>
      <TextInput label="Filter by stock" placeholder="Type a symbol, for example AVANTIFEED" value={stock}
        onChange={onStockChange} hasClear />
      {wanted && !trades.length && !decisions.length ? (
        <EmptyState title={`No trades or decisions match "${stock}" in ${period.label.toLowerCase()}`}
          description="Try another period or clear the filter." />
      ) : null}
      {decisions.length ? (
        <Panel title={`One day of decisions: ${period.decisions.date}`}
          note={`Made at the close, filled at the next open. That day: ${period.decisions.counts}. Up to four of each are shown.`}>
          <VStack gap={3}>
            {decisions.map((row, index) => (
              <VStack key={row.id} gap={3}>
                {index ? <Divider /> : null}
                <VStack gap={1}>
                  <HStack gap={2} vAlign="center">
                    <Token size="sm" color={tone(row.action)} label={row.action} />
                    <Text weight="semibold">{row.stock}</Text>
                  </HStack>
                  <Text type="supporting" color="secondary">{row.reason}</Text>
                </VStack>
              </VStack>
            ))}
          </VStack>
        </Panel>
      ) : null}
      {overLimit.length ? (
        <Panel title="Trades that lost more than 1% of the account"
          note="The stop-loss sells at the next available price, so a price that jumps past it loses more.">
          <Table data={overLimit} idKey="id" columns={[
            column('stock', 'Stock'), column('held', 'Held'), column('loss', 'Loss of account'),
            signedColumn('move', 'Stock move'), column('sold', 'Why sold'),
          ]} />
        </Panel>
      ) : null}
      {wanted && trades.length && trades.length <= 6 ? (
        trades.map(trade => (
          <Panel key={trade.id} title={`${trade.stock}: ${trade.move}`} note={trade.held}>
            <MetadataList>
              <MetadataListItem label="Profit">{trade.profit}</MetadataListItem>
              <MetadataListItem label="Loss of account">{trade.loss}</MetadataListItem>
              <MetadataListItem label="Why sold">{trade.sold}</MetadataListItem>
              <MetadataListItem label="Why bought">{trade.bought}</MetadataListItem>
            </MetadataList>
          </Panel>
        ))
      ) : trades.length ? (
        <Panel title={wanted ? `${trades.length} matching trades` : `All ${trades.length} trades`}>
          <Table data={trades} idKey="id" density="compact" columns={[
            column('stock', 'Stock'), column('held', 'Held'), signedColumn('move', 'Result'),
            column('profit', 'Profit'), column('sold', 'Why sold'), reasonColumn('bought', 'Why bought', Boolean(wanted)),
          ]} />
        </Panel>
      ) : null}
    </VStack>
  );
}

export function Rules({focus}) {
  return (
    <VStack gap={5}>
      <Panel title="How it decides">
        <Table data={data.rules} idKey="rule" columns={[column('rule', 'Rule'), column('setting', 'Setting')]} />
      </Panel>
      <Panel title="Read before trusting these numbers">
        <VStack gap={2}>
          {data.caveats.map((text, index) => (
            <Banner key={text} id={`caveat-${index}`} status={focus === `caveat-${index}` ? 'success' : 'warning'}
              title={text} />
          ))}
        </VStack>
      </Panel>
      <Text type="supporting" color="secondary">
        Data: <Link href={DATASET}>NSE India Adjusted Equity Panel</Link> by timontunes, CC BY-NC 4.0
        (non-commercial). Historical simulation only, no real money. Not investment advice.
      </Text>
    </VStack>
  );
}
