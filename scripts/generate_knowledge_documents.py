
import json

from pathlib import Path
from datetime import date

from sqlalchemy import select

from app.database.connection import SessionLocal
from app.database.models import (
    Client,
    SLAPolicy,
    ClientWorkingHours,
)


ROOT_DIR = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = ROOT_DIR / "knowledge_base"

VERSION = "1.0"
EFFECTIVE_FROM = date(2026, 11, 1)

CLIENT_CODES = ["CL001", "CL002", "CL003"]

DAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


def build_sla_policy(client, policies, working_hours):

    calendar_lines = []

    for row in working_hours:
        day = DAYS[row.day_of_week]

        if row.is_working_day:
            calendar_lines.append(
                f"- {day}: {row.start_time:%H:%M}"
                f" to {row.end_time:%H:%M}"
            )
        else:
            calendar_lines.append(
                f"- {day}: Non-working day"
            )

    sla_lines = []

    for policy in policies:
        sla_lines.append(
            f"### {policy.stage_code}\n"
            f"- Policy: {policy.policy_name}\n"
            f"- SLA duration: {policy.sla_minutes} business minutes\n"
            f"- Warning threshold: {policy.warning_minutes} "
            f"remaining business minutes\n"
            f"- Responsible party: {policy.responsible_party}\n"
            f"- Pause on requisition hold: {policy.pause_on_hold}\n"
        )

    calendar_text = "\n".join(calendar_lines)
    sla_text = "\n".join(sla_lines)

    return f"""
## 1. Purpose

This policy defines recruitment service level
obligations for {client.client_name}.

## 2. Business calendar

Timezone: {client.timezone}

{calendar_text}

Client holidays are excluded from SLA calculations.

## 3. Recruitment SLA obligations

{sla_text}

## 4. Proactive monitoring

The recruitment intelligence platform should
identify activities approaching their SLA deadline
and notify the responsible party.

## 5. Reactive monitoring

Breached activities must be investigated to
identify the responsible party, affected
requisitions and operational impact.

## 6. Escalation

Escalation recommendations must consider
overdue duration, recruitment priority,
affected positions and available alternatives.

## 7. Source of truth

The active SLA configuration in the recruitment
database is authoritative for SLA calculations.

This document provides procedural guidance.
"""


def build_supplier_distribution_sop(client):

    return f"""
## 1. Purpose

Define supplier distribution procedures for
{client.client_name}.

## 2. Initial supplier distribution

The MSP recruiter selects suppliers based on
requisition specialization and relevant experience.

Suppliers must have an active client association,
an active supplier record and the required
workforce specialization.

## 3. Supplier acknowledgement

Suppliers should acknowledge or decline
requisitions within the applicable client SLA.

A declined requisition requires a reason.

## 4. Candidate submission

Suppliers submit candidates against available
positions. Candidate suitability must be
evaluated independently of submission volume.

## 5. Additional supplier distribution

Additional suppliers may be considered when
existing suppliers breach candidate submission
SLAs and open positions remain without
sufficient suitable candidates.

Before recommending additional distribution,
the platform must investigate pending MSP
screening and hiring manager reviews.

Additional distribution must not be used as
the default response to an internal screening
or hiring manager bottleneck.

## 6. Supplier eligibility

Additional suppliers must:

- Have an active client association.
- Have the required specialization.
- Be active and eligible.
- Not have previously received the requisition.

External supplier availability and estimated
submission time should be considered when
available.

External availability is indicative and does
not guarantee candidate submission.

## 7. Approval requirements

AI-recommended supplier distribution requires
approval from an authorized MSP Operations Manager.

The platform must revalidate supplier eligibility
and requisition status before execution.

## 8. Existing supplier participation

Previously distributed suppliers may continue
submitting candidates while eligible positions
remain open.

Additional distribution does not automatically
withdraw existing suppliers.

## 9. Delivery failure

Failed supplier broadcasts must be investigated.
Retrying a failed delivery is distinct from
broadcasting to an additional supplier.
"""


