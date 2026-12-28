import {useState} from 'react';
import {VStack, HStack} from '@astryxdesign/core/Layout';
import {Grid} from '@astryxdesign/core/Grid';
import {Text, Heading} from '@astryxdesign/core/Text';
import {Card} from '@astryxdesign/core/Card';
import {List, ListItem} from '@astryxdesign/core/List';
import {Token} from '@astryxdesign/core/Token';
import {useMediaQuery} from '@astryxdesign/core/hooks';
import {corner, pentagon} from './brand';
import {tone} from './parts';

const ACCENT = 'var(--color-data-categorical-green)';
const NAMES = ['Momentum', 'Volume', 'Delivery', 'Insider', 'Foreign'];
const INK = {fill: 'var(--color-text-primary)', fontSize: 15, fontWeight: 600};
const FAINT = {fill: 'var(--color-text-secondary)', fontSize: 14};
const VERBS = {BUY: 'Buy', SELL: 'Sell', HOLD: 'Hold', 'STAY OUT': 'Stay out'};

const color = action => (action === 'STAY OUT' ? 'yellow' : action === 'HOLD' ? 'gray' : tone(action));

function Bars({scores}) {
  return (
    <svg width="80" height="30" aria-hidden="true">
      {scores.map((value, index) => (
        <rect key={NAMES[index]} x={index * 17} y={30 - Math.max(3, value * 30)} width="12"
          height={Math.max(3, value * 30)} rx="3" fill={ACCENT} />
      ))}
    </svg>
  );
}

function Radar({scores}) {
  return (
    <svg width="100%" viewBox="0 0 430 330" role="img"
      aria-label={NAMES.map((name, index) => `${name} ${scores[index].toFixed(2)}`).join(', ')}
      style={{display: 'block', maxWidth: 460, marginInline: 'auto'}}>
      {[0.33, 0.66, 1].map(size => (
        <polygon key={size} points={pentagon(125 * size, 215, 170)} fill="none" stroke="var(--color-border)" />
      ))}
      <polygon points={scores.map((value, index) => corner(index, 125 * value, 215, 170).join(',')).join(' ')}
        fill={ACCENT} fillOpacity="0.2" stroke={ACCENT} strokeWidth="2.5" strokeLinejoin="round" />
      {NAMES.map((name, index) => {
        const [x, y] = corner(index, 158, 215, 170);
        return (
          <g key={name}>
            <text x={x} y={y} textAnchor="middle" style={INK}>{name}</text>
            <text x={x} y={y + 18} textAnchor="middle" style={FAINT}>{scores[index].toFixed(2)}</text>
          </g>
        );
      })}
    </svg>
  );
}

export function Decisions({period, stock}) {
  const {rows, date, counts} = period.decisions;
  const [picked, setPicked] = useState(null);
  const isStacked = useMediaQuery('(max-width: 900px)');
  const selected = rows.find(row => row.id === picked) ?? rows.find(row => row.stock === stock) ?? rows[0];
  return (
    <VStack gap={4}>
      <Text color="secondary" textWrap="pretty">
        What the system did on {date}, decided at the close and filled at the next open. That day: {counts}. Up to
        four of each are shown. Bars are momentum, volume, delivery, insider and foreign scores.
      </Text>
      <Grid columns={{minWidth: 260, max: 2}} gap={4} align="start">
        <Card padding={2}>
          <List hasDividers>
            {rows.map(row => (
              <ListItem key={row.id} label={row.stock} isSelected={row.id === selected.id}
                onClick={() => {
                  setPicked(row.id);
                  if (isStacked) document.getElementById('why')?.scrollIntoView({behavior: 'smooth'});
                }}
                startContent={<Token color={color(row.action)} label={VERBS[row.action]} />}
                description={<Text type="supporting" color="secondary">{row.note}</Text>}
                endContent={row.scores ? <Bars scores={row.scores} /> : null} />
            ))}
          </List>
        </Card>
        <Card padding={5} id="why">
          <VStack gap={4}>
            <Heading level={2}>{VERBS[selected.action]}: {selected.stock}</Heading>
            {selected.scores ? <Radar scores={selected.scores} /> : null}
            <HStack>
              <Text textWrap="pretty">{selected.reason}</Text>
            </HStack>
          </VStack>
        </Card>
      </Grid>
    </VStack>
  );
}
