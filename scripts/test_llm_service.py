
import os
from unittest.mock import patch, Mock

from pydantic import BaseModel, Field
from langchain_core.messages import AIMessage

from app.llm.llm_service import (
    LLMService,
    LLMServiceError,
)


class BottleneckAnalysis(BaseModel):

    requisition_code: str

    root_cause: str = Field(min_length=1)

    responsible_party: str = Field(min_length=1)

    recommended_action: str = Field(min_length=1)


def main():

    print("=" * 70)
    print("CENTRALIZED LLM SERVICE TESTING")
    print("=" * 70)

    service = LLMService()

    print(f"\nPrimary model: {service.primary_model}")
    print(f"Configured models: {service.models}")

    assert all(
        model.endswith(":free")
        for model in service.models
    )

    print("PASS - Free model configuration")

    # Test 1: Actual LLM inference

    response = service.generate(
        system_prompt=(
            "You are a recruitment operations analyst."
        ),
        user_prompt=(
            "Explain a supplier candidate submission "
            "SLA breach in two concise sentences."
        ),
    )

    assert response["success"], response

    print("\nPASS - Basic LLM inference")
    print("Model:", response["actual_model"])
    print("Response:", response["content"])
    print("Usage:", response["usage"])

    # Test 2: Actual structured response

    structured = service.generate(
        system_prompt=(
            "You are a recruitment operations analyst. "
            "Return only valid JSON with these string fields: "
            "requisition_code, root_cause, responsible_party, "
            "recommended_action."
        ),
        user_prompt=(
            "Requisition REQ0004 has four open positions. "
            "Two suppliers breached candidate submission "
            "SLAs. No candidates have been submitted. "
            "No MSP screening or hiring manager review "
            "is pending. An eligible additional supplier "
            "is available. Recommend an action requiring "
            "MSP manager approval before execution."
        ),
        response_schema=BottleneckAnalysis,
    )

    assert structured["success"], structured

    assert (
        structured["parsed_data"]["requisition_code"]
        == "REQ0004"
    )

    print("\nPASS - Structured response validation")
    print("Model:", structured["actual_model"])
    print("Parsed response:", structured["parsed_data"])

    # Test 3: Simulated primary model timeout

    failed_client = Mock()

    failed_client.invoke.side_effect = LLMServiceError(
        code="LLM_TIMEOUT",
        message="Simulated primary model timeout.",
        retryable=True,
    )

    successful_client = Mock()

    successful_client.invoke.return_value = AIMessage(
        content="Fallback response successful.",
        response_metadata={
            "model_name": service.models[1],
            "finish_reason": "stop",
        },
    )

    with patch.object(
        service,
        "_create_client",
        side_effect=[
            failed_client,
            successful_client,
        ],
    ):

        fallback = service.generate(
            system_prompt="You are an analyst.",
            user_prompt="Analyze the bottleneck.",
        )

    assert fallback["success"], fallback
    assert fallback["fallback_used"]
    assert len(fallback["attempts"]) == 2

    print("\nPASS - Automatic model fallback")
    print("Attempts:", fallback["attempts"])

    # Test 4: All models unavailable

    with patch.object(
        service,
        "_create_client",
        return_value=failed_client,
    ):

        failure = service.generate(
            system_prompt="You are an analyst.",
            user_prompt="Analyze the bottleneck.",
        )

    assert not failure["success"]

    assert (
        failure["error"]["code"]
        == "LLM_ALL_MODELS_FAILED"
    )

    print("PASS - Graceful failure handling")

    # Test 5: Reject paid model configuration

    with patch.dict(
        os.environ,
        {
            "OPENROUTER_LLM_MODEL":
                "openai/gpt-4o",
        },
    ):

        try:

            LLMService()

        except ValueError:

            print("PASS - Paid model rejected")

        else:

            raise AssertionError(
                "Paid model should not be allowed."
            )

    # Test 6: Non-retryable failure

    authentication_client = Mock()

    authentication_client.invoke.side_effect = (
        LLMServiceError(
            code="LLM_AUTHENTICATION_FAILED",
            message="Simulated authentication failure.",
            retryable=False,
        )
    )

    with patch.object(
        service,
        "_create_client",
        return_value=authentication_client,
    ):

        auth_failure = service.generate(
            system_prompt="You are an analyst.",
            user_prompt="Analyze the bottleneck.",
        )

    assert not auth_failure["success"]

    assert len(auth_failure["attempts"]) == 1

    assert (
        auth_failure["error"]["code"]
        == "LLM_AUTHENTICATION_FAILED"
    )

    print("PASS - Non-retryable error handling")

    print("\n" + "=" * 70)
    print("ALL 7 LLM SERVICE CHECKS PASSED")
    print("=" * 70)


if __name__ == "__main__":
    main()
