"""Packaged demo and static data for the CLI."""

from __future__ import annotations

from importlib import resources

DEMO_TERRAFORM_PLAN = "terraform_plan_s3.json"


def read_demo_terraform_plan_bytes() -> bytes:
    """Load the bundled Terraform plan JSON used by ``--demo`` commands."""
    ref = resources.files(__package__) / DEMO_TERRAFORM_PLAN
    return ref.read_bytes()