"""The read tools of the gateway, checked against the caller's contract on every call."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError

from app.clients.model_catalogue import CatalogueUnavailableError, ModelCatalogue
from app.models.auth.caller import Caller

logger = logging.getLogger(__name__)

# The definitions follow contracts/mcp-tools.yaml. A contract test compares them with the file.
TOOL_DEFINITIONS: tuple[dict[str, Any], ...] = (
    {
        "name": "search_concepts",
        "title": "Search concepts",
        "description": (
            "Find concepts of the Live releases the agent may read, by label, alias or definition."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["query"],
            "properties": {
                "query": {"type": "string", "minLength": 1, "maxLength": 200},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50},
            },
        },
    },
    {
        "name": "get_concept",
        "title": "Get a concept",
        "description": (
            "The definition, properties, relationships, states and the metrics and rules of a "
            "concept, as the Live release holds them and the contract allows."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["conceptId"],
            "properties": {"conceptId": {"type": "string", "format": "uuid"}},
        },
    },
    {
        "name": "list_metrics",
        "title": "List metrics",
        "description": "The certified metrics the agent may read.",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {"conceptId": {"type": "string", "format": "uuid"}},
        },
    },
)

_DEFAULT_SEARCH_LIMIT = 10


@dataclass(frozen=True)
class ToolOutcome:
    """The structured result of one call. A refusal carries `reason` and `message`."""

    structured: dict[str, Any]
    is_refusal: bool


class ToolService:
    """Lists and runs the tools a caller's contract allows. Deny by default."""

    def __init__(self, catalogue: ModelCatalogue) -> None:
        self._catalogue = catalogue
        self._validators = {
            definition["name"]: Draft202012Validator(
                definition["inputSchema"], format_checker=FormatChecker()
            )
            for definition in TOOL_DEFINITIONS
        }

    def list_tools(self, caller: Caller) -> list[dict[str, Any]]:
        """The definitions of the tools the caller's contract allows; the others are absent."""
        return [d for d in TOOL_DEFINITIONS if d["name"] in caller.allowed_tools]

    async def call(self, caller: Caller, name: str, arguments: dict[str, Any]) -> ToolOutcome:
        """Check the call against the contract and the input schema, then run it."""
        validator = self._validators.get(name)
        if validator is None or name not in caller.allowed_tools:
            logger.info("tool refused: not_in_contract agent=%s tool=%s", caller.agent_id, name)
            return _refusal(
                "not_in_contract", "The contract of this agent does not allow this tool."
            )
        try:
            validator.validate(arguments)
        except ValidationError as error:
            return _refusal("not_allowed", f"The input does not match the tool: {error.message}")
        try:
            outcome = await self._run(caller, name, arguments)
        except CatalogueUnavailableError:
            return _refusal("unavailable", "No model catalogue is connected to this gateway.")
        logger.info("tool called: agent=%s tool=%s", caller.agent_id, name)
        return outcome

    async def _run(self, caller: Caller, name: str, arguments: dict[str, Any]) -> ToolOutcome:
        organization_id = caller.organization_id
        if name == "search_concepts":
            found = await self._catalogue.search_concepts(
                organization_id, arguments["query"], arguments.get("limit", _DEFAULT_SEARCH_LIMIT)
            )
            return _result({"concepts": [concept.model_dump() for concept in found]})
        if name == "get_concept":
            concept = await self._catalogue.get_concept(organization_id, arguments["conceptId"])
            if concept is None:
                return _refusal("no_data", "No concept with this identifier is readable.")
            return _result({"concept": concept.model_dump()})
        metrics = await self._catalogue.list_metrics(organization_id, arguments.get("conceptId"))
        return _result({"metrics": [metric.model_dump() for metric in metrics]})


def _result(structured: dict[str, Any]) -> ToolOutcome:
    return ToolOutcome(structured=structured, is_refusal=False)


def _refusal(reason: str, message: str) -> ToolOutcome:
    return ToolOutcome(structured={"reason": reason, "message": message}, is_refusal=True)
