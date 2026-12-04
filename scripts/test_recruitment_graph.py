
from app.workflows.recruitment_graph import (
    recruitment_graph,
)


def main():

    print("=" * 70)
    print("LANGGRAPH FOUNDATION TESTING")
    print("=" * 70)

    # Scenario 1: Requisition with bottlenecks

    result = recruitment_graph.invoke({
        "client_id": 2,
        "requisition_code": "REQ0004",
        "trigger_type": "MANUAL",
    })

    assert result["workflow_id"]

    print("PASS - Workflow initialization")

    assert result["requisition_details"]
    assert "candidate_pipeline" in result

    print("PASS - Recruitment tools integration")

    assert result["bottleneck_count"] > 0

    print("PASS - Bottleneck detection")

    assert (
        result["workflow_status"]
        == "INVESTIGATION_REQUIRED"
    )

    print("PASS - Investigation routing")

    print("\nWorkflow ID:", result["workflow_id"])
    print("Requisition:", result["requisition_code"])
    print("Bottlenecks:", result["bottleneck_count"])
    print("Status:", result["workflow_status"])

    print("\nDetected bottlenecks:")

    for item in result["bottlenecks"]:

        print(
            f"  {item['bottleneck_type']} "
            f"| {item['severity']}"
        )

    assert result["completed_at"]

    print("\nPASS - Workflow finalization")

    print("\nAudit trail:")

    for event in result["audit_trail"]:

        print(
            f"  {event['stage']}: "
            f"{event['message']}"
        )

    # Scenario 2: Requisition on hold

    on_hold = recruitment_graph.invoke({
        "client_id": 2,
        "requisition_code": "REQ0006",
        "trigger_type": "MANUAL",
    })

    assert (
        on_hold["workflow_status"]
        == "NO_ACTION_REQUIRED"
    ), on_hold

    assert on_hold["bottleneck_count"] == 0

    print("\nPASS - No-action routing")

    # Scenario 3: Cross-client requisition access

    invalid = recruitment_graph.invoke({
        "client_id": 1,
        "requisition_code": "REQ0004",
        "trigger_type": "MANUAL",
    })

    assert invalid["workflow_status"] == "FAILED"
    assert invalid["errors"]

    print("PASS - Cross-client failure handling")

    print("\n" + "=" * 70)
    print("ALL 7 LANGGRAPH FOUNDATION CHECKS PASSED")
    print("=" * 70)

    print("\nGraph structure:\n")

    print(
        recruitment_graph.get_graph().draw_mermaid()
    )


if __name__ == "__main__":
    main()
