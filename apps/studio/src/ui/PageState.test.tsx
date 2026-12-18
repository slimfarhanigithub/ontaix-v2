import { render } from '@testing-library/react';

import { PageStateView, type PageState } from './PageState';

const draw = (state: PageState) => render(<PageStateView state={state} skeleton={null}>{null}</PageStateView>).container;

describe('the page state', () => {
  it('with a reference, the error asks to give it to support and shows it', () => {
    const c = draw({ kind: 'error', failed: { key: 'state.failed', params: { page: 'Cost' } }, reference: 'R-42', onRetry: () => {} });
    expect(c.textContent).toContain('Nothing was changed. Try again, or give this reference to support.');
    expect(c.textContent).toContain('Reference R-42');
  });

  it('with no reference, the error never mentions one', () => {
    const c = draw({ kind: 'error', failed: { key: 'state.failed', params: { page: 'Cost' } }, reference: null, onRetry: () => {} });
    expect(c.textContent).toContain('Nothing was changed. Try again.');
    expect(c.textContent).not.toMatch(/reference/i);
  });

  it('no data, for a person who may not bind, names the owners who can', () => {
    const c = draw({ kind: 'no-data', canBind: 'ask-owner', domainProduct: 'Sales' });
    expect(c.textContent).toBe('No data behind itThe owners of Sales can bind it.');
    expect(c.querySelector('button')).toBeNull();
  });

  it('no data, for a person who may bind, offers Bind data', () => {
    const c = draw({ kind: 'no-data', canBind: 'bind', onBind: () => {} });
    expect(c.querySelector('button')?.textContent).toBe('Bind data');
  });
});
