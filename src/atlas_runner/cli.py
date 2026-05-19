"""Python CLI entry point.

v0.1 production CLI is the bash script at ``bin/atlas-runner``. The pypi
package's ``atlas-runner`` console script (declared in pyproject.toml's
``[project.scripts]``) points here. v0.1 implementation: locate the bundled
``bin/atlas-runner`` and exec it with the user's args.

v1.0 replaces this shim with a native Python implementation that no longer
requires the bash script.

See:
    - bin/atlas-runner — the actual v0.1 driver
    - docs/cli-reference.md — full CLI flag reference
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> int:
    """Entry point for the ``atlas-runner`` console script.

    v0.1 behavior: find the bundled ``bin/atlas-runner`` bash script and
    exec it with the current process's argv. The bundled bash receives env
    vars (PROMPT_FILE, MODEL, etc.) unchanged.

    Returns:
        Bash exit code (forwarded to the calling shell).

    Raises:
        NotImplementedError: ships in v1.0 as a native Python implementation.
            v0.1: install the package and invoke ``bin/atlas-runner`` directly
            from the install location.
    """
    raise NotImplementedError(
        "Python CLI ships in v1.0. "
        "v0.1: invoke bin/atlas-runner directly from your install path. "
        "See docs/INSTALL.md."
    )


if __name__ == "__main__":
    sys.exit(main())
