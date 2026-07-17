from __future__ import annotations


def deploy_project(provider: str, project_path: str) -> None:
    """Placeholder for hosting/deployment adapters."""
    raise RuntimeError(
        f"Deployment is not connected yet for {provider}. "
        "Add a provider adapter and require confirmation before uploading code."
    )
