
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import (
    Requisition,
    Position,
    BroadcastSupplier,
    ClientSupplier,
    Bid,
    CandidateReview,
    Interview,
    InterviewFeedback,
    InterviewScheduleHistory
)

from app.services.sla_service import SLAActivity


class RecruitmentRepository:

    def __init__(self, session: Session):

        self.session = session

    def get_active_requisitions(
        self,
        client_id: int,
        as_of: datetime
    ):

        return self.session.scalars(

            select(Requisition).where(

                Requisition.client_id == client_id,

                Requisition.requisition_status.in_(
                    ["OPEN", "ON_HOLD"]
                ),

                Requisition.released_at.is_not(None),

                Requisition.released_at <= as_of

            ).order_by(
                Requisition.requisition_code
            )

        ).all()

    def get_open_positions(self, requisition_id):

        return self.session.scalars(

            select(Position).where(

                Position.requisition_id == requisition_id,

                Position.position_status == "OPEN"
            )

        ).all()

    def get_supplier_broadcasts(self, requisition_id):

        return self.session.execute(

            select(
                BroadcastSupplier,
                ClientSupplier
            )

            .join(
                ClientSupplier,
                ClientSupplier.client_supplier_id
                == BroadcastSupplier.client_supplier_id
            )

            .where(
                BroadcastSupplier.requisition_id
                == requisition_id
            )

        ).all()

    def get_bids(self, requisition_id):

        return self.session.scalars(

            select(Bid).where(
                Bid.requisition_id == requisition_id
            )

        ).all()

    def get_reviews(self, bid_id):

        return self.session.scalars(

            select(CandidateReview).where(
                CandidateReview.bid_id == bid_id
            )

        ).all()

    def get_interviews(self, bid_id):

        return self.session.scalars(

            select(Interview).where(
                Interview.bid_id == bid_id
            ).order_by(
                Interview.interview_round
            )

        ).all()

    def get_feedback(self, interview_id):

        return self.session.scalar(

            select(InterviewFeedback).where(
                InterviewFeedback.interview_id
                == interview_id
            )

        )

    def get_schedule_changes(self, interview_id, as_of):

        return self.session.scalars(

            select(InterviewScheduleHistory).where(

                InterviewScheduleHistory.interview_id
                == interview_id,

                InterviewScheduleHistory.event_type.in_(
                    ["RESCHEDULED", "ALTERNATIVE_PROPOSED"]
                ),

                InterviewScheduleHistory.changed_at <= as_of

            )

        ).all()

    @staticmethod
    def _activity(
        requisition,
        stage_code,
        entity_type,
        entity_id,
        started_at,
        responsible_party=None,
        responsible_user_id=None,
        responsible_supplier_id=None
    ):

        return SLAActivity(

            requisition_id=requisition.requisition_id,

            client_id=requisition.client_id,

            stage_code=stage_code,

            entity_type=entity_type,

            entity_id=entity_id,

            started_at=started_at,

            responsible_party=responsible_party,

            responsible_user_id=responsible_user_id,

            responsible_supplier_id=responsible_supplier_id
        )

    def get_requisition_activities(
        self,
        requisition,
        broadcasts
    ):

        activities = []

        if requisition.assigned_at is None:

            activities.append(

                self._activity(
                    requisition,
                    "REQUISITION_ASSIGNMENT",
                    "REQUISITION",
                    requisition.requisition_id,
                    requisition.released_at,
                    responsible_party="MSP_MANAGER"
                )
            )

            return activities

        successful_delivery = any(

            broadcast.broadcast_at is not None

            for broadcast, association in broadcasts
        )

        if not successful_delivery:

            activities.append(

                self._activity(
                    requisition,
                    "REQUISITION_BROADCAST",
                    "REQUISITION",
                    requisition.requisition_id,
                    requisition.assigned_at,
                    responsible_party="MSP_RECRUITER",
                    responsible_user_id=(
                        requisition.msp_recruiter_id
                    )
                )
            )

        return activities

    def get_supplier_activities(
        self,
        requisition,
        broadcasts,
        bids,
        as_of
    ):

        activities = []

        for broadcast, association in broadcasts:

            if not association.is_active:
                continue

            if broadcast.broadcast_at is None:
                continue

            if broadcast.broadcast_at > as_of:
                continue

            if broadcast.broadcast_status not in {
                "BROADCASTED",
                "ACKNOWLEDGED"
            }:
                continue

            supplier_id = association.supplier_id

            if broadcast.acknowledged_at is None:

                activities.append(

                    self._activity(
                        requisition,
                        "SUPPLIER_ACKNOWLEDGEMENT",
                        "BROADCAST_SUPPLIER",
                        broadcast.broadcast_supplier_id,
                        broadcast.broadcast_at,
                        responsible_party="SUPPLIER",
                        responsible_supplier_id=supplier_id
                    )
                )

            has_submission = any(

                bid.broadcast_supplier_id
                == broadcast.broadcast_supplier_id

                and bid.submitted_at <= as_of

                and bid.bid_status not in {
                    "WITHDRAWN",
                    "CANCELLED"
                }

                for bid in bids
            )

            if not has_submission:

                activities.append(

                    self._activity(
                        requisition,
                        "CANDIDATE_SUBMISSION",
                        "BROADCAST_SUPPLIER",
                        broadcast.broadcast_supplier_id,
                        broadcast.broadcast_at,
                        responsible_party="SUPPLIER",
                        responsible_supplier_id=supplier_id
                    )
                )

        return activities

    def get_review_activities(
        self,
        requisition,
        bid,
        reviews
    ):

        activities = []

        expected_stage = {

            "SUBMITTED": "MSP_SCREENING",

            "HM_REVIEW_PENDING": "HM_REVIEW"

        }.get(bid.bid_status)

        if expected_stage is None:
            return activities

        for review in reviews:

            if review.review_status != "PENDING":
                continue

            if review.review_stage != expected_stage:
                continue

            responsible_party = (

                "MSP_RECRUITER"

                if review.review_stage == "MSP_SCREENING"

                else "HIRING_MANAGER"
            )

            activities.append(

                self._activity(
                    requisition,
                    review.review_stage,
                    "CANDIDATE_REVIEW",
                    review.candidate_review_id,
                    review.assigned_at,
                    responsible_party=responsible_party,
                    responsible_user_id=review.reviewer_id
                )
            )

        return activities

    def get_review_activities(
        self,
        requisition,
        bid,
        reviews
    ):

        activities = []

        expected_stage = {

            "SUBMITTED": "MSP_SCREENING",

            "HM_REVIEW_PENDING": "HM_REVIEW"

        }.get(bid.bid_status)

        if expected_stage is None:
            return activities

        for review in reviews:

            if review.review_status != "PENDING":
                continue

            if review.review_stage != expected_stage:
                continue

            responsible_party = (

                "MSP_RECRUITER"

                if review.review_stage == "MSP_SCREENING"

                else "HIRING_MANAGER"
            )

            activities.append(

                self._activity(
                    requisition,
                    review.review_stage,
                    "CANDIDATE_REVIEW",
                    review.candidate_review_id,
                    review.assigned_at,
                    responsible_party=responsible_party,
                    responsible_user_id=review.reviewer_id
                )
            )

        return activities

    def get_interview_initiation_activity(
        self,
        requisition,
        bid,
        reviews,
        interviews
    ):

        if bid.bid_status != "INTERVIEW_PENDING":
            return None

        started_at = None

        if not interviews:

            for review in reviews:

                if (

                    review.review_stage == "HM_REVIEW"

                    and review.review_status == "APPROVED"

                ):

                    started_at = review.reviewed_at
                    break

        else:

            latest_interview = interviews[-1]

            if latest_interview.interview_status == "COMPLETED":

                feedback = self.get_feedback(
                    latest_interview.interview_id
                )

                if (
                    feedback is not None
                    and feedback.decision == "NEXT_ROUND"
                ):

                    started_at = feedback.feedback_at

        if started_at is None:
            return None

        return self._activity(

            requisition,
            "INTERVIEW_INITIATION",
            "BID",
            bid.bid_id,
            started_at,
            responsible_party="HIRING_MANAGER",
            responsible_user_id=(
                requisition.hiring_manager_id
            )
        )

    def get_interview_activities(
        self,
        requisition,
        bid,
        interviews,
        supplier_id
    ):

        activities = []

        if bid.bid_status != "INTERVIEW_IN_PROGRESS":
            return activities

        for interview in interviews:

            status = interview.interview_status

            if status == "PENDING_SUPPLIER_CONFIRMATION":

                activities.append(

                    self._activity(
                        requisition,
                        "INTERVIEW_CONFIRMATION",
                        "INTERVIEW",
                        interview.interview_id,
                        interview.proposed_at,
                        responsible_party="SUPPLIER",
                        responsible_supplier_id=supplier_id
                    )
                )

            elif status == "PENDING_HM_CONFIRMATION":

                activities.append(

                    self._activity(
                        requisition,
                        "INTERVIEW_CONFIRMATION",
                        "INTERVIEW",
                        interview.interview_id,
                        interview.proposed_at,
                        responsible_party="HIRING_MANAGER",
                        responsible_user_id=(
                            interview.hiring_manager_id
                        )
                    )
                )

            elif status == "PENDING_FEEDBACK":

                if interview.conducted_at is None:
                    raise ValueError(
                        "Pending feedback interview "
                        "has no conducted_at timestamp."
                    )

                if self.get_feedback(
                    interview.interview_id
                ) is not None:

                    raise ValueError(
                        "Interview feedback exists but "
                        "interview status is pending."
                    )

                activities.append(

                    self._activity(
                        requisition,
                        "INTERVIEW_FEEDBACK",
                        "INTERVIEW",
                        interview.interview_id,
                        interview.conducted_at,
                        responsible_party="HIRING_MANAGER",
                        responsible_user_id=(
                            interview.hiring_manager_id
                        )
                    )
                )

        return activities

    def get_pending_activities(
        self,
        requisition,
        as_of
    ):

        activities = []

        positions = self.get_open_positions(
            requisition.requisition_id
        )

        broadcasts = self.get_supplier_broadcasts(
            requisition.requisition_id
        )

        bids = self.get_bids(
            requisition.requisition_id
        )

        open_position_ids = {
            position.position_id
            for position in positions
        }

        supplier_map = {

            broadcast.broadcast_supplier_id:
            association.supplier_id

            for broadcast, association in broadcasts
        }

        if positions:

            activities.extend(

                self.get_requisition_activities(
                    requisition,
                    broadcasts
                )
            )

            activities.extend(

                self.get_supplier_activities(
                    requisition,
                    broadcasts,
                    bids,
                    as_of
                )
            )

        for bid in bids:

            if bid.submitted_at > as_of:
                continue

            if bid.position_id not in open_position_ids:
                continue

            if bid.bid_status in {

                "WITHDRAWN",
                "CANCELLED",
                "MSP_REJECTED",
                "HM_REJECTED",
                "NOT_SELECTED",
                "SELECTED"
            }:
                continue

            reviews = self.get_reviews(
                bid.bid_id
            )

            interviews = self.get_interviews(
                bid.bid_id
            )

            activities.extend(

                self.get_review_activities(
                    requisition,
                    bid,
                    reviews
                )
            )

            initiation = (
                self.get_interview_initiation_activity(
                    requisition,
                    bid,
                    reviews,
                    interviews
                )
            )

            if initiation is not None:
                activities.append(initiation)

            activities.extend(

                self.get_interview_activities(
                    requisition,
                    bid,
                    interviews,
                    supplier_map.get(
                        bid.broadcast_supplier_id
                    )
                )
            )

        return [

            activity

            for activity in activities

            if activity.started_at <= as_of
        ]
