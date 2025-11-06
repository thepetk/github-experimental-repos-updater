# github-experimental-repos-updater

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/downloads/)
[![Tests](https://github.com/thepetk/github-experimental-repos-updater/actions/workflows/ci.yaml/badge.svg)](https://github.com/thepetk/github-experimental-repos-updater/actions/workflows/ci.yaml)

Simple script that updates all experimental repos with an IMPORTANT notice.

## Setup

1. Install dependencies:

```bash
uv sync
```

2. Set required environment variables:

```bash
export GITHUB_TOKEN="your_github_token_here"
export GITHUB_ORG="your_organization_name_here"
```

## Usage

Run the script:

```bash
uv run python update_repos.py
```

Or activate the virtual environment and run directly:

```bash
source .venv/bin/activate
python update_repos.py
```

## Required Permissions

Your GitHub token needs the following scopes:

- `repo` (Full control of private repositories)
- `read:org` (Read org and team membership)
