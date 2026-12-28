import {VStack, HStack} from '@astryxdesign/core/Layout';
import {Grid} from '@astryxdesign/core/Grid';
import {Text, Heading} from '@astryxdesign/core/Text';
import {Card} from '@astryxdesign/core/Card';
import {Button} from '@astryxdesign/core/Button';
import {Link} from '@astryxdesign/core/Link';
import {MediaTheme} from '@astryxdesign/core/theme';
import {corner, pentagon} from './brand';
import {EquityChart} from './charts';
import {Replay} from './replay';
import data from './data.json';

const ACCENT = 'var(--color-data-categorical-green)';
const NAME = {fill: 'var(--color-text-primary)', fontSize: 24, fontWeight: 700};
const ROLE = {fill: 'var(--color-text-secondary)', fontSize: 19};

const CORNERS = [
  {name: 'Momentum', role: 'Weight 40%', anchor: 'middle', dx: 0, dy: -46},
  {name: 'Volume surge', role: 'Weight 20%', anchor: 'start', dx: 18, dy: -4},
  {name: 'Delivery %', role: 'Weight 20%', anchor: 'middle', dx: 16, dy: 36},
  {name: 'Insider buying', role: 'Weight 20%', anchor: 'middle', dx: -16, dy: 36},
  {name: 'Foreign money', role: 'Sets 0 to 10 slots', anchor: 'end', dx: -18, dy: -4},
];

const STEPS = [
  ['1. Score', 'Every day the 500 most traded NSE stocks are scored on price momentum, volume, delivery and insider filings.'],
  ['2. Decide', 'Foreign positioning sets how many positions may be open. Each call is buy, sell, hold or stay out, with its reason.'],
  ['3. Limit', 'Position sizes aim at a 1% loss per trade. Stop-losses, a drawdown pause and a hard stop guard the account.'],
  ['4. Test', 'Costs and slippage are charged, and the last period stays unseen until the final run.'],
];

function FactorPentagon() {
  return (
    <svg width="100%" viewBox="-90 0 780 500" role="group" aria-label="The five factors" style={{display: 'block'}}>
      <polygon points={pentagon(170, 300, 250)} fill={ACCENT} fillOpacity="0.08" stroke={ACCENT} strokeWidth="2.5"
        strokeLinejoin="round" />
      <polygon points={pentagon(105, 300, 250)} fill={ACCENT} fillOpacity="0.08" stroke={ACCENT} strokeOpacity="0.4" />
      {CORNERS.map((entry, index) => {
        const [x, y] = corner(index, 170, 300, 250);
        return (
          <a key={entry.name} href="#factors" aria-label={`${entry.name}, ${entry.role}`}>
            <line x1="300" y1="250" x2={x} y2={y} stroke={ACCENT} strokeOpacity="0.35" />
            <circle cx={x} cy={y} r="9" fill={ACCENT} />
            <text x={x + entry.dx} y={y + entry.dy} textAnchor={entry.anchor} style={NAME}>{entry.name}</text>
            <text x={x + entry.dx} y={y + entry.dy + 25} textAnchor={entry.anchor} style={ROLE}>{entry.role}</text>
          </a>
        );
      })}
      <circle cx="300" cy="250" r="62" fill="var(--color-background-card)" stroke={ACCENT} strokeWidth="2" />
      <text x="300" y="245" textAnchor="middle" style={NAME}>Buy, sell</text>
      <text x="300" y="270" textAnchor="middle" style={ROLE}>or stay out</text>
    </svg>
  );
}

const HEADLINE = {fontFamily: "'Unbounded', sans-serif", fontSize: 'clamp(30px, 4vw, 62px)', lineHeight: 1.12};

function Hero() {
  const test = data.periods.find(period => period.id === 'test');
  return (
    <VStack gap={3}>
      <MediaTheme mode="dark">
        <Card padding={8} style={{background: 'var(--color-hero)', border: 0}}>
          <Grid columns={{minWidth: 320, max: 2}} gap={8} align="end">
            <Heading level={1} style={HEADLINE}>
              We tested it.<br />It lost {test.returns[0].total.replace('-', '')}.
            </Heading>
            <VStack gap={4}>
              <Text type="large" textWrap="pretty">
                Five factors decide whether to buy, sell or stay out of NSE stocks. On data it had never seen,
                simply holding the index did better, so do not trade it.
              </Text>
              <HStack gap={3} wrap="wrap">
                <Button label="See why it failed" variant="primary" size="lg" href="#overview" />
                <Button label="See its decisions" variant="secondary" size="lg" href="#decisions" />
              </HStack>
            </VStack>
          </Grid>
        </Card>
      </MediaTheme>
      <Replay period={test} />
      <Card padding={5}>
        <VStack gap={3}>
          <Heading level={2}>What Rs 10 lakh became on unseen data</Heading>
          <EquityChart curve={test.curve} halt={test.halt} height={360} />
        </VStack>
      </Card>
    </VStack>
  );
}

export function Landing() {
  const results = [...data.periods].reverse();
  return (
    <VStack gap={10} id="page-top">
      <Hero />
      <Grid columns={{minWidth: 340, max: 2}} gap={8} align="center">
        <VStack gap={3}>
          <Heading level={2}>Five factors, one decision</Heading>
          <Text type="large" color="secondary" textWrap="pretty">
            Four scores rank the stocks. Foreign money sets how many the system may hold. Pick a corner to see
            whether that factor helped.
          </Text>
          <Link href="PROPOSAL.pdf">Read the one-page proposal</Link>
        </VStack>
        <FactorPentagon />
      </Grid>
      <VStack gap={4}>
        <Heading level={2}>How it works</Heading>
        <Grid columns={{minWidth: 190, max: 4}} gap={3}>
          {STEPS.map(([title, body]) => (
            <Card key={title} padding={5}>
              <VStack gap={2}>
                <Heading level={3}>{title}</Heading>
                <Text color="secondary">{body}</Text>
              </VStack>
            </Card>
          ))}
        </Grid>
      </VStack>
      <VStack gap={4}>
        <Heading level={2}>What happened</Heading>
        <Grid columns={{minWidth: 220, max: 3}} gap={3}>
          {results.map(period => (
            <Card key={period.id} padding={5} variant={period.id === 'test' ? 'red' : 'default'}>
              <VStack gap={2}>
                <Text type="supporting" color="secondary">{period.label}: {period.range}</Text>
                <Text type="display-2" weight="bold" hasTabularNumbers>{period.returns[0].total}</Text>
                <Text type="supporting" color="secondary">
                  {period.returns[1].name.split(' (')[0]}: {period.returns[1].total}
                </Text>
              </VStack>
            </Card>
          ))}
        </Grid>
      </VStack>
      <Text type="supporting" color="secondary">
        Historical simulation only, no real money. Not investment advice. <Link href="#rules">Rules and caveats</Link>
      </Text>
    </VStack>
  );
}
