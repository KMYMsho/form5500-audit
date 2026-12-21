"""Deterministic streaming accounting-identity and cross-year roll-forward auditor for US DOL Form 5500 datasets."""
from __future__ import annotations

from form5500_audit.across_years import audit_across_years
from form5500_audit.identities import FORMS, audit_identities

__all__ = ["FORMS", "audit_identities", "audit_across_years", "__version__"]
__version__ = "0.1.0"
