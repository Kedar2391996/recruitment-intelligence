
import os

import httpx
from dotenv import load_dotenv


load_dotenv()

MODELS = [
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free",
    "nvidia/nemotron-3.5-lightning:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "baidu/ernie-5.5-flash-preview:free",
]


def main():

    api_key = os.environ["OPENROUTER_API_KEY"]

    base_url = os.environ[
        "OPENROUTER_BASE_URL"
    ].rstrip("/")

    url = f"{base_url}/chat/completions"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    successful_models = []
    failed_models = []

    print("=" * 70)
    print("OPENROUTER FREE LLM MODEL TESTING")
    print("=" * 70)

    with httpx.Client(
        timeout=60,
        headers=headers,
    ) as client:

        for model in MODELS:

            print("\n" + "-" * 70)
            print(f"Testing: {model}", flush=True)

            try:

                response = client.post(
                    url,
                    json={
                        "model": model,
                        "messages": [
                            {
                                "role": "user",
                                "content": "Reply with OK",
                            }
                        ],
                        "max_tokens": 256,
                        "temperature": 0.1,
                    },
                )

                print(
                    f"HTTP Status: {response.status_code}"
                )

                if response.status_code == 200:

                    data = response.json()

                    content = data["choices"][0][
                        "message"
                    ].get("content")

                    print(f"Response: {content}")

                    if content and content.strip():

                        successful_models.append(model)
                        print("PASS - Inference successful")

                    else:

                        failed_models.append(model)
                        print("FAIL - Empty response")

                else:

                    failed_models.append(model)

                    print("FAIL - Provider returned error")
                    print(response.text)

            except httpx.TimeoutException:

                failed_models.append(model)
                print("FAIL - Request timed out")

            except httpx.RequestError as error:

                failed_models.append(model)
                print(f"FAIL - Connection error: {error}")

            except (ValueError, KeyError, IndexError, TypeError) as error:

                failed_models.append(model)
                print(f"FAIL - Invalid response: {error}")

    print("\n" + "=" * 70)
    print("MODEL AVAILABILITY SUMMARY")
    print("=" * 70)

    print("\nSuccessful models:")

    for model in successful_models:
        print(f"  PASS - {model}")

    print("\nFailed models:")

    for model in failed_models:
        print(f"  FAIL - {model}")

    print(f"\nTotal tested: {len(MODELS)}")
    print(f"Successful: {len(successful_models)}")
    print(f"Failed: {len(failed_models)}")


if __name__ == "__main__":
    main()
