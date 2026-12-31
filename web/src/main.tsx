import { StrictMode, Suspense, lazy } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, NavLink, Route, Routes, useLocation } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import './index.css';
import { cx, Loading } from './components/ui';
import { loadSpritePlaceholders } from './lib/poke';
import { IconBook, IconBuild, IconFile, IconFlask, IconList, IconPlay, IconScale, IconSwords, IconTarget, IconTrophy } from './components/icons';

const Teams = lazy(() => import('./pages/Teams'));
const TeamPlan = lazy(() => import('./pages/TeamPlan'));
const Battle = lazy(() => import('./pages/Battle'));
const Builder = lazy(() => import('./pages/Builder'));
const Draft = lazy(() => import('./pages/Draft'));
const Opponent = lazy(() => import('./pages/Opponent'));
const Simulator = lazy(() => import('./pages/Simulator'));
const Audit = lazy(() => import('./pages/Audit'));
const Strategies = lazy(() => import('./pages/Strategies'));
const Reports = lazy(() => import('./pages/Reports'));
const Rules = lazy(() => import('./pages/Rules'));

const NAV = [
  { to: '/', label: 'Teams', icon: IconTrophy, end: true },
  { to: '/battle', label: 'Battle', icon: IconSwords },
  { to: '/builder', label: 'Builder', icon: IconBuild },
  { to: '/draft', label: 'Draft', icon: IconList },
  { to: '/opponent', label: 'Opponent', icon: IconTarget },
  { to: '/simulator', label: 'Simulator', icon: IconPlay },
  { to: '/audit', label: 'AI audit', icon: IconFlask },
  { to: '/strategies', label: 'Strategies', icon: IconBook },
  { to: '/reports', label: 'Reports', icon: IconFile },
  { to: '/rules', label: 'Rules', icon: IconScale },
];

function Shell() {
  const loc = useLocation();
  const inBattle = loc.pathname.startsWith('/battle');
  return (
    <div className="min-h-full flex flex-col md:flex-row">
      <nav className="md:w-[86px] md:h-screen md:sticky md:top-0 shrink-0 bg-panel border-b md:border-b-0 md:border-r border-line flex md:flex-col items-center gap-1 px-2 py-2 md:py-4 overflow-x-auto z-20">
        <div className="hidden md:grid place-items-center mb-3" title="Cobblemon Draft Lab">
          <img src="https://play.pokemonshowdown.com/sprites/itemicons/poke-ball.png" width={34} height={34} className="pixel" alt="" />
        </div>
        {NAV.map(n => (
          <NavLink key={n.to} to={n.to} end={n.end}
            className={({ isActive }) => cx('flex md:flex-col items-center justify-center gap-1 md:gap-0.5 rounded-xl min-h-11 px-3 md:px-1 md:w-[70px] md:h-[58px] text-[11px] font-semibold shrink-0 transition-colors',
              isActive ? 'bg-raise text-ink' : 'text-mute hover:text-ink hover:bg-panel2')}>
            {({ isActive }) => (<><n.icon className={isActive ? 'text-accent' : ''} /><span>{n.label}</span></>)}
          </NavLink>
        ))}
      </nav>
      <main className={cx('flex-1 min-w-0', inBattle ? '' : 'px-4 sm:px-8 py-6 sm:py-8 max-w-[1320px] w-full mx-auto')}>
        <Suspense fallback={<Loading />}>
          <AnimatePresence mode="wait">
            <motion.div key={loc.pathname.split('/')[1]} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.15 }} className="h-full">
              <Routes location={loc}>
                <Route path="/" element={<Teams />} />
                <Route path="/team/:id" element={<TeamPlan />} />
                <Route path="/battle" element={<Battle />} />
                <Route path="/builder" element={<Builder />} />
                <Route path="/draft" element={<Draft />} />
                <Route path="/opponent" element={<Opponent />} />
                <Route path="/simulator" element={<Simulator />} />
                <Route path="/audit" element={<Audit />} />
                <Route path="/strategies" element={<Strategies />} />
                <Route path="/reports" element={<Reports />} />
                <Route path="/rules" element={<Rules />} />
              </Routes>
            </motion.div>
          </AnimatePresence>
        </Suspense>
      </main>
    </div>
  );
}

loadSpritePlaceholders();
createRoot(document.getElementById('root')!).render(
  <StrictMode><BrowserRouter><Shell /></BrowserRouter></StrictMode>,
);
