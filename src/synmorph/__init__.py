# SPDX-License-Identifier: AGPL-3.0-or-later
"""SynMorph: hybrid 3D reconstruction pipeline.

The package is importable without third-party dependencies. Geometry stages import
optional libraries lazily, so ingestion, artifact handling and validation run on a
bare Python installation (ARCH-0009).
"""

__version__ = "0.1.0"

# Version of the artifact contract (ARCH-0008). Bumped when the on-disk shape of
# artifacts changes incompatibly.
SCHEMA_API = "1.0"
