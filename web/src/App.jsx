import {useEffect, useRef, useState} from 'react';
import {VStack, HStack} from '@astryxdesign/core/Layout';
import {AppShell} from '@astryxdesign/core/AppShell';
import {TopNav} from '@astryxdesign/core/TopNav';
import {SideNav, SideNavItem} from '@astryxdesign/core/SideNav';
import {Text, Heading} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Link} from '@astryxdesign/core/Link';
import {IconButton} from '@astryxdesign/core/IconButton';
import {Icon} from '@astryxdesign/core/Icon';
import {Banner} from '@astryxdesign/core/Banner';
import {CommandPalette} from '@astryxdesign/core/CommandPalette';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {useMediaQuery} from '@astryxdesign/core/hooks';
import {
  HomeIcon, ChartBarIcon, AdjustmentsHorizontalIcon, ArrowsRightLeftIcon, ShieldCheckIcon,
  MagnifyingGlassIcon, MoonIcon, SunIcon, DocumentTextIcon, ScaleIcon,
} from '@heroicons/react/24/outline';
import {Factors, Overview, Performance, Rules, Trades} from './views';
import {VIEWS, findTarget, searchSource} from './search';
import {Logo} from './brand';
import {Landing} from './landing';
import {Decisions} from './decisions';
import data from './data.json';

const VIEW_ICONS = {
  decisions: ScaleIcon,
  overview: HomeIcon,
  performance: ChartBarIcon,
  factors: AdjustmentsHorizontalIcon,
  trades: ArrowsRightLeftIcon,
  rules: ShieldCheckIcon,
};

const WITH_PERIOD = ['decisions', 'performance', 'factors', 'trades'];

const viewFromHash = () => {
  const id = window.location.hash.slice(1);
  return VIEWS.some(view => view.id === id) ? id : 'home';
};

export default function App({mode, onToggleMode}) {
  const [view, setView] = useState(viewFromHash);
  const [periodId, setPeriodId] = useState('test');
  const [stock, setStock] = useState('');
  const [focus, setFocus] = useState('');
  const [isSearching, setSearching] = useState(false);
  const isPhone = useMediaQuery('(max-width: 640px)');
  const period = data.periods.find(entry => entry.id === periodId);
  const isHome = view === 'home';
  const title = VIEWS.find(entry => entry.id === view)?.label;

  const chooseRef = useRef(null);

  useEffect(() => {
    const onHash = () => setView(viewFromHash());
    const onKey = event => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setSearching(true);
      }
    };
    const onEnter = event => {
      const input = event.target;
      if (event.key !== 'Enter' || input.getAttribute?.('role') !== 'combobox') return;
      if (input.getAttribute('aria-activedescendant')) return;
      const [first] = searchSource.search(input.value);
      if (!first) return;
      event.preventDefault();
      chooseRef.current(first.id);
    };
    window.addEventListener('keydown', onEnter, true);
    window.addEventListener('hashchange', onHash);
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onEnter, true);
      window.removeEventListener('hashchange', onHash);
      window.removeEventListener('keydown', onKey);
    };
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      if (focus) {
        document.getElementById(focus)?.scrollIntoView({block: 'center'});
        return;
      }
      let node = document.getElementById('page-top');
      while (node) {
        node.scrollTop = 0;
        node = node.parentElement;
      }
    }, 120);
    return () => clearTimeout(timer);
  }, [view, focus]);

  const open = next => {
    window.location.hash = next;
    setView(next);
    setFocus('');
  };

  const choose = id => {
    const target = findTarget(id);
    setSearching(false);
    if (!target) return;
    if (target.toggle) {
      onToggleMode();
      return;
    }
    open(target.view);
    if (target.period) setPeriodId(target.period);
    setStock(target.stock ?? '');
    setFocus(target.focus ?? '');
  };
  chooseRef.current = choose;

  return (
    <AppShell
      key={isHome ? 'home' : 'report'}
      height="fill"
      contentPadding={isPhone ? 3 : 6}
      topNav={
        <TopNav
          label="Main"
          heading={
            <Link href="#home" label="PENTALGO home" isStandalone>
              <Logo height={isPhone ? 20 : 26} />
            </Link>
          }
          endContent={
            <HStack gap={2} vAlign="center">
              {isPhone ? (
                <IconButton label="Search" variant="secondary" icon={<Icon icon={MagnifyingGlassIcon} />}
                  onClick={() => setSearching(true)} />
              ) : (
                <Button label="Search (Ctrl K)" variant="secondary" icon={<Icon icon={MagnifyingGlassIcon} size="sm" />}
                  onClick={() => setSearching(true)} />
              )}
              <IconButton label={mode === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'} variant="ghost"
                icon={<Icon icon={mode === 'dark' ? SunIcon : MoonIcon} />} onClick={onToggleMode} />
              <IconButton label="Proposal (PDF)" variant="ghost" href="PROPOSAL.pdf"
                icon={<Icon icon={DocumentTextIcon} />} />
            </HStack>
          }
        />
      }
      sideNav={isHome ? undefined : (
        <SideNav>
          {VIEWS.map(entry => (
            <SideNavItem key={entry.id} label={entry.label} icon={VIEW_ICONS[entry.id]}
              isSelected={view === entry.id} onClick={() => { setStock(''); open(entry.id); }} />
          ))}
        </SideNav>
      )}>
      {isHome ? <Landing /> : (
      <VStack gap={5} id="page-top">
        <HStack gap={3} hAlign="between" vAlign="center" wrap="wrap">
          <VStack gap={1}>
            {view === 'overview' ? (
              <Text type="large" weight="semibold">Overview</Text>
            ) : (
              <Heading level={1}>{title}</Heading>
            )}
            <Text type="supporting" color="secondary">
              {WITH_PERIOD.includes(view) ? `${period.label}: ${period.range}` : 'NSE equities backtest research'}
            </Text>
          </VStack>
          {WITH_PERIOD.includes(view) ? (
            <SegmentedControl label="Period" value={periodId} onChange={setPeriodId} size="sm">
              {data.periods.map(entry => (
                <SegmentedControlItem key={entry.id} value={entry.id} label={entry.label} />
              ))}
            </SegmentedControl>
          ) : null}
        </HStack>
        {WITH_PERIOD.includes(view) && periodId !== 'test' ? (
          <Banner status="warning" title={`${period.label} data, not the unseen test.`} />
        ) : null}
        {view === 'decisions' ? <Decisions key={periodId + stock} period={period} stock={stock} /> : null}
        {view === 'overview' ? <Overview focus={focus} /> : null}
        {view === 'performance' ? <Performance period={period} /> : null}
        {view === 'factors' ? <Factors period={period} focus={focus} /> : null}
        {view === 'trades' ? <Trades period={period} stock={stock} onStockChange={setStock} /> : null}
        {view === 'rules' ? <Rules focus={focus} /> : null}
      </VStack>
      )}
      <CommandPalette
        isOpen={isSearching}
        onOpenChange={setSearching}
        onValueChange={choose}
        searchSource={searchSource}
        label="Search stocks, factors, rules and pages"
        emptySearchText="Nothing matched. Try a stock symbol, a factor or a rule."
        renderItem={entry => (
          <VStack gap={0.5}>
            <Text maxLines={2}>{entry.label}</Text>
            <Text type="supporting" color="secondary" maxLines={1}>{entry.auxiliaryData.detail}</Text>
          </VStack>
        )}
      />
    </AppShell>
  );
}
