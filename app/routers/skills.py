import io
import zipfile
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.models.errors import ErrorResponse, ReloadResponse
from app.models.skill import SkillPublic

router = APIRouter(prefix="/api")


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


@router.post(
    "/reload",
    response_model=ReloadResponse,
    summary="Reload skills from the filesystem",
)
def reload_skills(request: Request):
    manager = _get_skill_manager(request)
    count = manager.load()
    return ReloadResponse(status="ok", skills_count=count)
