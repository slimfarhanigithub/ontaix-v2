/**
 * The Export dialog of the Model (B-10), in the reference's own `dialog()` markup: a format and a
 * scope — everything the person can read, the open ontology or one of its domain products — then
 * the file the API writes from the approved model, saved by the browser.
 */
import { useState } from 'react';

import { api, type ExportFormat, type ExportRequest } from '../api/client';
import type { Company } from '../canvas/types';
import { t, useT, type MessageKey } from '../i18n/i18n';
import { store } from '../store/store';
import { useStore } from '../shell/dom';
import { attempt } from './adminData';

type ExportScope = ExportRequest['scope'];

/** The formats in the order the select lists them, each with the key of its label. */
export const EXPORT_FORMATS: [ExportFormat, MessageKey][] = [
  ['owl', 'model.export.format.owl'],
  ['owx', 'model.export.format.owx'],
  ['turtle', 'model.export.format.turtle'],
  ['jsonld', 'model.export.format.jsonld'],
  ['skos', 'model.export.format.skos'],
  ['docx', 'model.export.format.docx'],
];

export const EXPORT_SCOPES: [ExportScope, MessageKey][] = [
  ['all', 'model.export.scopeAll'],
  ['company', 'model.export.scopeOntology'],
  ['domain', 'model.export.scopeDomain'],
];

/** Domain products of the company that hold a concept, in ring order. */
function domainsOf(c: Company | undefined) {
  if (!c) return [];
  return c.domains.filter((d) => d.sid && store.s.nodes.some((n) => n.domain === d && !n.dying));
}

function ExportForm() {
  const st = useStore();
  const t = useT();
  const [scope, setScope] = useState<ExportScope>('all');
  const ontology = st.s.activeCompany?.sid ? st.s.activeCompany : undefined;
  return (
    <div className="form">
      <label htmlFor="exFormat">{t('model.export.format')}</label>
      <select id="exFormat" defaultValue="owl">
        {EXPORT_FORMATS.map(([value, label]) => (
          <option key={value} value={value}>
            {t(label)}
          </option>
        ))}
      </select>
      <label htmlFor="exScope">{t('model.export.scope')}</label>
      <select id="exScope" value={scope} onChange={(e) => setScope(e.target.value as ExportScope)}>
        {EXPORT_SCOPES.map(([value, label]) => (
          <option key={value} value={value}>
            {t(label)}
          </option>
        ))}
      </select>
      {scope === 'domain' ? (
        <>
          <label htmlFor="exDomain">{t('model.export.domainProduct')}</label>
          <select id="exDomain">
            {domainsOf(ontology).map((d) => (
              <option key={d.sid} value={d.sid || ''}>
                {d.name}
              </option>
            ))}
          </select>
        </>
      ) : null}
    </div>
  );
}

/** The request the form describes for the open ontology, or null when it or its domain product is missing. */
export function exportRequest(root: HTMLElement): ExportRequest | null {
  const format = (root.querySelector<HTMLSelectElement>('#exFormat')?.value || 'owl') as ExportFormat;
  const scope = (root.querySelector<HTMLSelectElement>('#exScope')?.value || 'all') as ExportScope;
  if (scope === 'all') return { scope, format };
  if (scope === 'company') {
    const companyId = store.s.activeCompany?.sid;
    return companyId ? { scope, companyId, format } : null;
  }
  const domainProductId = root.querySelector<HTMLSelectElement>('#exDomain')?.value;
  return domainProductId ? { scope, domainProductId, format } : null;
}

/** Hands the file to the browser as a download. */
function save(blob: Blob, fileName: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = fileName;
  a.style.display = 'none';
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function openExport(): void {
  store.openDialog({
    title: t('model.export.title'),
    body: <ExportForm />,
    buttons: [
      { label: t('common.cancel') },
      {
        label: t('model.export.confirm'),
        cls: 'primary',
        onClick: (bk) => {
          const request = exportRequest(bk);
          if (!request) return false;
          return attempt(() => api.exportOntology(request)).then((file) => {
            if (!file) return false;
            save(file.blob, file.fileName);
            store.toast2(t('model.export.done'), file.fileName);
          });
        },
      },
    ],
  });
}
