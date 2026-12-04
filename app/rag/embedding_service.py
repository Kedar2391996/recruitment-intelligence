
import os
import math

from pathlib import Path
from dotenv import load_dotenv

from openai import (
    OpenAI,
    AuthenticationError,
    RateLimitError,
    APIConnectionError,
    APITimeoutError,
    APIStatusError,
)


ROOT_DIR = Path(__file__).resolve().parents[2]

load_dotenv(ROOT_DIR / ".env")


class EmbeddingServiceError(RuntimeError):

    def __init__(
        self,
        code: str,
        message: str,
        retryable: bool = False,
    ):
        super().__init__(message)
        self.code = code
        self.retryable = retryable


class EmbeddingService:

    def __init__(self):

        api_key = os.getenv("OPENROUTER_API_KEY")

        if not api_key:
            raise EmbeddingServiceError(
                "MISSING_API_KEY",
                "OpenRouter API key is not configured.",
            )

        self.base_url = os.getenv(
            "OPENROUTER_BASE_URL",
            "https://openrouter.ai/api/v1",
        )

        self.model = os.getenv(
            "OPENROUTER_EMBEDDING_MODEL",
            "nvidia/nemotron-3.5-embed-1b:free",
        )

        self.dimensions = int(
            os.getenv(
                "OPENROUTER_EMBEDDING_DIMENSIONS",
                "1536",
            )
        )

        self.batch_size = int(
            os.getenv(
                "OPENROUTER_EMBEDDING_BATCH_SIZE",
                "64",
            )
        )

        if not self.model.endswith(":free"):
            raise ValueError(
                "Only free embedding models are allowed."
            )

        if self.dimensions != 1536:
            raise ValueError(
                "Embedding dimensions must match "
                "the database VECTOR(1536) column."
            )

        if not 1 <= self.batch_size <= 128:
            raise ValueError(
                "Embedding batch size must be "
                "between 1 and 128."
            )

        self.client = OpenAI(
            api_key=api_key,
            base_url=self.base_url,
            timeout=60.0,
            max_retries=0,
        )

    def embed_text(
        self,
        text: str,
    ) -> list[float]:

        return self.embed_texts([text])[0]

    def embed_texts(
        self,
        texts: list[str],
    ) -> list[list[float]]:

        if not texts:
            return []

        if any(
            not isinstance(text, str)
            or not text.strip()
            for text in texts
        ):
            raise ValueError(
                "Embedding input must contain "
                "non-empty text."
            )

        embeddings = []

        for start in range(
            0,
            len(texts),
            self.batch_size,
        ):

            batch = texts[
                start:start + self.batch_size
            ]

            embeddings.extend(
                self._embed_batch(batch)
            )

        return embeddings

    def _embed_batch(
        self,
        texts: list[str],
    ) -> list[list[float]]:

        try:

            response = self.client.embeddings.create(
                model=self.model,
                input=texts,
                dimensions=self.dimensions,
                encoding_format="float",
            )

        except AuthenticationError:
            raise EmbeddingServiceError(
                "AUTHENTICATION_FAILED",
                "OpenRouter API authentication failed.",
                retryable=False,
            ) from None

        except RateLimitError as exc:

            error_body = exc.body

            if not isinstance(error_body, dict):
                error_body = {}

            error_details = error_body.get(
                "error",
                error_body,
            )

            if not isinstance(error_details, dict):
                error_details = {}

            error_code = (
                error_details.get("code")
                or exc.code
            )

            error_type = error_details.get("type")

            if (
                error_code in (
                    "insufficient_quota",
                    "credit_balance_exhausted",
                )
                or error_type == "insufficient_quota"
            ):
                raise EmbeddingServiceError(
                    "INSUFFICIENT_QUOTA",
                    "OpenRouter API quota is unavailable.",
                    retryable=False,
                ) from None

            raise EmbeddingServiceError(
                "RATE_LIMIT_EXCEEDED",
                "OpenRouter or its upstream provider "
                "has reached a rate limit.",
                retryable=True,
            ) from None

        except APITimeoutError:
            raise EmbeddingServiceError(
                "EMBEDDING_TIMEOUT",
                "Embedding API request timed out.",
                retryable=True,
            ) from None

        except APIConnectionError:
            raise EmbeddingServiceError(
                "CONNECTION_FAILED",
                "Unable to connect to OpenRouter API.",
                retryable=True,
            ) from None

        except APIStatusError as exc:

            if exc.status_code == 402:
                raise EmbeddingServiceError(
                    "PAYMENT_REQUIRED",
                    "OpenRouter returned a payment "
                    "or credit requirement.",
                    retryable=False,
                ) from None

            if exc.status_code == 403:
                raise EmbeddingServiceError(
                    "ACCESS_DENIED",
                    "Access to the embedding model "
                    "was denied.",
                    retryable=False,
                ) from None

            if exc.status_code == 404:
                raise EmbeddingServiceError(
                    "MODEL_NOT_AVAILABLE",
                    "Embedding model or endpoint "
                    "is currently unavailable.",
                    retryable=False,
                ) from None

            raise EmbeddingServiceError(
                f"OPENROUTER_HTTP_{exc.status_code}",
                "Embedding API returned an error.",
                retryable=(
                    exc.status_code >= 500
                    or exc.status_code in (
                        408,
                        409,
                        429,
                    )
                ),
            ) from None

        if not response.data:
            raise EmbeddingServiceError(
                "EMPTY_RESPONSE",
                "Embedding API returned no vectors.",
            )

        ordered_data = sorted(
            response.data,
            key=lambda item: item.index,
        )

        if [
            item.index for item in ordered_data
        ] != list(range(len(texts))):

            raise EmbeddingServiceError(
                "INVALID_RESPONSE",
                "Embedding response indexes "
                "do not match the input batch.",
            )

        embeddings = []

        for item in ordered_data:

            vector = item.embedding

            if len(vector) != self.dimensions:
                raise EmbeddingServiceError(
                    "DIMENSION_MISMATCH",
                    "Unexpected embedding dimensions. "
                    f"Expected {self.dimensions}, "
                    f"received {len(vector)}.",
                )

            if not all(
                math.isfinite(value)
                for value in vector
            ):
                raise EmbeddingServiceError(
                    "INVALID_VECTOR",
                    "Embedding contains invalid values.",
                )

            if not any(vector):
                raise EmbeddingServiceError(
                    "INVALID_VECTOR",
                    "Embedding is a zero vector.",
                )

            embeddings.append(vector)

        return embeddings
