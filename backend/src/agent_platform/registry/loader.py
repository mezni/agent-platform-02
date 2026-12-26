from pathlib import Path
from typing import Any

import yaml

from agent_platform.domain import (
    AgentCapability,
    AgentDefinition,
    AgentPermission,
    AgentStatus,
)
from agent_platform.domain.exceptions import InvalidAgentDefinitionError
from agent_platform.domain.runtime import (
    AgentExecutionConfig,
    AgentRuntime,
)
from agent_platform.registry.exceptions import (
    InvalidAgentManifestError,
)


class AgentDefinitionLoader:
    """Load and validate declarative agent manifests."""

    API_VERSION = "platform.company.io/v1"
    KIND = "Agent"

    def load(self, path: Path) -> AgentDefinition:
        """Load an agent definition from a YAML file."""
        try:
            with path.open("r", encoding="utf-8") as file:
                raw = yaml.safe_load(file)

            return self.from_dict(raw)

        except InvalidAgentManifestError:
            raise
        except (OSError, yaml.YAMLError, TypeError, ValueError) as exc:
            raise InvalidAgentManifestError(f"Cannot load agent manifest '{path}': {exc}") from exc

    def from_dict(self, raw: Any) -> AgentDefinition:
        """Validate a manifest dictionary and create an AgentDefinition."""
        try:
            if not isinstance(raw, dict):
                raise InvalidAgentManifestError("Agent manifest must be a YAML object.")

            self._validate_envelope(raw)

            metadata = self._required_dict(raw, "metadata")
            spec = self._required_dict(raw, "spec")

            runtime_data = self._required_dict(spec, "runtime")
            execution_data = self._required_dict(spec, "execution")

            capabilities = self._parse_capabilities(spec)
            permissions = self._parse_permissions(spec)

            return AgentDefinition(
                name=self._required_string(metadata, "name"),
                version=self._required_string(metadata, "version"),
                description=self._required_string(metadata, "description"),
                owner=self._required_string(metadata, "owner"),
                runtime=AgentRuntime(
                    type=self._required_string(runtime_data, "type"),
                    version=self._required_string(runtime_data, "version"),
                    entrypoint=self._required_string(
                        runtime_data,
                        "entrypoint",
                    ),
                ),
                capabilities=capabilities,
                requested_permissions=permissions,
                execution=AgentExecutionConfig(
                    timeout_seconds=self._required_int(
                        execution_data,
                        "timeout_seconds",
                    )
                ),
                status=AgentStatus.DRAFT,
                tags=self._parse_tags(metadata),
            )

        except InvalidAgentManifestError:
            raise
        except (
            InvalidAgentDefinitionError,
            KeyError,
            TypeError,
            ValueError,
        ) as exc:
            raise InvalidAgentManifestError(f"Invalid agent manifest: {exc}") from exc

    def _validate_envelope(self, raw: dict[str, Any]) -> None:
        """Validate the manifest API version and resource kind."""
        api_version = raw.get("apiVersion")

        if api_version != self.API_VERSION:
            raise InvalidAgentManifestError(
                f"Unsupported apiVersion: {api_version!r}. Expected '{self.API_VERSION}'."
            )

        kind = raw.get("kind")

        if kind != self.KIND:
            raise InvalidAgentManifestError(f"Expected kind '{self.KIND}', got {kind!r}.")

    @staticmethod
    def _required_dict(
        parent: dict[str, Any],
        key: str,
    ) -> dict[str, Any]:
        """Return a required dictionary field."""
        value = parent.get(key)

        if not isinstance(value, dict):
            raise InvalidAgentManifestError(f"'{key}' must be an object.")

        return value

    @staticmethod
    def _required_string(
        parent: dict[str, Any],
        key: str,
    ) -> str:
        """Return a required non-empty string field."""
        value = parent.get(key)

        if not isinstance(value, str) or not value.strip():
            raise InvalidAgentManifestError(f"'{key}' must be a non-empty string.")

        return value.strip()

    @staticmethod
    def _required_int(
        parent: dict[str, Any],
        key: str,
    ) -> int:
        """Return a required integer field, excluding booleans."""
        value = parent.get(key)

        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidAgentManifestError(f"'{key}' must be an integer.")

        return value

    def _parse_capabilities(
        self,
        spec: dict[str, Any],
    ) -> tuple[AgentCapability, ...]:
        """Parse agent capabilities."""
        values = spec.get("capabilities")

        if not isinstance(values, list):
            raise InvalidAgentManifestError("'capabilities' must be a list.")

        result: list[AgentCapability] = []
        seen_names: set[str] = set()

        for item in values:
            if not isinstance(item, dict):
                raise InvalidAgentManifestError("Each capability must be an object.")

            name = self._required_string(item, "name")
            description = item.get("description", "")

            if not isinstance(description, str):
                raise InvalidAgentManifestError("Capability description must be a string.")

            if name in seen_names:
                raise InvalidAgentManifestError(f"Duplicate capability: '{name}'.")

            seen_names.add(name)

            result.append(
                AgentCapability(
                    name=name,
                    description=description.strip(),
                )
            )

        return tuple(result)

    def _parse_permissions(
        self,
        spec: dict[str, Any],
    ) -> tuple[AgentPermission, ...]:
        """Parse requested agent permissions."""
        permissions = self._required_dict(
            spec,
            "permissions",
        )

        values = permissions.get("requested")

        if not isinstance(values, list):
            raise InvalidAgentManifestError("'permissions.requested' must be a list.")

        result: list[AgentPermission] = []
        seen_resources: set[str] = set()

        for item in values:
            if not isinstance(item, dict):
                raise InvalidAgentManifestError("Each permission must be an object.")

            resource = self._required_string(item, "resource")
            actions = item.get("actions")

            if (
                not isinstance(actions, list)
                or not actions
                or any(not isinstance(action, str) or not action.strip() for action in actions)
            ):
                raise InvalidAgentManifestError(
                    "Permission actions must be a non-empty list of strings."
                )

            normalized_actions = [action.strip() for action in actions]

            if len(set(normalized_actions)) != len(normalized_actions):
                raise InvalidAgentManifestError(
                    f"Duplicate permission action for resource '{resource}'."
                )

            if resource in seen_resources:
                raise InvalidAgentManifestError(f"Duplicate permission resource: '{resource}'.")

            seen_resources.add(resource)

            result.append(
                AgentPermission(
                    resource=resource,
                    actions=frozenset(normalized_actions),
                )
            )

        return tuple(result)

    def _parse_tags(
        self,
        metadata: dict[str, Any],
    ) -> tuple[str, ...]:
        """Parse optional agent metadata tags."""
        values = metadata.get("tags", [])

        if not isinstance(values, list) or any(
            not isinstance(tag, str) or not tag.strip() for tag in values
        ):
            raise InvalidAgentManifestError("'tags' must be a list of non-empty strings.")

        normalized_tags = tuple(tag.strip() for tag in values)

        if len(set(normalized_tags)) != len(normalized_tags):
            raise InvalidAgentManifestError("Agent tags must not contain duplicates.")

        return normalized_tags
