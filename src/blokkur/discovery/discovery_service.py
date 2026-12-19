from __future__ import annotations

from blokkur.sources.ecosystems_client import EcosystemsClient
from blokkur.sources.top_pypi_client import TopPyPIClient


class DiscoveryService:
    def __init__(self, pypi: TopPyPIClient | None = None, ecosystems: EcosystemsClient | None = None) -> None:
        self.pypi = pypi or TopPyPIClient()
        self.ecosystems = ecosystems or EcosystemsClient()

    def close(self) -> None:
        self.pypi.close()
        self.ecosystems.close()

    def __enter__(self) -> DiscoveryService:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def discover(self, pypi: int, npm: int) -> list[str]:
        lines = [f"pypi:{name}" for name in self.pypi.top_projects(pypi)] if pypi else []
        if npm:
            lines += [f"npm:{name}" for name in self.ecosystems.top_packages("npm", npm)]
        return lines
