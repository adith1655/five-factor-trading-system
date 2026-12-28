import {useEffect, useState} from 'react';
import {VStack, HStack} from '@astryxdesign/core/Layout';
import {Grid} from '@astryxdesign/core/Grid';
import {Text, Heading} from '@astryxdesign/core/Text';
import {Card} from '@astryxdesign/core/Card';
import {Button} from '@astryxdesign/core/Button';
import {Slider} from '@astryxdesign/core/Slider';
import {Token} from '@astryxdesign/core/Token';
import {useMediaQuery} from '@astryxdesign/core/hooks';
import {ReplayChart} from './charts';

const STEP_MS = 280;

function verdict(day, halt) {
  if (day.date === halt) return 'Hard stop';
  if (day.buys.length && day.sells.length) return 'Buy and sell';
  if (day.buys.length) return 'Buy';
  if (day.sells.length) return 'Sell';
  return day.holds ? 'Hold' : 'Stay out';
}

function Calls({label, color, stocks}) {
  if (!stocks.length) return null;
  return (
    <HStack gap={1} wrap="wrap">
      {stocks.map(stock => <Token key={stock} size="sm" color={color} label={`${label} ${stock}`} />)}
    </HStack>
  );
}

export function Replay({period}) {
  const days = period.replay;
  const last = days.length - 1;
  const wantsStill = useMediaQuery('(prefers-reduced-motion: reduce)');
  const first = Math.max(0, days.findIndex(entry => entry.buys.length) - 1);
  const [index, setIndex] = useState(first);
  const [isPlaying, setPlaying] = useState(() => !window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const day = days[index];
  const isDone = index === last;

  useEffect(() => {
    if (!isPlaying || isDone) return undefined;
    const timer = setTimeout(() => setIndex(index + 1), STEP_MS);
    return () => clearTimeout(timer);
  }, [index, isPlaying, isDone]);

  const toggle = () => {
    if (isDone) {
      setIndex(first);
      setPlaying(true);
      return;
    }
    setPlaying(!isPlaying);
  };

  return (
    <Card padding={5}>
      <VStack gap={4}>
        <Heading level={2}>Replay the unseen test, day by day</Heading>
        <Grid columns={{minWidth: 300, max: 2}} gap={5}>
          <ReplayChart days={days} index={index} />
          <VStack gap={3}>
            <Text type="supporting" color="secondary">{day.date}</Text>
            <Text type="display-2" weight="bold">{verdict(day, period.halt)}</Text>
            <Text hasTabularNumbers>
              System Rs {day.system.toFixed(2)} lakh. NIFTYBEES Rs {day.nifty.toFixed(2)} lakh. Holding {day.holds}.
            </Text>
            <Calls label="Buy" color="green" stocks={day.buys} />
            <Calls label="Sell" color="red" stocks={day.sells} />
            {isDone ? (
              <Text color="secondary" textWrap="pretty">
                The hard stop ended trading. The account did not change again up to {period.curve.at(-1).date}.
              </Text>
            ) : null}
          </VStack>
        </Grid>
        <Slider label="Replay day" isLabelHidden value={index} min={0} max={last} valueDisplay="none"
          formatValue={value => days[value].date}
          onChange={value => { setIndex(value); setPlaying(false); }} />
        <HStack gap={2} vAlign="center" wrap="wrap">
          <Button label={isDone ? 'Play again' : isPlaying ? 'Pause' : 'Play'} variant="secondary" onClick={toggle} />
          <Text type="supporting" color="secondary">
            Green is the system, orange is NIFTYBEES. Calls are made at the close and filled at the next open.
            {wantsStill ? ' Autoplay is off because your device asks for less motion.' : ''}
          </Text>
        </HStack>
      </VStack>
    </Card>
  );
}
