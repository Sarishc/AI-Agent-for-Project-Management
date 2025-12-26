"""API router for Slack integration."""
import json
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent.llm_provider import get_llm_provider
from src.agent.task_extractor import TaskExtractorAgent
from src.config import get_settings
from src.database import get_db
from src.integrations.slack.client import SlackClient
from src.integrations.slack.schemas import (
    SlackChannel,
    SlackMessage,
    ExtractTasksRequest,
    ExtractTasksResponse,
)
from src.models.event import Event
from src.models.task import Task, TaskPriority, TaskStatus

router = APIRouter(prefix="/integrations/slack", tags=["Slack Integration"])
logger = logging.getLogger(__name__)


def get_slack_client() -> SlackClient:
    """Dependency to create a Slack client instance."""
    settings = get_settings()
    if not settings.slack_bot_token:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Slack bot token not configured. Please set SLACK_BOT_TOKEN environment variable.",
        )

    return SlackClient(bot_token=settings.slack_bot_token)


def get_task_extractor(db: AsyncSession = Depends(get_db)) -> TaskExtractorAgent:
    """Dependency to create a TaskExtractorAgent instance."""
    settings = get_settings()
    if not settings.openai_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LLM provider not configured. Please set OPENAI_API_KEY environment variable.",
        )

    llm_provider = get_llm_provider(
        provider_name=settings.llm_provider,
        api_key=settings.openai_api_key,
        model=settings.openai_model,
        temperature=settings.openai_temperature,
    )

    return TaskExtractorAgent(db=db, llm_provider=llm_provider)


@router.get(
    "/channels",
    response_model=List[SlackChannel],
    summary="List Slack channels",
    description="Retrieve list of Slack channels the bot has access to.",
)
async def list_channels(
    slack_client: SlackClient = Depends(get_slack_client),
):
    """List Slack channels."""
    try:
        channels = slack_client.list_channels()
        
        return [
            SlackChannel(
                id=ch["id"],
                name=ch["name"],
                is_private=ch.get("is_private", False),
                num_members=ch.get("num_members"),
            )
            for ch in channels
        ]
    except Exception as e:
        logger.error(f"Failed to list channels: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list channels: {str(e)}",
        )


@router.get(
    "/channels/{channel_id}/messages",
    response_model=List[SlackMessage],
    summary="Get messages from a Slack channel",
    description="Retrieve recent messages from a Slack channel.",
)
async def get_channel_messages(
    channel_id: str,
    limit: int = Query(default=100, ge=1, le=1000, description="Maximum number of messages"),
    slack_client: SlackClient = Depends(get_slack_client),
):
    """Get messages from a Slack channel."""
    try:
        # Get channel info for name
        channel_info = slack_client.get_channel_info(channel_id)
        channel_name = channel_info.get("name", "")

        # Get messages
        raw_messages = await slack_client.get_channel_messages(channel_id, limit=limit)

        messages = []
        for msg in raw_messages:
            # Skip bot messages and system messages for MVP
            if msg.get("subtype") in ["bot_message", "channel_join", "channel_leave"]:
                continue

            # Only include messages with text
            if not msg.get("text"):
                continue

            messages.append(
                SlackMessage(
                    ts=msg["ts"],
                    text=msg["text"],
                    user=msg.get("user"),
                    user_name=msg.get("user_name"),
                    channel=channel_id,
                    channel_name=channel_name,
                )
            )

        return messages

    except Exception as e:
        logger.error(f"Failed to get messages: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get messages: {str(e)}",
        )


@router.post(
    "/ingest",
    status_code=status.HTTP_201_CREATED,
    summary="Ingest Slack messages as events",
    description="Store Slack messages as events in the database (type='slack_msg').",
)
async def ingest_messages(
    channel_id: str = Query(..., description="Slack channel ID"),
    limit: int = Query(default=100, ge=1, le=1000, description="Number of messages to ingest"),
    project_id: int = Query(..., description="Project ID to associate events with"),
    slack_client: SlackClient = Depends(get_slack_client),
    db: AsyncSession = Depends(get_db),
):
    """Ingest Slack messages as events."""
    try:
        # Get messages
        raw_messages = await slack_client.get_channel_messages(channel_id, limit=limit)
        channel_info = slack_client.get_channel_info(channel_id)
        channel_name = channel_info.get("name", "")

        ingested_count = 0

        for msg in raw_messages:
            # Skip bot and system messages
            if msg.get("subtype") in ["bot_message", "channel_join", "channel_leave"]:
                continue

            if not msg.get("text"):
                continue

            # Create event
            payload = {
                "channel_id": channel_id,
                "channel_name": channel_name,
                "ts": msg["ts"],
                "text": msg["text"],
                "user": msg.get("user"),
                "user_name": msg.get("user_name"),
            }

            event = Event(
                project_id=project_id,
                type="slack_msg",
                payload=json.dumps(payload),
            )

            db.add(event)
            ingested_count += 1

        await db.commit()

        logger.info(f"Ingested {ingested_count} messages from channel {channel_id}")

        return {
            "message": f"Successfully ingested {ingested_count} messages",
            "events_created": ingested_count,
        }

    except Exception as e:
        logger.error(f"Failed to ingest messages: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to ingest messages: {str(e)}",
        )


@router.post(
    "/extract-tasks",
    response_model=ExtractTasksResponse,
    status_code=status.HTTP_200_OK,
    summary="Extract tasks from Slack messages",
    description="""Extract actionable tasks from selected Slack messages using AI.
    
Returns a list of extracted tasks that can be reviewed and approved before creation.
""",
)
async def extract_tasks(
    request: ExtractTasksRequest,
    extractor: TaskExtractorAgent = Depends(get_task_extractor),
):
    """Extract tasks from Slack messages."""
    try:
        result = await extractor.extract_tasks(
            messages=request.messages,
            project_id=request.project_id,
        )

        return result

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Failed to extract tasks: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to extract tasks: {str(e)}",
        )

