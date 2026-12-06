"""Solution registry for Disconnected AI (list / publish / download metadata).

Local filesystem store is the v1 default. A GCS-shaped backend stub documents
how Cloud Store plugs in later — no GCP provisioning here. Packages never
embed cloud LLM endpoints.
"""

from disconnected_ai_registry.models import DownloadInfo, RegistryRecord, SolutionSummary
from disconnected_ai_registry.store import SolutionStore, get_store

__all__ = [
    "DownloadInfo",
    "RegistryRecord",
    "SolutionStore",
    "SolutionSummary",
    "get_store",
    "__version__",
]

__version__ = "0.1.0"
