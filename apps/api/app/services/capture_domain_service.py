"""The domain a capture drafts into when nothing names one.

A typed sentence, an expansion, a document extraction or an ontology import may draft a concept
that names no domain and inherits none. Such a concept goes to the ontology's first domain
product in the organization's order of domains; an ontology holding no domain product takes the
organization's first domain, whose product is written when the concept joins it.
"""

from __future__ import annotations

import logging
import uuid

from app.services.ontology_view_service import OntologyView
from app.utilities.problems import conflict

logger = logging.getLogger(__name__)

NO_DOMAIN_DETAIL = "the organization has no domain to draft into"


def fallback_domain_key(view: OntologyView, company_id: uuid.UUID) -> str:
    """The key of the ontology's first domain product in the organization's order, else of the
    organization's first domain; `409 no_domain` when the organization holds no domain."""
    products = view.company_domain_products(company_id)
    if products:
        return products[0].template_key
    first = min(view.domains.values(), key=lambda d: d.position, default=None)
    if first is None:
        raise conflict("no_domain", NO_DOMAIN_DETAIL)
    return first.key
