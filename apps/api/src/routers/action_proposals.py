"""API router for action proposals."""
import json
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent.action_proposal_generator import ActionProposalGenerator
from src.agent.llm_provider import get_llm_provider
from src.config import get_settings
from src.database import get_db
from src.models.action_proposal import ActionProposal
from src.models.insight import Insight
from src.schemas.action_proposal import (
    ActionProposalCreate,
    ActionProposalListResponse,
    ActionProposalResponse,
    ActionProposalSummary,
)
from src.services.action_proposal_service import ActionProposalService

router = APIRouter(tags=["Action Proposals"])
logger = logging.getLogger(__name__)


def get_proposal_generator(db: AsyncSession = Depends(get_db)) -> ActionProposalGenerator:
    """Dependency to create an ActionProposalGenerator instance."""
    settings = get_settings()
    llm_provider = None

    if settings.openai_api_key:
        try:
            llm_provider = get_llm_provider(
                provider_name=settings.llm_provider,
                api_key=settings.openai_api_key,
                model=settings.openai_model,
                temperature=settings.openai_temperature,
            )
        except Exception as e:
            logger.warning(f"Failed to initialize LLM provider: {e}")

    return ActionProposalGenerator(db=db, llm_provider=llm_provider)


def get_proposal_service(db: AsyncSession = Depends(get_db)) -> ActionProposalService:
    """Dependency to create an ActionProposalService instance."""
    return ActionProposalService(db)


@router.post(
    "/projects/{project_id}/actions/propose",
    response_model=List[ActionProposalResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Generate action proposals from insights",
    description="""Generate actionable proposals based on recent insights for a project.
    
This endpoint:
1. Fetches recent insights for the project
2. Generates specific action proposals (e.g., assign task, comment on PR)
3. Stores proposals in 'proposed' status
4. Returns the created proposals

Action types:
- assign_task: Assign a task to a user
- comment_pr: Add a comment to a PR/task
- request_clarification: Request clarification on a task
""",
)
async def propose_actions(
    project_id: int,
    max_proposals: int = Query(default=5, ge=1, le=20, description="Maximum number of proposals to generate"),
    generator: ActionProposalGenerator = Depends(get_proposal_generator),
    proposal_service: ActionProposalService = Depends(get_proposal_service),
    db: AsyncSession = Depends(get_db),
):
    """Generate action proposals from insights."""
    try:
        # Get recent insights
        from src.services.insight_service import InsightService
        insight_service = InsightService(db)
        insights = await insight_service.get_latest_insights(project_id, limit=10)

        if not insights:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No insights found for project {project_id}. Run insight detection first.",
            )

        # Generate proposals
        proposal_schemas = await generator.generate_proposals_from_insights(
            project_id=project_id,
            insights=insights,
            max_proposals=max_proposals,
        )

        # Create proposals in database
        created_proposals = []
        for proposal_schema in proposal_schemas:
            proposal = await proposal_service.create_proposal(
                project_id=project_id,
                proposal_data=proposal_schema,
                actor="system",
            )
            created_proposals.append(proposal)

        # Convert to response format
        result = []
        for proposal in created_proposals:
            payload = json.loads(proposal.payload_json)
            result.append(
                ActionProposalResponse(
                    id=proposal.id,
                    project_id=proposal.project_id,
                    tool_name=proposal.tool_name,
                    payload=payload,
                    rationale=proposal.rationale,
                    confidence=proposal.confidence,
                    status=proposal.status,
                    created_at=proposal.created_at,
                    updated_at=proposal.updated_at,
                )
            )

        logger.info(f"Created {len(result)} action proposals for project {project_id}")
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate action proposals: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate action proposals: {str(e)}",
        )


