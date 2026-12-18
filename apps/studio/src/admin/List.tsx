/**
 * The admin list: search box, filter pills, sortable sticky header, footer count and paging.
 * Markup from `renderList` in reference/ontaix-studio-reference.html line 921; the model is
 * ./listModel.
 */
import { useState, type CSSProperties, type ReactNode } from 'react';

import { useT } from '../i18n/i18n';
import { countText, EMPTY_QUERY, filterValues, toggleSort, viewList, type ListQuery, type Row } from './listModel';

export interface Column {
  label: string;
  key?: string;
  num?: boolean;
  w?: string;
  /** An owner addition: the header cell carries `data-ox-new`, and so do its cells, so the screenshot suite hides both. */
  ox?: boolean;
}

export interface ListProps<R extends Row> {
  columns: Column[];
  rows: R[];
  rowKey: (r: R) => string | number;
  searchKeys: string[];
  filterKey?: string;
  pageSize?: number;
  /** The cells of one row. */
  renderRow: (r: R) => ReactNode;
  footer?: (list: R[]) => string;
  height?: string;
  /** Owner additions shown under the filters, hidden from the screenshot suite. */
  extra?: ReactNode;
  /** A click on a row outside its action buttons. */
  onRowClick?: (r: R) => void;
  /** The placeholder of the search field; `Search…` when absent. */
  placeholder?: string;
  /** The order of the filter chips, by value; alphabetical when absent. */
  filterOrder?: readonly string[];
  /** The words of a filter chip; the value itself when absent. */
  filterLabel?: (value: string) => string;
  /** Actions of the list, after the chips; a function receives the rows the search and the filter keep. */
  toolbar?: ReactNode | ((matching: R[]) => ReactNode);
  /** `data-testid` of the table. */
  testId?: string;
}

const thStyle = (c: Column): CSSProperties => ({
  cursor: 'pointer',
  ...(c.num ? { textAlign: 'right' } : {}),
  ...(c.w ? { width: c.w } : {}),
});

export function List<R extends Row>({ columns, rows, rowKey, searchKeys, filterKey, pageSize = 50, renderRow, footer, height, extra, onRowClick, placeholder, filterOrder, filterLabel, toolbar, testId }: ListProps<R>) {
  const t = useT();
  const [query, setQuery] = useState<ListQuery>(EMPTY_QUERY);

  const view = viewList(rows, { searchKeys, filterKey, pageSize }, query);
  const found = filterValues(rows, filterKey);
  const filters = filterOrder ? filterOrder.filter((f) => found.includes(f)) : found;
  return (
    <>
      <div className="lst-top">
        <input
          className="search"
          placeholder={placeholder ?? t('admin.list.searchPlaceholder')}
          value={query.q}
          onChange={(e) => setQuery({ ...query, q: e.target.value, page: 0 })}
        />
        <div className="filters">
          {filters.length > 1
            ? [
                <button key="" data-f="" className={query.filter === null ? 'on' : undefined} aria-pressed={query.filter === null} onClick={() => setQuery({ ...query, filter: null, page: 0 })}>
                  {t('admin.list.all')}
                </button>,
                ...filters.map((f) => (
                  <button key={f} data-f={f} className={query.filter === f ? 'on' : undefined} aria-pressed={query.filter === f} onClick={() => setQuery({ ...query, filter: f, page: 0 })}>
                    {filterLabel ? filterLabel(f) : f}
                  </button>
                )),
              ]
            : null}
        </div>
        {toolbar ? <div className="lst-tools">{typeof toolbar === 'function' ? toolbar(view.matching) : toolbar}</div> : null}
        {extra ? (
          <div data-ox-new="" style={{ display: 'flex', gap: '8px' }}>
            {extra}
          </div>
        ) : null}
      </div>
      <div className="lst-wrap" style={height ? { maxHeight: height } : undefined}>
        <table className="tbl" data-testid={testId}>
          <thead>
            <tr>
              {columns.map((c, i) => (
                <th key={i} data-i={i} className={c.num ? 'num' : undefined} data-ox-new={c.ox ? '' : undefined} style={thStyle(c)} onClick={() => setQuery(toggleSort(query, c.key))}>
                  {c.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {view.items.length ? (
              view.items.map((r) => (
                <tr
                  key={rowKey(r)}
                  style={onRowClick ? { cursor: 'pointer' } : undefined}
                  onClick={onRowClick ? (e) => !(e.target as Element).closest('.act') && onRowClick(r) : undefined}
                >
                  {renderRow(r)}
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={columns.length} style={{ color: 'var(--ink-3)' }}>
                  {t('admin.list.nothingMatches')}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="lst-foot">
        <span className="count">{countText(view.matching.length, rows.length, footer ? footer(view.matching) : null)}</span>
        <div className="pg">
          <button data-pg="-1" aria-label={t('common.table.previous')} disabled={view.page === 0} onClick={() => setQuery({ ...query, page: view.page - 1 })}>
            ‹
          </button>
          <span className="pgl">{`${view.page + 1} / ${view.pages}`}</span>
          <button data-pg="1" aria-label={t('common.table.next')} disabled={view.page >= view.pages - 1} onClick={() => setQuery({ ...query, page: view.page + 1 })}>
            ›
          </button>
        </div>
      </div>
    </>
  );
}
