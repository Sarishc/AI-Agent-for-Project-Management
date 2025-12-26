"""LLM provider interface and implementations."""
import json
import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from pydantic import BaseModel

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def generate_structured_output(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[BaseModel],
        temperature: float = 0.7,
    ) -> Dict[str, Any]:
        """
        Generate structured output from an LLM.

        Args:
            system_prompt: The system/instruction prompt
            user_prompt: The user's input prompt
            response_schema: Pydantic model defining expected response structure
            temperature: Sampling temperature (0.0-1.0)

        Returns:
            Dict containing the structured response

        Raises:
            Exception: If LLM call fails
        """
        pass

    @abstractmethod
    async def fix_json(
        self,
        broken_json: str,
        error_message: str,
        expected_schema: type[BaseModel],
    ) -> Dict[str, Any]:
        """
        Attempt to fix malformed JSON.

        Args:
            broken_json: The malformed JSON string
            error_message: The validation error message
            expected_schema: Pydantic model defining expected structure

        Returns:
            Dict containing the fixed JSON

        Raises:
            Exception: If fix attempt fails
        """
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI LLM provider implementation."""

    def __init__(self, api_key: str, model: str = "gpt-4", default_temperature: float = 0.7):
        """
        Initialize OpenAI provider.

        Args:
            api_key: OpenAI API key
            model: Model to use (e.g., "gpt-4", "gpt-3.5-turbo")
            default_temperature: Default temperature for generation
        """
        from openai import AsyncOpenAI

        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        self.default_temperature = default_temperature
        logger.info(f"Initialized OpenAI provider with model: {model}")

    async def generate_structured_output(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[BaseModel],
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Generate structured output using OpenAI's API."""
        if temperature is None:
            temperature = self.default_temperature

        try:
            # Get JSON schema from Pydantic model
            schema = response_schema.model_json_schema()
            schema_str = json.dumps(schema, indent=2)

            # Enhanced system prompt with strict JSON instructions
            enhanced_system_prompt = f"""{system_prompt}

You MUST respond with VALID JSON that strictly adheres to this schema:

{schema_str}

CRITICAL INSTRUCTIONS:
- Your response must be ONLY valid JSON, no markdown formatting, no extra text
- All required fields must be present
- Arrays must contain appropriate items
- Follow the exact structure defined in the schema
- Do not include any explanatory text before or after the JSON
"""

            logger.info(f"Calling OpenAI API with model: {self.model}, temperature: {temperature}")

            response = await self.client.chat.completions.create(
                model=self.model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": enhanced_system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},  # Force JSON mode
            )

            content = response.choices[0].message.content
            if not content:
                raise ValueError("Empty response from OpenAI")

            logger.debug(f"Raw OpenAI response: {content[:500]}...")

            # Parse and return JSON
            result = json.loads(content)
            return result

        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}", exc_info=True)
            raise

    async def fix_json(
        self,
        broken_json: str,
        error_message: str,
        expected_schema: type[BaseModel],
    ) -> Dict[str, Any]:
        """Attempt to fix malformed JSON using OpenAI."""
        try:
            schema_str = json.dumps(expected_schema.model_json_schema(), indent=2)

            fix_prompt = f"""The following JSON is malformed or doesn't match the expected schema.

BROKEN JSON:
{broken_json}

VALIDATION ERROR:
{error_message}

EXPECTED SCHEMA:
{schema_str}

Please fix the JSON to match the schema exactly. Return ONLY the corrected JSON, no explanations."""

            system_prompt = """You are a JSON validation and repair assistant.
Your ONLY job is to output valid JSON that matches the provided schema.
Do not include any text before or after the JSON."""

            logger.info("Attempting to fix malformed JSON with OpenAI")

            response = await self.client.chat.completions.create(
                model=self.model,
                temperature=0.3,  # Lower temperature for more deterministic fixes
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": fix_prompt},
                ],
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content
            if not content:
                raise ValueError("Empty response from OpenAI during fix attempt")

            result = json.loads(content)
            logger.info("Successfully fixed JSON")
            return result

        except Exception as e:
            logger.error(f"Failed to fix JSON: {e}", exc_info=True)
            raise


def get_llm_provider(
    provider_name: str,
    api_key: str,
    model: str,
    temperature: float,
) -> LLMProvider:
    """
    Factory function to get an LLM provider instance.

    Args:
        provider_name: Name of the provider ("openai", etc.)
        api_key: API key for the provider
        model: Model name to use
        temperature: Default temperature

    Returns:
        LLMProvider instance

    Raises:
        ValueError: If provider is not supported
    """
    if provider_name.lower() == "openai":
        return OpenAIProvider(api_key=api_key, model=model, default_temperature=temperature)
    else:
        raise ValueError(f"Unsupported LLM provider: {provider_name}")

