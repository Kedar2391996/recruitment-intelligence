
import json

import httpx

from app.integrations.vms.client import VMSClient

from app.tools.vms_tools import (
    get_external_supplier_availability,
)


def main():

    base = "http://127.0.0.1:8000/api/v1/clients"

    endpoints = [
        "/2/requisitions/REQ0004",
        "/2/requisitions/REQ0004/suppliers",
        "/2/requisitions/REQ0005/pipeline",
        "/2/requisitions/REQ0004/bottlenecks",
        "/1/requisitions/REQ0010/interviews",
        "/2/recruiters",
        "/2/recruiters/4/workload",
        "/2/suppliers/5/performance",
        "/2/approvers",
    ]

    with httpx.Client(timeout=15) as client:

        for endpoint in endpoints:

            response = client.get(base + endpoint)

            assert response.status_code == 200, (
                endpoint,
                response.text,
            )

            print(f"PASS - REST endpoint: {endpoint}")

        response = client.get(
            base + "/1/requisitions/REQ0004"
        )

        assert response.status_code == 404

        print("PASS - Cross-client filtering")

        response = client.get(
            base + "/0/requisitions/REQ0004"
        )

        assert response.status_code == 422

        print("PASS - Invalid client ID")

    result = get_external_supplier_availability(
        2,
        "SUP005",
        "IT",
    )

    assert result["success"] is True
    assert result["data"]["available_candidates"] == 6

    print("\nPASS - External VMS tool")

    print(json.dumps(result, indent=4))

    vms = VMSClient()

    result = vms.get_supplier_availability(
        "SUP999",
        "IT",
    )

    assert result["error"]["code"] == "DATA_NOT_FOUND"

    print("PASS - Missing external data")

    result = vms.get_supplier_availability(
        "SUP005",
        "IT",
        simulate_failure=True,
    )

    assert result["error"]["code"] == "VMS_HTTP_503"
    assert result["error"]["retryable"] is True

    print("PASS - External service failure")

    result = VMSClient(
        timeout=0.5,
    ).get_supplier_availability(
        "SUP005",
        "IT",
        delay_seconds=2,
    )

    assert result["error"]["code"] == "VMS_TIMEOUT"

    print("PASS - External API timeout")

    result = get_external_supplier_availability(
        1,
        "SUP005",
        "IT",
    )

    assert (
        result["error"]["code"]
        == "SUPPLIER_NOT_ELIGIBLE"
    )

    print("PASS - Ineligible external supplier")

    print("\n" + "=" * 80)
    print("ALL 16 API INTEGRATION CHECKS PASSED")
    print("=" * 80)


if __name__ == "__main__":
    main()
