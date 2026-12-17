import { act, fireEvent, render } from '@testing-library/react';

import { OrganizationSettings, PolicySettings } from '../admin/pages/PortalPages';
import type { Settings } from '../api/types';
import { t } from '../i18n/i18n';
import { store } from '../store/store';
import { SKIP_ANIMATION_KEY } from '../store/skipAnimation';
import { DomainsCard } from './DomainsCard';
import { Header } from './Header';
import { Hint } from './Hint';
import { LEGEND, Legend } from './Legend';
import { Tools } from './Tools';
import { useKeyboard } from './useKeyboard';

const settings: Settings = {
  voice: true,
  importDocs: true,
  liveTeaching: true,
  everyoneTeaches: false,
  approvalRequired: true,
  twoApprovers: false,
  autoAttrs: false,
  notifyOwners: true,
  multiCompany: true,
  companyCreation: true,
  crossCompany: true,
  animations: true,
  coverageDefault: false,
  legend: true,
  readOnlyConnectors: true,
  refresh: '15 min',
  agentAccess: true,
  costCap: true,
  llmMonthlyTokenCap: 2_000_000,
  ocrMonthlyPageCap: 1000,
};

function Keys() {
  useKeyboard();
  return null;
}

beforeEach(() => {
  localStorage.removeItem(SKIP_ANIMATION_KEY);
  store.ui.skipAnimation = false;
  store.ui.settings = { ...settings };
  store.ui.legendOff = false;
  store.syncSkip();
});

describe('the relationship legend', () => {
  it('labels each line in one or two words, with the explanation as tooltip and screen-reader text', () => {
    const { container } = render(<Legend />);
    const rows = [...container.querySelectorAll('#legend li.row')];
    expect(rows.map((r) => r.querySelector('b')?.textContent)).toEqual(['Relation', 'Is a', 'Equivalent', 'Conflict', 'Pending']);
    for (const [i, row] of rows.entries()) {
      const label = row.querySelector('b')?.textContent ?? '';
      expect(label.split(' ').length).toBeLessThanOrEqual(2);
      expect(row.getAttribute('title')).toBe(t(LEGEND[i].detail));
      expect(row.querySelector('.sr')?.textContent).toBe(`: ${t(LEGEND[i].detail)}`);
      expect(row.querySelector('svg')?.getAttribute('aria-hidden')).toBe('true');
      expect(row.querySelector('svg text')).toBeNull();
    }
  });

  it('toggles from its button, which names what it controls', () => {
    const { container } = render(<Legend />);
    const toggle = container.querySelector('#legendToggle') as HTMLButtonElement;
    expect(toggle.getAttribute('aria-controls')).toBe('legend');
    expect(toggle.getAttribute('aria-expanded')).toBe('true');
    fireEvent.click(toggle);
    expect(toggle.textContent).toBe('Show legend');
    expect(toggle.getAttribute('aria-expanded')).toBe('false');
    expect(container.querySelector('#legend')?.classList.contains('off')).toBe(true);
  });
});

describe('the canvas docks', () => {
  it('lists the shortcuts one per item, without skip animation or coverage', () => {
    const { container } = render(<Hint />);
    const items = [...container.querySelectorAll('.hint li')].map((li) => li.textContent);
    expect(items).toEqual(['P changes', 'D domains', 'I import · drop a file', 'A arrange', 'click new concept', 'drop on a cell relate', 'wheel zoom', 'F full screen']);
    expect(container.textContent).not.toMatch(/skip|coverage/i);
  });

  it('stacks the domains toggle above its card in the left dock', () => {
    const { container } = render(<DomainsCard />);
    const dock = container.querySelector('.dock-l') as HTMLElement;
    expect([...dock.children].map((c) => c.id)).toEqual(['domainsToggle', 'domains']);
    expect((dock.firstElementChild as HTMLElement).getAttribute('style')).toBeNull();
    expect(dock.firstElementChild?.getAttribute('aria-controls')).toBe('domains');
  });

  it('puts Show changes in the header row after the admin button, never on top of it', () => {
    const { container } = render(<Header />);
    const row = container.querySelector('header .scene > div') as HTMLElement;
    expect([...row.querySelectorAll('button')].map((b) => b.id)).toEqual(['adminOpen', 'panelShow']);
    expect(row.querySelector('#panelShow')?.className).toBe('admin-open');
    expect((row.querySelector('#panelShow') as HTMLElement).style.position).toBe('');
  });
});

describe('Skip animation', () => {
  it('is not a tool button, and neither is Coverage', () => {
    const { container } = render(<Tools />);
    expect(container.querySelector('#skip')).toBeNull();
    expect(container.querySelector('#coverage')).toBeNull();
    expect(container.textContent).not.toMatch(/skip|animations off|coverage/i);
    expect([...container.querySelectorAll('button')].map((b) => b.id)).toEqual(['addCo', 'importBtn', 'arrange']);
  });

  it('the C key does nothing', () => {
    render(<Keys />);
    const before = store.s.COVERAGE;
    act(() => {
      fireEvent.keyDown(window, { key: 'c' });
    });
    expect(store.s.COVERAGE).toBe(before);
  });

  it('still follows the S key, and the tenant turning animations off skips them too', () => {
    render(<Keys />);
    act(() => {
      fireEvent.keyDown(window, { key: 's' });
    });
    expect(store.ui.skipAnimation).toBe(true);
    expect(store.s.SKIP).toBe(true);
    act(() => {
      fireEvent.keyDown(window, { key: 's' });
    });
    expect(store.s.SKIP).toBe(false);
    expect(localStorage.getItem(SKIP_ANIMATION_KEY)).toBe('0');

    store.ui.settings = { ...settings, animations: false };
    store.applySettings();
    expect(store.s.SKIP).toBe(true);
    expect(store.ui.skipAnimation).toBe(false);
  });
});

describe('the setting rows of the Admin portal', () => {
  it('give every row a helper line and a switch that reads its state', () => {
    store.ui.settings = { ...settings };
    for (const Page of [OrganizationSettings, PolicySettings]) {
      const { container, unmount } = render(<Page />);
      const rows = [...container.querySelectorAll('.switch-row')];
      expect(rows.length).toBeGreaterThan(0);
      for (const row of rows) {
        expect(row.querySelector('.sw-help')?.textContent?.trim()).toBeTruthy();
        const sw = row.querySelector('[role="switch"]') as HTMLElement;
        expect(row.querySelector('.sw-state')?.textContent).toBe(sw.getAttribute('aria-checked') === 'true' ? 'Enabled' : 'Disabled');
      }
      unmount();
    }
  });
});
