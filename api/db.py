from __future__ import annotations

import os
from dataclasses import dataclass

from cassandra.cluster import Cluster, Session


@dataclass
class CassandraConfig:
    host: str = os.getenv("CASSANDRA_HOST", "127.0.0.1")
    port: int = int(os.getenv("CASSANDRA_PORT", "9042"))
    keyspace: str = os.getenv("CASSANDRA_KEYSPACE", "smart_city")


class CassandraClient:
    def __init__(self, config: CassandraConfig | None = None) -> None:
        self.config = config or CassandraConfig()
        self.cluster: Cluster | None = None
        self.session: Session | None = None

    def connect(self) -> Session:
        if self.session is not None:
            return self.session
        self.cluster = Cluster([self.config.host], port=self.config.port)
        self.session = self.cluster.connect(self.config.keyspace)
        return self.session

    def close(self) -> None:
        if self.cluster is not None:
            self.cluster.shutdown()
        self.cluster = None
        self.session = None