def build_screening_sop(client):

    return f"""
## 1. Purpose

Define candidate screening responsibilities for
{client.client_name}.

## 2. MSP screening

The MSP recruiter evaluates candidate
qualifications, required skills, relevant
experience and requisition requirements.

Suitable candidates are forwarded to the
hiring manager for further review.

Unsuitable candidates are rejected with
documented reasons.

## 3. Hiring manager review

The hiring manager reviews candidates forwarded
by the MSP recruiter.

Approved candidates progress to interview
initiation. Rejected candidates require
documented reasons.

## 4. Screening bottlenecks

Pending MSP screening must be investigated
before recommending additional supplier
distribution.

Hiring manager review delays must be attributed
to the responsible hiring manager.

## 5. Workload redistribution

The platform may recommend redistributing
pending MSP screening activities when
recruiter workload contributes to delays.

Alternative recruiters must be active,
authorized and assigned to the same client.

Workload counts are supporting evidence and
do not independently establish recruiter capacity.

AI-recommended reassignment requires authorized
MSP Operations Manager approval.

## 6. Candidate suitability

Candidate submission counts alone must not
be treated as successful position fulfillment.

Candidate evaluation must be based on
job-related qualifications and requirements.
"""


def build_interview_sop(client):

    return f"""
## 1. Purpose

Define interview management procedures for
{client.client_name}.

## 2. Interview initiation

The hiring manager initiates an interview
after approving a candidate.

The proposed interview date and time are
communicated to the responsible supplier.

## 3. Supplier confirmation

The supplier checks candidate availability
and confirms the proposed interview schedule.

## 4. Alternative schedule

If the candidate is unavailable, the supplier
proposes an alternative date and time.

The hiring manager becomes responsible for
confirming or counterproposing the schedule.

## 5. Dynamic responsibility

Interview confirmation responsibility depends
on which party must respond to the latest
schedule proposal.

The platform must not attribute a delay to
the supplier when hiring manager confirmation
is pending.

## 6. Repeated rescheduling

Repeated schedule changes must be investigated
using interview schedule history and recorded
rescheduling reasons.

The platform should recommend coordination
between the hiring manager and supplier.

## 7. Interview feedback

The hiring manager records interview feedback
within the applicable client SLA.

Feedback may indicate selection, rejection
or progression to another interview round.

## 8. Recruitment scope

The recruitment intelligence platform monitors
the process through interview completion and
hiring manager feedback.

Offers, work orders and onboarding are outside
the current platform scope.
"""


def build_corrective_action_policy(client):

    return f"""
## 1. Purpose

Define AI-assisted corrective action governance
for {client.client_name}.

## 2. Monitoring approach

The platform supports proactive SLA monitoring
and reactive bottleneck detection.

## 3. Evidence-based recommendations

Every corrective action recommendation should
include the detected bottleneck, supporting
operational evidence, applicable policy,
proposed action and expected business impact.

## 4. Corrective action categories

The platform may recommend:

- Additional supplier distribution.
- MSP recruiter workload redistribution.
- Supplier follow-up.
- Hiring manager follow-up.
- Interview scheduling coordination.
- Interview feedback reminders.
- Investigation of failed broadcast delivery.

## 5. Human approval

AI-recommended corrective actions must not
be executed without approval from an
authorized MSP Operations Manager.

The approver must have an active role and
an active assignment to the affected client.

## 6. Client isolation

Operational data and policy evidence must
be restricted to the relevant client.

The AI platform must not use another client's
policies to authorize corrective actions.

## 7. Execution validation

Before execution, the platform must revalidate
the recommendation status, approval, current
requisition status and action eligibility.

Duplicate action execution must be prevented.

## 8. Audit and traceability

The platform should record recommendation
evidence, policy references, approval decisions,
execution outcomes and subsequent monitoring.

## 9. Missing or conflicting evidence

If policy evidence is unavailable or conflicts
with authoritative business configuration,
the platform must not invent authorization.

The recommendation should be flagged for
human investigation.
"""


