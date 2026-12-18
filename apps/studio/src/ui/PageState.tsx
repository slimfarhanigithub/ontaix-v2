/**
 * The state of a page or of a region that loads data, and the one view that draws it, so every
 * state has one look and one text. `ready` draws the content; `partial` and `unavailable` draw a
 * line above it; the others draw in its place.
 */
import type { ReactNode } from 'react';

import { t, type MessageKey, type Params } from '../i18n/i18n';

export interface Message {
  key: MessageKey;
  params?: Params;
}

export interface Action {
  label: MessageKey;
  onClick: () => void;
}

export type PageState =
  | { kind: 'loading' }
  | { kind: 'ready' }
  | { kind: 'empty'; title: Message; sentence?: Message; action?: Action }
  | { kind: 'filtered-empty'; onClearFilters: () => void }
  | { kind: 'partial'; missing: Message; onRetry: () => void }
  | { kind: 'error'; failed: Message; reference: string | null; onRetry: () => void }
  | { kind: 'no-permission'; what: Message; grantedBy: Message }
  | { kind: 'not-found' }
  | { kind: 'no-data'; canBind: 'bind'; onBind: () => void }
  | { kind: 'no-data'; canBind: 'ask-owner'; domainProduct: string }
  | { kind: 'unavailable'; line: Message };

export type PageStateKind = PageState['kind'];

interface PageStateViewProps {
  state: PageState;
  /** The real layout in grey blocks, shown while the page loads. */
  skeleton: ReactNode;
  /** The content, drawn for `ready` and under the line of `partial` and `unavailable`. */
  children: ReactNode;
}

const say = (m: Message): string => t(m.key, m.params);

export function PageStateView({ state, skeleton, children }: PageStateViewProps) {
  switch (state.kind) {
    case 'loading':
      return <div className="ps-skeleton">{skeleton}</div>;
    case 'ready':
      return <>{children}</>;
    case 'empty':
      return (
        <div className="ps-centre">
          <h2 className="ps-title">{say(state.title)}</h2>
          {state.sentence ? <p className="ps-sentence">{say(state.sentence)}</p> : null}
          {state.action ? (
            <button className="btn primary" onClick={state.action.onClick}>
              {t(state.action.label)}
            </button>
          ) : null}
        </div>
      );
    case 'filtered-empty':
      return (
        <div className="ps-centre">
          <h2 className="ps-title">{t('state.filtered.title')}</h2>
          <button className="btn" onClick={state.onClearFilters}>
            {t('state.filtered.clear')}
          </button>
        </div>
      );
    case 'partial':
      return (
        <>
          <div className="ps-line" role="status">
            <span>{t('state.partial.line', { part: say(state.missing) })}</span>
            <button className="btn" onClick={state.onRetry}>
              {t('state.retry')}
            </button>
          </div>
          {children}
        </>
      );
    case 'error':
      return (
        <div className="ps-centre" role="alert">
          <h2 className="ps-title">{t('state.error.title')}</h2>
          <p className="ps-sentence">{say(state.failed)}</p>
          <p className="ps-sentence">{t(state.reference ? 'state.error.sentence' : 'state.error.sentenceNoReference')}</p>
          {state.reference ? <p className="ps-reference">{t('state.error.reference', { reference: state.reference })}</p> : null}
          <button className="btn primary" onClick={state.onRetry}>
            {t('state.error.tryAgain')}
          </button>
        </div>
      );
    case 'no-permission':
      return (
        <div className="ps-centre">
          <h2 className="ps-title">{t('state.noPermission.title')}</h2>
          <p className="ps-sentence">{say(state.what)}</p>
          <p className="ps-sentence">{t('state.noPermission.grantedBy', { who: say(state.grantedBy) })}</p>
          <button className="btn" onClick={() => history.back()}>
            {t('state.back')}
          </button>
        </div>
      );
    case 'not-found':
      return null;
    case 'no-data':
      return (
        <div className="ps-centre">
          <h2 className="ps-title">{t('state.noData.title')}</h2>
          {state.canBind === 'bind' ? (
            <button className="btn primary" onClick={state.onBind}>
              {t('state.noData.bind')}
            </button>
          ) : (
            <p className="ps-sentence">{t('state.noData.askOwner', { domainProduct: state.domainProduct })}</p>
          )}
        </div>
      );
    case 'unavailable':
      return (
        <>
          <div className="ps-line" role="status">
            <span>{say(state.line)}</span>
          </div>
          {children}
        </>
      );
  }
}
