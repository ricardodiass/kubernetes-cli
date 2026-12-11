#!/usr/bin/env python3
"""Compatibility entry point for the original script name."""

import kubernetes_cli


if __name__ == "__main__":
    raise SystemExit(kubernetes_cli.main())