def write_document(
    client,
    document_code,
    document_type,
    title,
    body,
):

    client_dir = KNOWLEDGE_DIR / client.client_code
    client_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{document_code}_v{VERSION}.md"
    path = client_dir / filename

    content = (
        f"# {title}\n\n"
        f"Client: {client.client_name}\n\n"
        f"Version: {VERSION}\n\n"
        f"Effective from: {EFFECTIVE_FROM}\n\n"
        "Classification: Synthetic hackathon policy\n\n"
        f"{body.strip()}\n"
    )

    path.write_text(content, encoding="utf-8")

    print(f"CREATED - {client.client_code}/{filename}")

    return {
        "client_code": client.client_code,
        "document_code": document_code,
        "document_type": document_type,
        "document_title": title,
        "version": VERSION,
        "effective_from": EFFECTIVE_FROM.isoformat(),
        "effective_to": None,
        "source_filename": filename,
        "relative_path": (
            f"{client.client_code}/{filename}"
        ),
    }


def main():

    manifest = []

    with SessionLocal() as session:

        clients = session.scalars(
            select(Client)
            .where(
                Client.client_code.in_(CLIENT_CODES),
                Client.is_active.is_(True),
            )
            .order_by(Client.client_code)
        ).all()

        if len(clients) != len(CLIENT_CODES):
            raise RuntimeError(
                "Expected three active synthetic clients."
            )

        for client in clients:

            policies = session.scalars(
                select(SLAPolicy)
                .where(
                    SLAPolicy.client_id == client.client_id,
                    SLAPolicy.is_active.is_(True),
                )
                .order_by(SLAPolicy.stage_code)
            ).all()

            working_hours = session.scalars(
                select(ClientWorkingHours)
                .where(
                    ClientWorkingHours.client_id
                    == client.client_id
                )
                .order_by(ClientWorkingHours.day_of_week)
            ).all()

            if len(policies) != 9:
                raise RuntimeError(
                    f"{client.client_code}: "
                    "Expected nine active SLA policies."
                )

            if len(working_hours) != 7:
                raise RuntimeError(
                    f"{client.client_code}: "
                    "Incomplete working calendar."
                )

            documents = [
                (
                    "SLA001",
                    "SLA_POLICY",
                    "Recruitment SLA Policy",
                    build_sla_policy(
                        client, policies, working_hours
                    ),
                ),
                (
                    "SUP001",
                    "SUPPLIER_DISTRIBUTION_SOP",
                    "Supplier Distribution SOP",
                    build_supplier_distribution_sop(client),
                ),
                (
                    "SCR001",
                    "RECRUITMENT_SCREENING_SOP",
                    "Recruitment Screening SOP",
                    build_screening_sop(client),
                ),
                (
                    "INT001",
                    "INTERVIEW_MANAGEMENT_SOP",
                    "Interview Management SOP",
                    build_interview_sop(client),
                ),
                (
                    "CAP001",
                    "CORRECTIVE_ACTION_POLICY",
                    "Corrective Action Policy",
                    build_corrective_action_policy(client),
                ),
            ]

            for document in documents:
                manifest.append(
                    write_document(client, *document)
                )

    manifest_path = KNOWLEDGE_DIR / "manifest.json"

    manifest_path.write_text(
        json.dumps(manifest, indent=4),
        encoding="utf-8",
    )

    print("\n" + "=" * 70)
    print(f"TOTAL CLIENTS: {len(CLIENT_CODES)}")
    print(f"TOTAL DOCUMENTS GENERATED: {len(manifest)}")
    print(f"MANIFEST: {manifest_path}")
    print("=" * 70)


if __name__ == "__main__":
    main()
