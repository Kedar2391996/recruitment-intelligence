
import json

from app.tools.workforce_tools import (
    get_recruiter_workload,
    get_eligible_recruiters,
    get_authorized_approvers,
    get_interview_history,
)

from app.tools.supplier_tools import (
    get_supplier_performance,
)


def print_result(title, result):

    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)
    print(json.dumps(result, indent=4))


def main():

    workload = get_recruiter_workload(2, 4)

    print_result(
        "TEST 1 - RECRUITER WORKLOAD",
        workload,
    )

    assert workload["pending_msp_screenings"] == 3

    recruiters = get_eligible_recruiters(2)

    print_result(
        "TEST 2 - ELIGIBLE RECRUITERS",
        recruiters,
    )

    recruiter_ids = {
        user["user_id"]
        for user in recruiters["eligible_recruiters"]
    }

    assert recruiter_ids == {1, 3, 4}

    approvers = get_authorized_approvers(2)

    print_result(
        "TEST 3 - AUTHORIZED APPROVERS",
        approvers,
    )

    assert approvers["authorized_approver_count"] == 1
    assert approvers["authorized_approvers"][0][
        "user_id"
    ] == 1

    performance = get_supplier_performance(2, 5)

    print_result(
        "TEST 4 - SUPPLIER PERFORMANCE",
        performance,
    )

    assert performance["supplier_id"] == 5
    assert performance["client_id"] == 2

    rate = performance[
        "screening_approval_rate_percentage"
    ]

    assert rate is None or 0 <= rate <= 100

    interviews = get_interview_history(
        1,
        "REQ0010",
    )

    print_result(
        "TEST 5 - INTERVIEW HISTORY",
        interviews,
    )

    assert interviews["interview_count"] >= 1

    assert any(
        interview["interview_status"]
        == "PENDING_HM_CONFIRMATION"
        for interview in interviews["interviews"]
    )

    try:
        get_recruiter_workload(2, 5)

    except ValueError:
        print(
            "\nTEST 6 - INELIGIBLE RECRUITER: PASSED"
        )

    else:
        raise AssertionError(
            "Ineligible recruiter was accepted."
        )

    try:
        get_supplier_performance(2, 1)

    except ValueError:
        print(
            "\nTEST 7 - INELIGIBLE SUPPLIER: PASSED"
        )

    else:
        raise AssertionError(
            "Ineligible supplier was accepted."
        )

    print("\n" + "=" * 80)
    print("ALL 7 WORKFORCE TOOL TESTS PASSED")
    print("=" * 80)


if __name__ == "__main__":
    main()
