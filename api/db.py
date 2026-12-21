from __future__ import annotations

import os
from dataclasses import dataclass

from cassandra.cluster import Cluster, Session


def _parse_hosts(value: str) -> list[str]:
    return [h.strip() for h in value.split(",") if h.strip()]


@dataclass
class CassandraConfig:
    hosts: list[str] = None  # type: ignore[assignment]
    port: int = int(os.getenv("CASSANDRA_PORT", "9042"))
    keyspace: str = os.getenv("CASSANDRA_KEYSPACE", "smart_city")

    def __post_init__(self) -> None:
        if self.hosts is None:
            raw = os.getenv("CASSANDRA_HOSTS") or os.getenv("CASSANDRA_HOST", "127.0.0.1")
            self.hosts = _parse_hosts(raw)


class CassandraClient:
    def __init__(self, config: CassandraConfig | None = None) -> None:
        self.config = config or CassandraConfig()
        self.cluster: Cluster | None = None
        self.session: Session | None = None

    def connect(self) -> Session:
        if self.session is not None:
            return self.session
        self.cluster = Cluster(self.config.hosts, port=self.config.port)
        self.session = self.cluster.connect(self.config.keyspace)
        return self.session

    def close(self) -> None:
        if self.cluster is not None:
            self.cluster.shutdown()
        self.cluster = None
        self.session = None
