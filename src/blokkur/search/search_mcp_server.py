from __future__ import annotations

from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from blokkur.search.search_contract import SearchInput
from blokkur.search.search_service import SearchService

INSTRUCTIONS = (
    "blokkur holds current data on reusable building blocks: PyPI and npm packages and MCP servers, ranked by usage, "
    "maintenance and security. You already know the popular packages; blokkur adds how healthy they are today. "
    "If you have candidates in mind, call compare() with them: it returns each one's health and up to 3 alternatives. "
    "To answer 'I am building X, what should I use?': split X into the parts it needs, call labels() once, pick the one or two labels "
    "that fit each part best, call search() with them and get() the best candidates. "
    "Prefer high rank_score, recent last_push, no known_vulnerabilities."
)
READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)


class SearchMCPServer:
    def __init__(self, service: SearchService | None = None) -> None:
        self.service = service or SearchService()
        self.server = MCPServer("blokkur", instructions=INSTRUCTIONS, log_level="WARNING")
        for tool in (self.compare, self.labels, self.search, self.get):
            self.server.tool(annotations=READ_ONLY)(tool)

    def labels(self) -> dict[str, Any]:
        """List every label by area, with its one-line definition and how many packages and servers carry it."""
        return self.service.labels()

    def compare(self, names: list[str]) -> list[dict[str, Any]]:
        """Check the health of packages you already have in mind and see the 3 highest ranked alternatives that share a primary label.

        names: up to 10, as registry:name, e.g. ["npm:axios", "npm:got", "pypi:httpx"].
        """
        try:
            return self.service.compare(names)
        except ValueError as error:
            raise ToolError(str(error)) from error

    def search(self, labels: list[str], limit: int = 10, registry: str | None = None) -> dict[str, list[dict[str, Any]]]:
        """For each label, its top rows by rank_score, primary members first.

        labels: labels from labels(), e.g. ["documents/pdf-parsing", "testing/mocking"].
        limit: rows per label, at most 50.
        registry: pypi, npm or mcp.
        """
        try:
            return self.service.search(SearchInput(labels, limit, registry))
        except ValueError as error:
            raise ToolError(str(error)) from error

    def get(self, name: str, registry: str | None = None) -> dict[str, Any] | None:
        """Everything known about one package or MCP server: signals, links, install command and an MCP server's tools."""
        return self.service.get(name, registry)

    def run(self) -> None:
        self.server.run("stdio")
