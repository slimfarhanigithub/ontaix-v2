import { fireEvent, render, screen } from '@testing-library/react';

import { List } from './List';

const rows = Array.from({ length: 3 }, (_, i) => ({ id: i, name: `Row ${i}`, kind: i % 2 ? 'odd' : 'even' }));

function renderList(pageSize = 2) {
  return render(
    <List
      columns={[{ label: 'Name', key: 'name' }]}
      rows={rows}
      rowKey={(r) => r.id}
      searchKeys={['name']}
      filterKey="kind"
      pageSize={pageSize}
      renderRow={(r) => <td>{r.name}</td>}
    />,
  );
}

describe('List', () => {
  // proves: US-001/C12 [part]
  it('names the paging buttons from the message catalogue', () => {
    renderList();
    const previous = screen.getByRole('button', { name: 'Previous' });
    const next = screen.getByRole('button', { name: 'Next' });
    expect((previous as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(next);
    expect((previous as HTMLButtonElement).disabled).toBe(false);
    expect((next as HTMLButtonElement).disabled).toBe(true);
  });

  // proves: US-001/C12 [part]
  it('marks the selected filter chip as pressed, and only that one', () => {
    const { container } = renderList();
    const pressed = () => [...container.querySelectorAll('.filters button')].map((b) => [b.textContent, b.getAttribute('aria-pressed')]);
    expect(pressed()).toEqual([['All', 'true'], ['even', 'false'], ['odd', 'false']]);
    fireEvent.click(screen.getByRole('button', { name: 'odd' }));
    expect(pressed()).toEqual([['All', 'false'], ['even', 'false'], ['odd', 'true']]);
  });
});
