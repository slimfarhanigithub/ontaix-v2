/**
 * The command menu: a dialog opened by Ctrl or Cmd + K anywhere, or by the search of the header.
 * With nothing typed it lists the actions of the page; with text typed, the pages of the person's
 * areas and the actions that match, eight of each at most. Down and Up move, Enter opens or runs,
 * Escape closes and gives the focus back to where it was.
 */
import { Fragment, useEffect, useId, useRef, useState, useSyncExternalStore, type KeyboardEvent as ReactKeyboardEvent, type ReactNode } from 'react';
import { useLocation, useNavigate } from 'react-router';

import { t } from '../i18n/i18n';
import { trapTab } from '../shell/Dialog';
import { actionCommands, pageCommands, type ActionCommand, type PageCommand } from './commands';
import { matchRanges } from './match';
import { meStore, useMe } from './meStore';

const MAX_PER_GROUP = 8;

type Listener = () => void;

/** Whether the command menu is open, for the header's search and the key. */
class CommandMenuState {
  open = false;
  private listeners = new Set<Listener>();
  subscribe = (fn: Listener) => {
    this.listeners.add(fn);
    return () => {
      this.listeners.delete(fn);
    };
  };
  get = () => this.open;
  set(open: boolean): void {
    this.open = open;
    for (const fn of this.listeners) fn();
  }
}

export const commandMenu = new CommandMenuState();

type Result = (PageCommand | ActionCommand) & { ranges: [number, number][] };

function Name({ name, ranges }: { name: string; ranges: [number, number][] }) {
  const parts: ReactNode[] = [];
  let at = 0;
  ranges.forEach(([s, e], i) => {
    if (s > at) parts.push(name.slice(at, s));
    parts.push(<b key={i}>{name.slice(s, e)}</b>);
    at = e;
  });
  parts.push(name.slice(at));
  return <span className="cmd-name">{parts}</span>;
}

export function CommandMenu() {
  const open = useSyncExternalStore(commandMenu.subscribe, commandMenu.get, commandMenu.get);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && !e.altKey && (e.key === 'k' || e.key === 'K')) {
        e.preventDefault();
        meStore.load();
        commandMenu.set(true);
      }
    };
    addEventListener('keydown', onKey);
    return () => removeEventListener('keydown', onKey);
  }, []);
  return open ? <CommandDialog close={() => commandMenu.set(false)} /> : null;
}

function CommandDialog({ close }: { close: () => void }) {
  const me = useMe();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [active, setActive] = useState(0);
  const root = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const listId = useId();
  useEffect(() => {
    const from = document.activeElement as HTMLElement | null;
    input.current?.focus();
    return () => {
      if (from && from.isConnected) from.focus();
    };
  }, []);

  const typed = query.trim();
  const pick = <C extends PageCommand | ActionCommand>(list: C[]): (C & { ranges: [number, number][] })[] =>
    list
      .map((c) => ({ ...c, ranges: matchRanges(c.name, typed) }))
      .filter((c): c is C & { ranges: [number, number][] } => c.ranges !== null)
      .slice(0, MAX_PER_GROUP);
  const pages = typed && me.status === 'ready' ? pick(pageCommands(me.me.areas)) : [];
  const actions = pick(actionCommands(pathname));
  const groups: [string, string, Result[]][] = [
    ['pages', t('command.group.pages'), pages],
    ['actions', t('command.group.actions'), actions],
  ];
  const flat = groups.flatMap(([, , rows]) => rows);
  const current = Math.min(active, Math.max(flat.length - 1, 0));

  const choose = (r: Result | undefined) => {
    if (!r) return;
    close();
    if (r.kind === 'page') void navigate(r.path);
    else r.run();
  };
  const onKeyDown = (e: ReactKeyboardEvent) => {
    if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      close();
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      setActive(flat.length ? (current + 1) % flat.length : 0);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActive(flat.length ? (current - 1 + flat.length) % flat.length : 0);
    } else if (e.key === 'Enter') {
      e.preventDefault();
      choose(flat[current]);
    } else trapTab(e, root.current);
  };
  const optionId = (i: number) => `${listId}-${i}`;
  let index = -1;
  return (
    <div className="cmd-back" onMouseDown={(e) => e.target === e.currentTarget && close()}>
      <div className="cmd" role="dialog" aria-modal="true" aria-label={t('command.label')} data-testid="command-menu" ref={root} onKeyDown={onKeyDown}>
        <div className="cmd-field">
          <input
            ref={input}
            role="combobox"
            aria-expanded="true"
            aria-controls={listId}
            aria-activedescendant={flat.length ? optionId(current) : undefined}
            aria-autocomplete="list"
            data-testid="command-input"
            placeholder={t('command.placeholderPages')}
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setActive(0);
            }}
          />
          <kbd>{t('command.escKey')}</kbd>
        </div>
        <div className="cmd-list" role="listbox" id={listId}>
          {groups.map(([id, label, rows]) =>
            rows.length ? (
              <div key={id} role="group" aria-label={label} data-testid={`command-group-${id}`}>
                <div className="cmd-group">{label}</div>
                {rows.map((r) => {
                  index++;
                  const i = index;
                  return (
                    <Fragment key={r.id}>
                      <div
                        id={optionId(i)}
                        role="option"
                        aria-selected={i === current}
                        className="cmd-row"
                        data-testid="command-result"
                        data-row-id={r.id}
                        onMouseEnter={() => setActive(i)}
                        onClick={() => choose(r)}
                      >
                        <Name name={r.name} ranges={r.ranges} />
                        <span className="cmd-type">{r.kind === 'page' ? t('command.type.page') : t('command.type.action')}</span>
                        <span className="cmd-where">{r.kind === 'page' ? r.where : r.shortcut ? <kbd>{r.shortcut}</kbd> : null}</span>
                      </div>
                    </Fragment>
                  );
                })}
              </div>
            ) : null,
          )}
          {typed && !flat.length ? <div className="cmd-empty">{t('command.empty', { query: typed })}</div> : null}
        </div>
      </div>
    </div>
  );
}
