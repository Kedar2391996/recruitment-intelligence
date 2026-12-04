
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
)
from openai import (
    AuthenticationError,
    RateLimitError,
    APIConnectionError,
    APITimeoutError,
    APIStatusError,
)
from pydantic import BaseModel, ValidationError


ROOT_DIR = Path(__file__).resolve().parents[2]

load_dotenv(ROOT_DIR / ".env")


class LLMServiceError(RuntimeError):

    def __init__(
        self,
        code: str,
        message: str,
        retryable: bool = False,
    ):

        super().__init__(message)

        self.code = code
        self.retryable = retryable


class LLMService:

    def __init__(self):

        self.api_key = os.getenv(
            "OPENROUTER_API_KEY", ""
        )

        self.base_url = os.getenv(
            "OPENROUTER_BASE_URL",
            "https://openrouter.ai/api/v1",
        )

        self.primary_model = os.getenv(
            "OPENROUTER_LLM_MODEL", ""
        ).strip()

        fallback_config = os.getenv(
            "OPENROUTER_LLM_FALLBACK_MODELS", ""
        )

        fallback_models = [
            model.strip()
            for model in fallback_config.split(",")
            if model.strip()
        ]

        self.models = list(
            dict.fromkeys(
                [self.primary_model] + fallback_models
            )
        )

        self.temperature = float(
            os.getenv(
                "OPENROUTER_LLM_TEMPERATURE", "0.1"
            )
        )

        self.max_tokens = int(
            os.getenv(
                "OPENROUTER_LLM_MAX_TOKENS", "4096"
            )
        )

        self.timeout = float(
            os.getenv(
                "OPENROUTER_LLM_TIMEOUT", "90"
            )
        )

        self._validate_configuration()

    def _validate_configuration(self):

        if not self.api_key:
            raise ValueError(
                "OPENROUTER_API_KEY is required."
            )

        if (
            self.base_url.rstrip("/")
            != "https://openrouter.ai/api/v1"
        ):
            raise ValueError(
                "Only the OpenRouter API is allowed."
            )

        for model in self.models:

            if not model.endswith(":free"):
                raise ValueError(
                    f"Only free models are allowed: {model}"
                )

        if not 0 <= self.temperature <= 2:
            raise ValueError(
                "Temperature must be between 0 and 2."
            )

        if self.max_tokens <= 0:
            raise ValueError(
                "Max tokens must be positive."
            )

        if self.timeout <= 0:
            raise ValueError(
                "Timeout must be positive."
            )

    def _create_client(self, model: str):

        return ChatOpenAI(
            model=model,
            api_key=self.api_key,
            base_url=self.base_url,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            timeout=self.timeout,
            max_retries=0,
        )

    def _classify_error(
        self,
        error: Exception,
    ) -> LLMServiceError:

        if isinstance(error, LLMServiceError):
            return error

        if isinstance(error, AuthenticationError):

            return LLMServiceError(
                code="LLM_AUTHENTICATION_FAILED",
                message="OpenRouter authentication failed.",
                retryable=False,
            )

        if isinstance(error, RateLimitError):

            body = getattr(error, "body", None)

            details = body if isinstance(body, dict) else {}

            details = details.get("error", details)

            if not isinstance(details, dict):
                details = {}

            metadata = details.get("metadata") or {}

            if not isinstance(metadata, dict):
                metadata = {}

            limit_source = metadata.get("limit_source")

            if limit_source == "upstream_provider_shared_pool":

                return LLMServiceError(
                    code="LLM_PROVIDER_RATE_LIMIT",
                    message="Upstream provider rate-limited.",
                    retryable=True,
                )

            return LLMServiceError(
                code="LLM_RATE_LIMIT",
                message=(
                    "Rate limit encountered. "
                    "Account or provider limit is unknown."
                ),
                retryable=False,
            )

        if isinstance(error, APITimeoutError):

            return LLMServiceError(
                code="LLM_TIMEOUT",
                message="LLM request timed out.",
                retryable=True,
            )

        if isinstance(error, APIConnectionError):

            return LLMServiceError(
                code="LLM_CONNECTION_ERROR",
                message="Unable to connect to OpenRouter.",
                retryable=True,
            )

        if isinstance(error, APIStatusError):

            status = error.status_code

            return LLMServiceError(
                code=f"LLM_HTTP_{status}",
                message=f"LLM API returned HTTP {status}.",
                retryable=(
                    status >= 500 or status == 408
                ),
            )

        return LLMServiceError(
            code="LLM_UNEXPECTED_ERROR",
            message=(
                f"Unexpected LLM error: "
                f"{type(error).__name__}"
            ),
            retryable=False,
        )

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[BaseModel] | None = None,
    ) -> dict:

        if not system_prompt.strip():
            raise ValueError(
                "System prompt cannot be empty."
            )

        if not user_prompt.strip():
            raise ValueError(
                "User prompt cannot be empty."
            )

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]

        attempts = []

        for model in self.models:

            try:

                client = self._create_client(model)

                response = client.invoke(messages)

                metadata = (
                    response.response_metadata or {}
                )

                finish_reason = metadata.get(
                    "finish_reason"
                )

                if finish_reason == "length":

                    raise LLMServiceError(
                        code="LLM_RESPONSE_TRUNCATED",
                        message="LLM token limit reached.",
                        retryable=True,
                    )

                content = response.content

                if (
                    not isinstance(content, str)
                    or not content.strip()
                ):

                    raise LLMServiceError(
                        code="LLM_EMPTY_RESPONSE",
                        message="LLM returned no text.",
                        retryable=True,
                    )

                parsed_data = None

                if response_schema is not None:

                    json_content = content.strip()

                    if json_content.startswith("```"):

                        lines = json_content.splitlines()

                        if (
                            len(lines) >= 3
                            and lines[-1].strip() == "```"
                        ):
                            json_content = "\n".join(
                                lines[1:-1]
                            )

                    try:

                        validated = (
                            response_schema.model_validate_json(
                                json_content
                            )
                        )

                        parsed_data = validated.model_dump(
                            mode="json"
                        )

                    except ValidationError as error:

                        raise LLMServiceError(
                            code="LLM_INVALID_STRUCTURED_OUTPUT",
                            message=(
                                "Response failed schema validation."
                            ),
                            retryable=True,
                        ) from error

                attempts.append({
                    "model": model,
                    "status": "SUCCESS",
                })

                return {
                    "success": True,
                    "content": content,
                    "parsed_data": parsed_data,
                    "requested_model": model,
                    "actual_model": metadata.get(
                        "model_name", model
                    ),
                    "fallback_used": (
                        model != self.primary_model
                    ),
                    "finish_reason": finish_reason,
                    "usage": response.usage_metadata or {},
                    "attempts": attempts,
                }

            except Exception as error:

                classified = self._classify_error(error)

                attempts.append({
                    "model": model,
                    "status": "FAILED",
                    "error_code": classified.code,
                    "message": str(classified),
                    "retryable": classified.retryable,
                })

                if not classified.retryable:

                    return {
                        "success": False,
                        "error": {
                            "code": classified.code,
                            "message": str(classified),
                            "retryable": False,
                        },
                        "attempts": attempts,
                    }

        return {
            "success": False,
            "error": {
                "code": "LLM_ALL_MODELS_FAILED",
                "message": (
                    "All configured free models failed."
                ),
                "retryable": True,
            },
            "attempts": attempts,
        }
