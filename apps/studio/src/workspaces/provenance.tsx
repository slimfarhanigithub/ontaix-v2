/**
 * Where a proposal came from, as the server recorded it: its origin line, read from `draftedBy` —
 * Drafted by AI for a model, Proposed by the person, From the file for an ontology file, and no
 * line when nothing was recorded — and its evidence, the sentence in quotation marks with its
 * file and its place for a document, or the file. The Changes card and the Evidence section of a
 * concept show both the same way.
 */
import type { Actor, DraftedBy, ProposalEvidence } from '../api/types';
import { formatNumber, t } from '../i18n/i18n';

export function OriginLine({ draftedBy, proposer, evidence }: { draftedBy: DraftedBy | null | undefined; proposer: Actor; evidence: ProposalEvidence | null | undefined }) {
  if (draftedBy === 'model') return <span className="mc-origin badge badge-machine">{t('editor.draft.label')}</span>;
  if (draftedBy === 'person' && proposer.name) return <span className="mc-origin">{t('model.proposal.by', { name: proposer.name })}</span>;
  if (draftedBy === 'file' && evidence?.fileName) return <span className="mc-origin">{t('model.proposal.fromFile', { file: evidence.fileName })}</span>;
  return null;
}

export function EvidenceLine({ evidence }: { evidence: ProposalEvidence | null | undefined }) {
  if (!evidence) return null;
  // Its author was erased: the sentence and the file left with their personal data, the row stays.
  if (evidence.erased) return <div className="mc-evidence mc-erased">{t('model.proposal.evidenceErased')}</div>;
  if (evidence.kind === 'sentence' && evidence.sentence) {
    const where = evidence.fileName ? [evidence.fileName, placeOf(evidence)].filter(Boolean).join(' · ') : '';
    return (
      <div className="mc-evidence">
        <span className="mc-sentence">{`“${evidence.sentence}”`}</span>
        {where ? <span className="mc-where"> {where}</span> : null}
      </div>
    );
  }
  if (evidence.kind === 'file' && evidence.fileName) return <div className="mc-evidence">{evidence.fileName}</div>;
  return null;
}

/** The place of a sentence in its document: `paragraph 2`, `sheet 1, row 14`. */
function placeOf(e: ProposalEvidence): string {
  const p = e.position;
  if (!p) return '';
  const index = formatNumber(p.index);
  if (p.unit === 'sheet') return t('model.evidence.place.sheet', { index, row: formatNumber(p.row ?? 1) });
  return t(`model.evidence.place.${p.unit}`, { index });
}
