import io
import mimetypes
import zipfile
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, Response, StreamingResponse

from app.models.errors import ErrorResponse, ReloadResponse, SkillFileListResponse
from app.models.skill import SkillPublic

router = APIRouter(prefix="/api")

# mimetypes does not recognize .md by default
mimetypes.add_type("text/markdown", ".md")


def _get_skill_manager(request: Request):
    return request.app.state.skill_manager


@router.get(
    "/skills",
    response_model=list[SkillPublic],
    summary="List all available skills",
)
def list_skills(request: Request):
    manager = _get_skill_manager(request)
    skills = manager.get_all_skills()
    return [SkillPublic(**s.model_dump(exclude={"path"})) for s in skills]


@router.get(
    "/skills/{skill_name}/download",
    summary="Download a skill as a zip archive",
    responses={
        200: {"content": {"application/zip": {}}},
        404: {"model": ErrorResponse},
    },
)
def download_skill(skill_name: str, request: Request):
    manager = _get_skill_manager(request)
    skill = manager.get_skill_by_name(skill_name)

    if skill is None:
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                code="SKILL_NOT_FOUND",
                message=f"Skill '{skill_name}' does not exist",
            ).model_dump(),
        )

    skill_path = Path(skill.path)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in skill_path.rglob("*"):
            if file_path.is_file():
                arcname = file_path.relative_to(skill_path.parent)
                zf.write(file_path, arcname)
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{skill_name}.zip"',
        },
    )


@router.get(
    "/skills/{skill_name}/files",
    response_model=SkillFileListResponse,
    summary="List all files in a skill folder",
    responses={404: {"model": ErrorResponse}},
)
def list_skill_files(skill_name: str, request: Request):
    manager = _get_skill_manager(request)
    skill = manager.get_skill_by_name(skill_name)

    if skill is None:
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                code="SKILL_NOT_FOUND",
                message=f"Skill '{skill_name}' does not exist",
            ).model_dump(),
        )

    skill_path = Path(skill.path)
    files = sorted(
        str(p.relative_to(skill_path))
        for p in skill_path.rglob("*")
        if p.is_file()
    )

    return SkillFileListResponse(skill_name=skill_name, files=files)


@router.get(
    "/skills/{skill_name}/files/{file_path:path}",
    summary="Get a specific file from a skill folder",
    responses={
        200: {"description": "File content"},
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
)
def get_skill_file(skill_name: str, file_path: str, request: Request):
    manager = _get_skill_manager(request)
    skill = manager.get_skill_by_name(skill_name)

    if skill is None:
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                code="SKILL_NOT_FOUND",
                message=f"Skill '{skill_name}' does not exist",
            ).model_dump(),
        )

    skill_path = Path(skill.path).resolve()
    target_path = (skill_path / file_path).resolve()

    # Path traversal protection: ensure target is within skill directory
    if not str(target_path).startswith(str(skill_path)):
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse(
                code="INVALID_FILE_PATH",
                message="File path escapes skill directory",
            ).model_dump(),
        )

    if not target_path.exists():
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                code="FILE_NOT_FOUND",
                message=f"File '{file_path}' not found in skill '{skill_name}'",
            ).model_dump(),
        )

    if not target_path.is_file():
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse(
                code="INVALID_FILE_PATH",
                message=f"'{file_path}' is not a file",
            ).model_dump(),
        )

    media_type, _ = mimetypes.guess_type(str(target_path))
    if media_type is None:
        media_type = "application/octet-stream"

    return FileResponse(
        path=str(target_path),
        media_type=media_type,
        filename=target_path.name,
    )


@router.post(
    "/reload",
    response_model=ReloadResponse,
    summary="Reload skills from the filesystem",
)
def reload_skills(request: Request):
    manager = _get_skill_manager(request)
    count = manager.load()
    return ReloadResponse(status="ok", skills_count=count)
