import {VStack, HStack} from '@astryxdesign/core/Layout';
import {Grid} from '@astryxdesign/core/Grid';
import {Text, Heading} from '@astryxdesign/core/Text';
import {Card} from '@astryxdesign/core/Card';
import {Icon} from '@astryxdesign/core/Icon';
import {Token} from '@astryxdesign/core/Token';
import {Collapsible} from '@astryxdesign/core/Collapsible';
import {proportional} from '@astryxdesign/core/Table';

const TONES = {
  Met: 'green', Within: 'green', 'Not triggered': 'green', Helped: 'green', BUY: 'green',
  Missed: 'red', Breached: 'red', Triggered: 'red', SELL: 'red', HOLD: 'yellow',
};

const WIDE = {name: 200, result: 220, target: 200, reason: 260, run: 180, held: 180, rule: 130, setting: 280, bought: 220, sold: 140, stock: 120};

export const tone = status => TONES[status] ?? 'default';

const signTone = text => (text.startsWith('+') ? 'green' : text.startsWith('-') ? 'red' : 'default');

export const column = (key, header, renderCell) => ({
  key,
  header,
  width: proportional(key in WIDE ? 2 : 1, {minWidth: WIDE[key] ?? (/^m\d+$/.test(key) ? 72 : 96)}),
  ...(renderCell ? {renderCell} : {}),
});

export const signedColumn = (key, header) =>
  column(key, header, row => <Token size="sm" color={signTone(row[key])} label={row[key]} />);

export const statusColumn = (key, header) =>
  column(key, header, row => <Token size="sm" color={tone(row[key])} label={row[key]} />);

export const reasonColumn = (key, header, isOpen) =>
  column(key, header, row =>
    isOpen ? (
      <Text type="supporting" color="secondary">{row[key]}</Text>
    ) : (
      <Collapsible trigger={<Text type="supporting">Show reason</Text>} defaultIsOpen={false}>
        <Text type="supporting" color="secondary">{row[key]}</Text>
      </Collapsible>
    ));

export function Panel({id, isFocused, title, note, children}) {
  return (
    <Card padding={5} id={id} variant={isFocused ? 'green' : 'default'}>
      <VStack gap={4}>
        <VStack gap={1}>
          <Heading level={3} accessibilityLevel={2}>{title}</Heading>
          {note ? <Text type="supporting" color="secondary">{note}</Text> : null}
        </VStack>
        {children}
      </VStack>
    </Card>
  );
}

export function Stat({id, isFocused, label, value, note, icon, variant, children}) {
  return (
    <Card padding={4} id={id} variant={isFocused ? 'green' : variant ?? 'default'}>
      <VStack gap={2}>
        <HStack gap={2} hAlign="between" vAlign="center">
          <Text type="supporting" color="secondary">{label}</Text>
          {icon ? <Icon icon={icon} size="sm" color="secondary" /> : null}
        </HStack>
        <Text type="display-3" weight="bold" hasTabularNumbers>{value}</Text>
        {children}
        {note ? <Text type="supporting" color="secondary">{note}</Text> : null}
      </VStack>
    </Card>
  );
}

export function Stats({children}) {
  return <Grid columns={{minWidth: 160, max: 3, repeat: 'fit'}} gap={3}>{children}</Grid>;
}
