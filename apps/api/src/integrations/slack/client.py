"""Slack client wrapper for API interactions."""
import logging
from typing import List, Optional
from datetime import datetime

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

logger = logging.getLogger(__name__)


class SlackClient:
    """Slack API client wrapper."""

    def __init__(self, bot_token: str):
        """
        Initialize Slack client.

        Args:
            bot_token: Slack bot token (xoxb-...)
        """
        self.client = WebClient(token=bot_token)
        logger.info("Initialized Slack client")

    async def get_channel_messages(
        self,
        channel_id: str,
        limit: int = 100,
        oldest: Optional[float] = None,
        latest: Optional[float] = None,
    ) -> List[dict]:
        """
        Fetch recent messages from a Slack channel.

        Args:
            channel_id: Slack channel ID (e.g., "C1234567890")
            limit: Maximum number of messages to retrieve (1-1000)
            oldest: Unix timestamp of oldest message to retrieve
            latest: Unix timestamp of latest message to retrieve

        Returns:
            List of message dictionaries

        Raises:
            SlackApiError: If API call fails
        """
        try:
            result = self.client.conversations_history(
                channel=channel_id,
                limit=min(limit, 1000),  # Slack API max is 1000
                oldest=oldest,
                latest=latest,
            )

            messages = result.get("messages", [])
            logger.info(f"Retrieved {len(messages)} messages from channel {channel_id}")

            # Enrich messages with user info where available
            enriched_messages = []
            for msg in messages:
                enriched = dict(msg)
                
                # Try to get user info
                if "user" in msg:
                    try:
                        user_info = self.client.users_info(user=msg["user"])
                        enriched["user_name"] = user_info.get("user", {}).get("real_name") or user_info.get("user", {}).get("name", "")
                    except SlackApiError:
                        enriched["user_name"] = None
                
                enriched_messages.append(enriched)

            return enriched_messages

        except SlackApiError as e:
            logger.error(f"Slack API error: {e.response['error']}")
            raise

    def get_channel_info(self, channel_id: str) -> dict:
        """
        Get information about a channel.

        Args:
            channel_id: Slack channel ID

        Returns:
            Channel information dictionary

        Raises:
            SlackApiError: If API call fails
        """
        try:
            result = self.client.conversations_info(channel=channel_id)
            return result.get("channel", {})
        except SlackApiError as e:
            logger.error(f"Slack API error: {e.response['error']}")
            raise

    def list_channels(self, types: str = "public_channel,private_channel", limit: int = 100) -> List[dict]:
        """
        List channels the bot has access to.

        Args:
            types: Comma-separated list of channel types
            limit: Maximum number of channels to return

        Returns:
            List of channel dictionaries

        Raises:
            SlackApiError: If API call fails
        """
        try:
            result = self.client.conversations_list(types=types, limit=limit)
            return result.get("channels", [])
        except SlackApiError as e:
            logger.error(f"Slack API error: {e.response['error']}")
            raise

