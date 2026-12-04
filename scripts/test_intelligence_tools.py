
import json

from app.tools.recruitment_tools import (
    get_requisition_details,
    get_candidate_pipeline,
    get_requisition_bottlenecks,
)

from app.tools.supplier_tools import (
    get_eligible_suppliers,
)

from app.services.intelligence_service import (
    RequisitionNotFoundError,
)


def print_result(title, result):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)

    print(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False,
        )
    )


def main():

    # Scenario 1: Requisition details

    details = get_requisition_details(
        2,
        "REQ0004",
    )

    print_result(
        "TEST 1 - REQUISITION DETAILS",
        details,
    )

    assert details["job_title"] == "Python Developer"
    assert details["positions"]["open"] == 4

    # Scenario 2: Additional eligible supplier

    suppliers = get_eligible_suppliers(
        2,
        "REQ0004",
    )

    print_result(
        "TEST 2 - ELIGIBLE SUPPLIERS",
        suppliers,
    )

    assert suppliers["eligible_supplier_count"] == 1

    assert (
        suppliers["eligible_suppliers"][0]["supplier_code"]
        == "SUP005"
    )

    # Scenario 3: No additional suppliers

    no_suppliers = get_eligible_suppliers(
        2,
        "REQ0005",
    )

    print_result(
        "TEST 3 - NO ADDITIONAL SUPPLIERS",
        no_suppliers,
    )

    assert no_suppliers["eligible_supplier_count"] == 0

    # Scenario 4: Requisition on hold

    on_hold = get_eligible_suppliers(
        2,
        "REQ0006",
    )

    print_result(
        "TEST 4 - REQUISITION ON HOLD",
        on_hold,
    )

    assert on_hold["eligible_supplier_count"] == 0
    assert "not open" in on_hold["message"]

    # Scenario 5: Candidate pipeline

    pipeline = get_candidate_pipeline(
        2,
        "REQ0005",
    )

    print_result(
        "TEST 5 - CANDIDATE PIPELINE",
        pipeline,
    )

    assert pipeline["pending_msp_screening"] == 3

    # Scenario 6: Bottleneck retrieval

    bottlenecks = get_requisition_bottlenecks(
        2,
        "REQ0004",
    )

    print_result(
        "TEST 6 - REQUISITION BOTTLENECKS",
        bottlenecks,
    )

    assert bottlenecks["bottleneck_count"] == 3

    # Scenario 7: Cross-client filtering

    try:
        get_requisition_details(
            1,
            "REQ0004",
        )

    except RequisitionNotFoundError:
        print(
            "\nTEST 7 - CROSS-CLIENT FILTERING: PASSED"
        )

    else:
        raise AssertionError(
            "Cross-client requisition lookup was allowed."
        )

    print("\n" + "=" * 80)
    print("ALL 7 INTELLIGENCE TOOL TESTS PASSED")
    print("=" * 80)


if __name__ == "__main__":
    main()
