/**
 * The settings of the organization and the Governance overview: Overview (G-01) counts what the
 * model holds, each figure a link to its list; Organization (G-19) holds General and Features;
 * Policies (G-19) holds Approvals. The settings pages are forms: a change waits until Save changes
 * sends every changed setting in one call, and Discard puts the saved values back.
 */
import { useEffect, useState, type ReactNode } from 'react';
import { Link } from 'react-router';

import { api } from '../../api/client';
import { useAuth } from '../../auth/authStore';
import { useMe } from '../../frame/meStore';
import { formatNumber, t, type MessageKey } from '../../i18n/i18n';
import { BusyButton } from '../../shell/busy';
import { useStore } from '../../shell/dom';
import { store } from '../../store/store';
import { SwitchRow } from '../../ui/SwitchRow';
import { WORKSPACES_PATH } from '../../workspaces/paths';
import { renderAdmin } from '../actions';
import { attempt } from '../adminData';

export function Overview() {
  const st = useStore();
  const { nodes, links, companies } = st.s;
  const concepts = nodes.filter((n) => n.kind === 'concept' && !n.dying).length;
  const relations = links.filter((l) => l.kind !== 'bind' && !l.dying).length;
  const figures: [MessageKey, number, string][] = [
    ['governance.overview.ontologies', companies.length, WORKSPACES_PATH],
    ['governance.overview.concepts', concepts, '/catalog/concepts'],
    ['governance.overview.relationships', relations, '/catalog/relationships'],
    ['governance.overview.waiting', st.ui.proposals.length, WORKSPACES_PATH],
  ];
  return (
    <div className="kpis">
      {figures.map(([label, n, to]) => (
        <Link key={label} to={to} data-testid={`figure-${label.split('.').pop()}`}>
          <b>{formatNumber(n)}</b>
          <span>{t(label)}</span>
        </Link>
      ))}
    </div>
  );
}

/** A switch of a settings form: the setting it changes and the keys of its label and helper. */
type SwitchSpec = [keyof SettingsPatchable, MessageKey, MessageKey];

/** The settings these forms change. */
type SettingsPatchable = Record<'liveTeaching' | 'voice' | 'importDocs' | 'notifyOwners' | 'animations' | 'twoApprovers', boolean>;

const FEATURES: SwitchSpec[] = [
  ['liveTeaching', 'admin.feature.liveCapture', 'admin.feature.liveCaptureHelp'],
  ['voice', 'admin.feature.voice', 'admin.feature.voiceHelp'],
  ['importDocs', 'admin.feature.uploads', 'admin.feature.uploadsHelp'],
  ['notifyOwners', 'admin.feature.notifyOwners', 'admin.feature.notifyOwnersHelp'],
  ['animations', 'admin.feature.animations', 'admin.feature.animationsHelp'],
];

const APPROVALS: SwitchSpec[] = [['twoApprovers', 'admin.policy.fourEyes', 'admin.policy.fourEyesHelp']];

/** The name of each setting these forms change, by its API key. */
export const SETTING_NAME: Record<string, MessageKey> = Object.fromEntries([...FEATURES, ...APPROVALS].map(([key, label]) => [key, label]));

export function OrganizationSettings() {
  const me = useMe();
  const { session } = useAuth();
  const name = me.status === 'ready' ? me.me.organization.name : session?.organization?.name;
  return (
    <SettingsForm
      sections={[{ heading: 'admin.org.features', switches: FEATURES }]}
      before={
        name ? (
          <section className="form-section">
            <h2>{t('admin.org.general')}</h2>
            <dl className="props">
              <div data-testid="property-name">
                <dt>{t('admin.org.name')}</dt>
                <dd>{name}</dd>
              </div>
            </dl>
          </section>
        ) : null
      }
    />
  );
}

export function PolicySettings() {
  return <SettingsForm sections={[{ heading: 'admin.policy.approvals', switches: APPROVALS }]} />;
}

interface FormSection {
  heading: MessageKey;
  switches: SwitchSpec[];
}

/** Sections of switches over the saved settings; Save changes and Discard act on what changed. */
function SettingsForm({ sections, before }: { sections: FormSection[]; before?: ReactNode }) {
  const st = useStore();
  const saved = st.ui.settings;
  const [draft, setDraft] = useState<Partial<SettingsPatchable>>({});
  useEffect(() => setDraft({}), [saved]);
  if (!saved) return null;
  const value = (k: keyof SettingsPatchable): boolean => draft[k] ?? saved[k];
  const changed = (Object.keys(draft) as (keyof SettingsPatchable)[]).filter((k) => draft[k] !== saved[k]);
  const save = async () => {
    const patch: Partial<SettingsPatchable> = {};
    for (const k of changed) patch[k] = draft[k];
    const next = await attempt(() => api.patchSettings(patch));
    if (!next) return;
    store.ui.settings = next;
    store.applySettings();
    renderAdmin();
  };
  return (
    <form
      className="settings-form"
      onSubmit={(e) => {
        e.preventDefault();
      }}
    >
      {before}
      {sections.map((s) => (
        <section className="form-section" key={s.heading}>
          <h2>{t(s.heading)}</h2>
          {s.switches.map(([k, label, help]) => (
            <SwitchRow key={k} id={k} label={t(label)} help={t(help)} on={value(k)} onChange={(on) => setDraft((d) => ({ ...d, [k]: on }))} />
          ))}
        </section>
      ))}
      <div className="form-actions">
        <BusyButton type="button" className="btn primary" data-act="saveChanges" disabled={!changed.length} onClick={save}>
          {t('common.saveChanges')}
        </BusyButton>
        <button type="button" className="btn" data-act="discard" disabled={!changed.length} onClick={() => setDraft({})}>
          {t('common.discard')}
        </button>
      </div>
    </form>
  );
}
