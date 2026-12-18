"""Who drafted a proposal and what from; declared properties.

Adds the table `parse_draft` (the server's record of each draft of a teach parse: who drafted
it, the import detail of a document sentence and an HMAC of its sentence, never the sentence;
single use; kept seven days), the columns `proposal.drafted_by` and `proposal.evidence` (null on
every proposal created before this revision: nothing is guessed for those), and replaces the
CHECK `attribute_read_or_taught` with `attribute_read_taught_or_declared`, which also admits a
property declared with a name and a type only, of any type but `ref`. The DDL is the text of
`contracts/schema-target.sql`, with row-level security and grants. Every statement is
idempotent.

Revision ID: 0020
Revises: 0019
Create Date: 2026-12-18
"""

from __future__ import annotations

from alembic import op

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None

UPGRADE_DDL = r"""
SET search_path TO ontaix, public;

ALTER TABLE proposal
  ADD COLUMN IF NOT EXISTS drafted_by text CHECK (drafted_by IN ('person', 'model', 'file', 'engine', 'agent')),
  ADD COLUMN IF NOT EXISTS evidence jsonb CHECK (evidence IS NULL OR (jsonb_typeof(evidence) = 'object' AND evidence ? 'kind' AND evidence->>'kind' IN ('sentence', 'file', 'data') AND octet_length(evidence::text) <= 16384));
COMMENT ON COLUMN proposal.drafted_by IS 'Who drafted the proposal (Proposal.draftedBy), set by the server when the proposal is created and never changed: model for a draft whose parse_draft says model, a concept expansion suggestion or a whole-document extraction draft; person for a form, a grammar draft or a draft without a draftRef; file for an ontology import; engine for discovery; agent for an agent. Null on a proposal created before it was recorded: nothing is guessed for those.';
COMMENT ON COLUMN proposal.evidence IS 'What the proposal was drafted from (Proposal.evidence): kind sentence with the sentence, and the file name and position of a document or the speaker and offset of a recording; kind file with the file name; kind data for a binding (wave 1). Copied when the proposal is created, the sentence only after it matched parse_draft.sentence_hmac, so it outlives the parse, the import and the recording. Null when a person composed the proposal in a form. Served to every caller who may read the proposal; withholding it from callers outside the groups of a restricted property (FR-DAT-21) is not built and arrives with restricted properties. Data map: category text a person said or typed; kept for the life of the proposal, as the evidence of a decision (S4, FR-MOD-02); erasing it with the proposer is not built and arrives with person erasure in wave 7.';

CREATE TABLE IF NOT EXISTS parse_draft (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id      uuid NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
  ontology_id    uuid NOT NULL,
  actor_user_id  uuid NOT NULL,
  drafted_by     text NOT NULL CHECK (drafted_by IN ('person', 'model')),
  origin         proposal_origin NOT NULL CHECK (origin IN ('text', 'speech', 'document')),
  sentence_hmac  bytea NOT NULL CHECK (octet_length(sentence_hmac) = 32),
  origin_detail  jsonb CHECK (origin_detail IS NULL OR jsonb_typeof(origin_detail) = 'object'),
  created_at     timestamptz NOT NULL DEFAULT now(),
  expires_at     timestamptz NOT NULL DEFAULT now() + interval '7 days',
  used_at        timestamptz,
  proposal_id    uuid,
  UNIQUE (tenant_id, id),
  FOREIGN KEY (tenant_id, ontology_id) REFERENCES ontology(tenant_id, id) ON DELETE CASCADE,
  FOREIGN KEY (tenant_id, actor_user_id) REFERENCES app_user(tenant_id, id) ON DELETE CASCADE,
  FOREIGN KEY (tenant_id, proposal_id) REFERENCES proposal(tenant_id, id) ON DELETE SET NULL (proposal_id),
  CONSTRAINT parse_draft_proposal_when_used CHECK (proposal_id IS NULL OR used_at IS NOT NULL),
  CONSTRAINT parse_draft_detail_iff_document CHECK ((origin = 'document') = (origin_detail IS NOT NULL)),
  CONSTRAINT parse_draft_seven_days CHECK (expires_at = created_at + interval '7 days')
);
CREATE INDEX IF NOT EXISTS parse_draft_by_expiry ON parse_draft (expires_at);
COMMENT ON TABLE parse_draft IS 'One draft returned by POST /teach/parse, whatever the learning switch says (its id is DraftSource.ref): who drafted it (person for the grammar, model for the language model), the import detail of a document sentence, and sentence_hmac, the HMAC-SHA-256 under the deployment secret ONTAIX_DRAFT_HMAC_KEY (secret store only) of the tenant, the draft id and the sentence it came from. It stores no text: POST /proposals/batch receives the sentence back with the draft, checks it against sentence_hmac and copies it into proposal.evidence. A draft makes one proposal: used_at and proposal_id are set by UPDATE ... WHERE used_at IS NULL in the transaction that creates it (proposal_id becomes null if that proposal is purged). Data map: category draft provenance, no personal text; kept 7 days (expires_at), for one person and one ontology, to prove who drafted a proposal (D-111). The retention purge of the API, every 15 minutes, deletes rows past expires_at, used or not; the erasure of a person deletes their rows.';
ALTER TABLE parse_draft ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation ON parse_draft;
CREATE POLICY tenant_isolation ON parse_draft TO ontaix_app USING (tenant_id = current_tenant_id()) WITH CHECK (tenant_id = current_tenant_id());
DROP POLICY IF EXISTS platform_access ON parse_draft;
CREATE POLICY platform_access ON parse_draft TO ontaix_platform USING (true) WITH CHECK (true);
GRANT SELECT, INSERT, UPDATE, DELETE ON parse_draft TO ontaix_app, ontaix_platform;

ALTER TABLE attribute DROP CONSTRAINT IF EXISTS attribute_read_or_taught;
ALTER TABLE attribute DROP CONSTRAINT IF EXISTS attribute_read_taught_or_declared;
ALTER TABLE attribute
  ADD CONSTRAINT attribute_read_taught_or_declared CHECK (
    (col IS NOT NULL AND fill IS NOT NULL AND value IS NULL)
    OR (value IS NOT NULL AND col IS NULL AND fill IS NULL AND source_id IS NULL AND type IN ('text', 'number', 'date'))
    OR (value IS NULL AND col IS NULL AND fill IS NULL AND source_id IS NULL AND type <> 'ref')
  );
COMMENT ON CONSTRAINT attribute_read_taught_or_declared ON attribute IS 'A property is read from a bound source (col and fill), taught (a value as a person stated it), or declared (a name and a type only, from the property form; no data behind it until a binding fills it). A declared property is never of type ref: a reference to another concept is a relationship.';
"""


def upgrade() -> None:
    """Run the DDL on the raw psycopg cursor with no parameters: `%` stays literal."""
    with op.get_bind().connection.dbapi_connection.cursor() as cursor:
        cursor.execute(UPGRADE_DDL)


def downgrade() -> None:
    raise NotImplementedError("revision 0020 is one-way")
