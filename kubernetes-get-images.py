#!/usr/bin/env python3
"""Compatibility entry point for the original script name."""

from kubernetes_cli import main


if __name__ == "__main__":
    raise SystemExit(main())
