"""Solution package format helpers (validate / scaffold). Stdlib only."""

from disconnected_ai_package.manifest import (
    FORMAT_VERSION,
    KB_FILES,
    KB_REQUIRED_FILES,
    KB_VECTORS_NAME,
    REPLACE_POLICY,
    ValidationError,
    ValidationResult,
    scaffold_package,
    validate_package,
)

__all__ = [
    "FORMAT_VERSION",
    "KB_FILES",
    "KB_REQUIRED_FILES",
    "KB_VECTORS_NAME",
    "REPLACE_POLICY",
    "ValidationError",
    "ValidationResult",
    "scaffold_package",
    "validate_package",
]

__version__ = "0.1.0"
