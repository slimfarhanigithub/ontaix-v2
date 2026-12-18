/**
 * Two menus of the toolbar of the Model. Ontologies: the ontologies the person can read, each with
 * a check that draws it on the canvas or not; the open one is checked and cannot be unchecked.
 * Domains: the domain products of the ontologies drawn, each with its colour dot and a check that
 * draws it or not, then Show all; a click on a name focuses that domain product, as the domains
 * card of v1 did.
 */
import { liveOf } from '../canvas/state';
import type { Company, Domain } from '../canvas/types';
import { themedColour } from '../design/tokens';
import { t } from '../i18n/i18n';
import { useStore } from '../shell/dom';
import { store } from '../store/store';

/** Draws the open ontology alone: the one the Model opens on. */
export function showOnly(open: Company): void {
  let changed = false;
  for (const c of store.s.companies) {
    const hidden = c !== open;
    if (!!c.hidden !== hidden) {
      c.hidden = hidden;
      changed = true;
    }
  }
  if (store.s.focusDomain?.company.hidden) store.s.focusDomain = null;
  if (changed) store.bump();
}

/** The ontologies drawn on the canvas. */
export const shownOntologies = (companies: Company[]): Company[] => companies.filter((c) => !c.hidden);

/** The domain products of the drawn ontologies that hold a cell. */
export function shownDomains(): Domain[] {
  const s = store.s;
  return shownOntologies(s.companies).flatMap((c) => liveOf(s, c));
}

export function OntologiesMenu({ open }: { open: Company | null }) {
  const st = useStore();
  return (
    <>
      {st.s.companies.map((c) => {
        const isOpen = c === open;
        return (
          <button
            key={c.key}
            type="button"
            role="menuitemcheckbox"
            className="menu-item tb-check"
            aria-checked={!c.hidden}
            disabled={isOpen}
            onClick={() => {
              c.hidden = !c.hidden;
              if (store.s.focusDomain?.company === c) store.s.focusDomain = null;
              store.bump();
            }}
          >
            <Check on={!c.hidden} />
            <span className="tb-label">{c.name}</span>
          </button>
        );
      })}
    </>
  );
}

export function DomainsMenu() {
  const st = useStore();
  const s = st.s;
  const drawn = shownOntologies(s.companies);
  const several = drawn.length > 1;
  const any = drawn.some((c) => liveOf(s, c).length);
  return (
    <>
      {drawn.map((c) => {
        const live = liveOf(s, c);
        if (!live.length) return null;
        return (
          <div key={c.key} role="group" aria-label={c.name}>
            {several ? <div className="menu-heading">{c.name}</div> : null}
            {live.map((d) => (
              <div key={d.key} className="tb-domain">
                <button
                  type="button"
                  role="menuitemcheckbox"
                  className="menu-item tb-check"
                  aria-checked={!d.hidden}
                  aria-label={t('model.toolbar.domainShown', { name: d.name })}
                  onClick={() => store.toggleDomainHidden(d)}
                >
                  <Check on={!d.hidden} />
                </button>
                <button type="button" role="menuitem" className={'menu-item tb-name' + (s.focusDomain === d ? ' on' : '')} onClick={() => store.focusDomainFromCard(d)}>
                  <i className="tb-dot" style={{ background: themedColour(d.color) }} aria-hidden="true"></i>
                  <span className="tb-label">{d.name}</span>
                </button>
              </div>
            ))}
          </div>
        );
      })}
      {any ? (
        <>
          <div className="sep" role="separator"></div>
          <button
            type="button"
            role="menuitem"
            className="menu-item"
            onClick={() => {
              for (const d of s.DOMAINS) d.hidden = false;
              s.focusDomain = null;
              store.bump();
            }}
          >
            {t('model.toolbar.domainsShowAll')}
          </button>
        </>
      ) : (
        <div className="menu-heading">{t('model.toolbar.domainsNone')}</div>
      )}
    </>
  );
}

function Check({ on }: { on: boolean }) {
  return (
    <svg className="tb-tick" viewBox="0 0 16 16" aria-hidden="true">
      {on ? <path d="M3.5 8.5l2.8 2.8L12.5 5" /> : null}
    </svg>
  );
}