@router.post(
    "/actions/{action_id}/approve",
    response_model=ActionProposalResponse,
    summary="Approve an action proposal",
    description="Approve a proposed action, allowing it to be executed.",
)
async def approve_action(
    action_id: int,
    proposal_service: ActionProposalService = Depends(get_proposal_service),
):
    """Approve an action proposal."""
    try:
        proposal = await proposal_service.approve_proposal(action_id, actor="user")
        if not proposal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Action proposal {action_id} not found",
            )

        payload = json.loads(proposal.payload_json)
        return ActionProposalResponse(
            id=proposal.id,
            project_id=proposal.project_id,
            tool_name=proposal.tool_name,
            payload=payload,
            rationale=proposal.rationale,
            confidence=proposal.confidence,
            status=proposal.status,
            created_at=proposal.created_at,
            updated_at=proposal.updated_at,
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to approve action proposal {action_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to approve action proposal",
        )


@router.post(
    "/actions/{action_id}/reject",
    response_model=ActionProposalResponse,
    summary="Reject an action proposal",
    description="Reject a proposed action, preventing it from being executed.",
)
async def reject_action(
    action_id: int,
    proposal_service: ActionProposalService = Depends(get_proposal_service),
):
    """Reject an action proposal."""
    try:
        proposal = await proposal_service.reject_proposal(action_id, actor="user")
        if not proposal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Action proposal {action_id} not found",
            )

        payload = json.loads(proposal.payload_json)
        return ActionProposalResponse(
            id=proposal.id,
            project_id=proposal.project_id,
            tool_name=proposal.tool_name,
            payload=payload,
            rationale=proposal.rationale,
            confidence=proposal.confidence,
            status=proposal.status,
            created_at=proposal.created_at,
            updated_at=proposal.updated_at,
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to reject action proposal {action_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reject action proposal",
        )


@router.post(
    "/actions/{action_id}/execute",
    response_model=ActionProposalResponse,
    summary="Execute an approved action proposal",
    description="Execute an approved action proposal. The action will be performed based on the tool_name and payload.",
)
async def execute_action(
    action_id: int,
    proposal_service: ActionProposalService = Depends(get_proposal_service),
):
    """Execute an approved action proposal."""
    try:
        proposal = await proposal_service.execute_proposal(action_id, actor="user")
        if not proposal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Action proposal {action_id} not found",
            )

        payload = json.loads(proposal.payload_json)
        return ActionProposalResponse(
            id=proposal.id,
            project_id=proposal.project_id,
            tool_name=proposal.tool_name,
            payload=payload,
            rationale=proposal.rationale,
            confidence=proposal.confidence,
            status=proposal.status,
            created_at=proposal.created_at,
            updated_at=proposal.updated_at,
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to execute action proposal {action_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to execute action proposal: {str(e)}",
        )


@router.get(
    "/projects/{project_id}/actions",
    response_model=ActionProposalListResponse,
    summary="List action proposals for a project",
    description="Retrieve action proposals for a project, optionally filtered by status.",
)
async def list_action_proposals(
    project_id: int,
    status_filter: str | None = Query(default=None, description="Filter by status (proposed/approved/rejected/executed/failed)"),
    limit: int = Query(default=50, ge=1, le=100, description="Maximum number of proposals to return"),
    proposal_service: ActionProposalService = Depends(get_proposal_service),
):
    """List action proposals for a project."""
    proposals = await proposal_service.get_proposals_by_project(
        project_id=project_id,
        status=status_filter,
        limit=limit,
    )

    # Get statistics
    stats = await proposal_service.get_proposal_stats(project_id)

    # Convert to response format
    proposal_responses = []
    for proposal in proposals:
        payload = json.loads(proposal.payload_json)
        proposal_responses.append(
            ActionProposalResponse(
                id=proposal.id,
                project_id=proposal.project_id,
                tool_name=proposal.tool_name,
                payload=payload,
                rationale=proposal.rationale,
                confidence=proposal.confidence,
                status=proposal.status,
                created_at=proposal.created_at,
                updated_at=proposal.updated_at,
            )
        )

    return ActionProposalListResponse(
        proposals=proposal_responses,
        total=stats.get("proposed", 0) + stats.get("approved", 0) + stats.get("rejected", 0) + stats.get("executed", 0) + stats.get("failed", 0),
        proposed=stats.get("proposed", 0),
        approved=stats.get("approved", 0),
        rejected=stats.get("rejected", 0),
        executed=stats.get("executed", 0),
    )


@router.get(
    "/actions/{action_id}",
    response_model=ActionProposalResponse,
    summary="Get a specific action proposal",
    description="Retrieve a specific action proposal by its ID.",
)
async def get_action_proposal(
    action_id: int,
    proposal_service: ActionProposalService = Depends(get_proposal_service),
):
    """Get a specific action proposal."""
    proposal = await proposal_service.get_proposal(action_id)
    if not proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Action proposal {action_id} not found",
        )

    payload = json.loads(proposal.payload_json)
    return ActionProposalResponse(
        id=proposal.id,
        project_id=proposal.project_id,
        tool_name=proposal.tool_name,
        payload=payload,
        rationale=proposal.rationale,
        confidence=proposal.confidence,
        status=proposal.status,
        created_at=proposal.created_at,
        updated_at=proposal.updated_at,
    )
