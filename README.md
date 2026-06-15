# Skillhub API Server

A server for serving [Anthropic Claude Skills](https://agentskills.io/specification). It scans a configured filesystem directory for skill folders, parses their `SKILL.md` frontmatter, and exposes them via a REST API.

## Features

- **List all skills** with metadata (name, description, author, pluginId, etc.)
- **Download skills** as zip archives containing the full skill folder
- **Hot reload** skills without restarting the server
- Follows the [Agent Skills specification](https://agentskills.io/specification) for SKILL.md parsing and validation
- Unified JSON error responses for consistent API consumption
- Docker-ready for Kubernetes deployment

## Quick Start

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

### Install Dependencies

```bash
uv sync
```

### Configure

Copy the example environment file and adjust as needed:

```bash
cp .env.example .env
```

| Variable | Default | Description |
|---|---|---|
| `SKILLS_DIR` | `./skills` | Path to the directory containing skill folders |

### Run (Development)

```bash
uv run python main.py
```

The server starts at `http://localhost:8000`. Swagger UI is available at `http://localhost:8000/docs`.

### Run (Production with Docker)

```bash
docker build -t skillhub-api-server .
docker run -p 8000:8000 \
  -v /path/to/your/skills:/app/skills \
  -e SKILLS_DIR=/app/skills \
  skillhub-api-server
```

## Project Structure

```
skillhub-api-server/
├── app/
│   ├── main.py              # FastAPI app, lifespan, exception handlers
│   ├── config.py            # Pydantic Settings (reads .env)
│   ├── models/
│   │   ├── skill.py         # SkillMetadata, SkillPublic
│   │   └── errors.py        # ErrorResponse, ReloadResponse
│   ├── routers/
│   │   └── skills.py        # API route definitions
│   └── services/
│       ├── skill_scanner.py  # Filesystem scanning + YAML frontmatter parsing
│       └── skill_manager.py  # In-memory cache with thread-safe reload
├── skills/                  # Example skill folders for development
├── .env.example
├── Dockerfile
├── main.py                  # Entry point
└── pyproject.toml
```

## Skill Folder Format

Each skill is a folder containing a `SKILL.md` file with YAML frontmatter, following the [Agent Skills specification](https://agentskills.io/specification):

```
my-skill/
├── SKILL.md          # Required: metadata + instructions
├── scripts/          # Optional: executable code
├── references/       # Optional: documentation
└── assets/           # Optional: templates, resources
```

### SKILL.md Example

```markdown
---
name: my-skill
description: Extracts data from CSV files. Use when working with CSV or tabular data.
license: MIT
metadata:
  author: my-org
  version: "1.0"
  pluginId: my-skill
---

# My Skill

Instructions for Claude go here...
```

| Frontmatter Field | Required | Description |
|---|---|---|
| `name` | Yes | Lowercase letters, numbers, hyphens only (max 64 chars) |
| `description` | Yes | What the skill does and when to use it (max 1024 chars) |
| `license` | No | License name or reference |
| `compatibility` | No | Environment requirements (max 500 chars) |
| `metadata` | No | Arbitrary key-value map for custom fields (e.g. `author`, `pluginId`) |
| `allowed-tools` | No | Space-separated pre-approved tools (experimental) |

---

## API Reference

**Base URL:** `http://localhost:8000`

### List All Skills

Returns metadata for all valid skills found in the configured skills directory.

```
GET /api/skills
```

#### Response `200 OK`

```json
[
  {
    "name": "example-skill",
    "description": "An example skill for testing.",
    "license": "MIT",
    "compatibility": null,
    "metadata": {
      "author": "skillhub-dev",
      "version": "1.0",
      "pluginId": "example-skill"
    },
    "allowed-tools": null
  }
]
```

#### Response Fields

| Field | Type | Description |
|---|---|---|
| `name` | `string` | Unique skill identifier (matches folder name) |
| `description` | `string` | What the skill does and when to use it |
| `license` | `string \| null` | License name or reference |
| `compatibility` | `string \| null` | Environment requirements |
| `metadata` | `object` | Arbitrary key-value pairs from SKILL.md frontmatter |
| `allowed-tools` | `string \| null` | Pre-approved tools (experimental) |

---

### Download Skill

Downloads the entire skill folder as a zip archive, including SKILL.md, scripts, references, and assets.

```
GET /api/skills/{skill_name}/download
```

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `skill_name` | `string` | The `name` field of the skill (same as folder name and `pluginId`) |

#### Response `200 OK`

- **Content-Type:** `application/zip`
- **Content-Disposition:** `attachment; filename="{skill_name}.zip"`

The zip contains the full skill folder:

```
example-skill/
├── SKILL.md
├── scripts/
├── references/
└── assets/
```

#### Error Response `404 Not Found`

Returned when the specified skill does not exist.

```json
{
  "code": "SKILL_NOT_FOUND",
  "message": "Skill 'nonexistent' does not exist"
}
```

---

### List Skill Files

Lists all files within a skill folder, returning their relative paths.

```
GET /api/skills/{skill_name}/files
```

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `skill_name` | `string` | The skill name (same as folder name) |

#### Response `200 OK`

```json
{
  "skill_name": "example-skill",
  "files": [
    "SKILL.md",
    "scripts/extract.py",
    "references/REFERENCE.md"
  ]
}
```

| Field | Type | Description |
|---|---|---|
| `skill_name` | `string` | The skill name |
| `files` | `string[]` | Sorted list of relative file paths within the skill folder |

#### Error Response `404 Not Found`

```json
{
  "code": "SKILL_NOT_FOUND",
  "message": "Skill 'nonexistent' does not exist"
}
```

---

### Get Skill File

Returns the raw content of a specific file from a skill folder. The MIME type is automatically detected (e.g. `text/markdown` for `.md`, `text/plain` for `.txt`, `application/json` for `.json`).

```
GET /api/skills/{skill_name}/files/{file_path}
```

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `skill_name` | `string` | The skill name (same as folder name) |
| `file_path` | `string` | Relative path to the file within the skill folder (e.g. `SKILL.md`, `scripts/extract.py`) |

#### Response `200 OK`

Returns the file content directly with the appropriate `Content-Type` header.

- Text files: served with detected MIME type (e.g. `text/markdown; charset=utf-8`)
- Binary files: served as `application/octet-stream`

#### Error Response `404 Not Found`

```json
{
  "code": "SKILL_NOT_FOUND",
  "message": "Skill 'nonexistent' does not exist"
}
```

```json
{
  "code": "FILE_NOT_FOUND",
  "message": "File 'missing.txt' not found in skill 'example-skill'"
}
```

#### Error Response `400 Bad Request`

```json
{
  "code": "INVALID_FILE_PATH",
  "message": "File path escapes skill directory"
}
```

---

### Reload Skills

Triggers a rescan of the skills directory. Useful after adding, removing, or modifying skill folders without restarting the server.

```
POST /api/reload
```

#### Response `200 OK`

```json
{
  "status": "ok",
  "skills_count": 5
}
```

| Field | Type | Description |
|---|---|---|
| `status` | `string` | Always `"ok"` on success |
| `skills_count` | `integer` | Number of valid skills found after reload |

---

### Error Response Format

All errors follow a unified JSON format:

```json
{
  "code": "ERROR_CODE",
  "message": "Human-readable error description"
}
```

| Error Code | HTTP Status | Description |
|---|---|---|
| `SKILL_NOT_FOUND` | 404 | Requested skill does not exist |
| `FILE_NOT_FOUND` | 404 | Requested file does not exist within the skill folder |
| `INVALID_FILE_PATH` | 400 | File path is invalid, escapes the skill directory, or is not a file |
| `HTTP_ERROR` | varies | Generic HTTP errors (e.g. method not allowed) |
| `INTERNAL_ERROR` | 500 | Unexpected server error |

---

## Behavior Notes

- **Startup scan:** Skills are scanned and cached in memory at server startup. Invalid skill folders (missing SKILL.md, bad frontmatter) are skipped with a warning log.
- **`pluginId`:** This is a convention, not a separate field. Store it in the `metadata` map of your SKILL.md frontmatter. The skill `name` serves as the primary lookup key.
- **Thread safety:** The skill cache uses a lock, so concurrent requests and reloads are safe.
