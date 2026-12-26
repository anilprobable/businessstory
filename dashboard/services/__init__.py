"""Application service layer for BusinessStory AI Studio V1.4.1."""

from dashboard.services.animation_providers import (
    ANIMATION_STYLES,
    FUTURE_V15_ENGINE_INTERFACES,
    build_v15_scene_contract,
    is_style_implemented,
    list_animation_styles,
)
from dashboard.services.artifact_service import ArtifactService
from dashboard.services.auth_service import AuthService, hash_passphrase
from dashboard.services.episode_generator import (
    build_production_episode_pack,
    validate_completed_documentary_output,
    validate_generated_episode_pack,
    write_isolated_project_workspace,
)
from dashboard.services.github_service import GitHubControlPlaneError, GitHubWorkflowService
from dashboard.services.logging_service import DashboardLogger, scrub_secrets
from dashboard.services.mock_backend import MockBackendService
from dashboard.services.project_service import DashboardProjectService, DuplicateSubmissionError
from dashboard.services.quota_service import (
    build_quota_snapshot,
    estimate_production_requirements,
    plan_future_narration_batching,
)
from dashboard.services.research_engine import generate_research_plan
from dashboard.services.story_director import (
    UNIVERSAL_PROMPT_EXAMPLES,
    detect_video_category,
    direct_documentary_story,
    infer_subject_name,
)
from dashboard.services.tts_providers import (
    LOCAL_TTS_MODEL_EVALUATION,
    TTSProviderRegistry,
    apply_pronunciation_dict,
    validate_uploaded_audio_bytes,
)
from dashboard.services.validation_service import (
    ValidationError,
    validate_chapter_edit,
    validate_project_creation,
    validate_workflow_dispatch_inputs,
)

__all__ = [
    "ANIMATION_STYLES",
    "ArtifactService",
    "AuthService",
    "DashboardLogger",
    "DashboardProjectService",
    "DuplicateSubmissionError",
    "FUTURE_V15_ENGINE_INTERFACES",
    "GitHubControlPlaneError",
    "GitHubWorkflowService",
    "LOCAL_TTS_MODEL_EVALUATION",
    "MockBackendService",
    "TTSProviderRegistry",
    "UNIVERSAL_PROMPT_EXAMPLES",
    "ValidationError",
    "apply_pronunciation_dict",
    "build_production_episode_pack",
    "build_quota_snapshot",
    "build_v15_scene_contract",
    "detect_video_category",
    "direct_documentary_story",
    "estimate_production_requirements",
    "generate_research_plan",
    "hash_passphrase",
    "infer_subject_name",
    "is_style_implemented",
    "list_animation_styles",
    "plan_future_narration_batching",
    "scrub_secrets",
    "validate_chapter_edit",
    "validate_completed_documentary_output",
    "validate_generated_episode_pack",
    "validate_project_creation",
    "validate_uploaded_audio_bytes",
    "validate_workflow_dispatch_inputs",
    "write_isolated_project_workspace",
]
