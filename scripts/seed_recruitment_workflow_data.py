"""Synthetic demo seed. Run from repository root with uv run python -m scripts.seed_recruitment_workflow_data."""
from datetime import datetime, timedelta, time
from decimal import Decimal
from zoneinfo import ZoneInfo
from sqlalchemy import select, func
from app.database.connection import SessionLocal
from app.database.models import (
    Client, Supplier, ClientSupplier, User, Requisition, Position, BroadcastSupplier,
    Candidate, Bid, CandidateReview, Interview, InterviewScheduleHistory,
    InterviewFeedback, ClientWorkingHours, ClientHoliday, SLAPolicy,
)

IST = ZoneInfo('Asia/Kolkata')
H = timedelta(hours=1)
D = timedelta(days=1)
MODELS = (ClientWorkingHours, ClientHoliday, SLAPolicy, Candidate, Bid,
          CandidateReview, Interview, InterviewScheduleHistory, InterviewFeedback)
STAGES = [
    ('REQUISITION_ASSIGNMENT', 'MSP_MANAGER', 2, 1),
    ('REQUISITION_BROADCAST', 'MSP_RECRUITER', 4, 2),
    ('SUPPLIER_ACKNOWLEDGEMENT', 'SUPPLIER', 4, 2),
    ('CANDIDATE_SUBMISSION', 'SUPPLIER', 24, 16),
    ('MSP_SCREENING', 'MSP_RECRUITER', 8, 4),
    ('HM_REVIEW', 'HIRING_MANAGER', 16, 8),
    ('INTERVIEW_INITIATION', 'HIRING_MANAGER', 8, 4),
    ('INTERVIEW_CONFIRMATION', 'DYNAMIC', 8, 4),
    ('INTERVIEW_FEEDBACK', 'HIRING_MANAGER', 8, 4),
]
# requisition, supplier, position ordinal, desired workflow, experience
CASES = [
    (1, 1, 1, 'SELECTED', '5.0'),
    (1, 3, 2, 'NEXT_ROUND', '6.0'),
    (3, 3, 1, 'MSP_REJECTED', '1.0'),
    (5, 2, 1, 'SUBMITTED', '5.0'),
    (5, 4, 2, 'SUBMITTED', '4.0'),
    (5, 5, 3, 'SUBMITTED', '6.0'),
    (7, 3, 1, 'HM_REVIEW_PENDING', '5.0'),
    (7, 5, 2, 'HM_REVIEW_PENDING', '6.0'),
    (8, 1, 1, 'INTERVIEW_PENDING', '5.0'),
    (8, 3, 2, 'HM_REJECTED', '4.0'),
    (9, 1, 1, 'SUPPLIER_CONFIRM', '5.0'),
    (9, 3, 2, 'AT_RISK', '6.0'),
    (10, 1, 1, 'HM_CONFIRM', '6.0'),
    (10, 3, 2, 'NOT_SELECTED', '5.0'),
    (11, 4, 1, 'FEEDBACK', '5.0'),
]
EXPECTED = dict(zip(MODELS, (21, 3, 27, 15, 15, 26, 8, 19, 3)))
# Actual counts are calculated from the case definitions below.
EXPECTED[CandidateReview] = sum(1 if c[3] in ('SUBMITTED','MSP_REJECTED') else 2 for c in CASES)
EXPECTED[Interview] = 8  # includes second round for NEXT_ROUND
EXPECTED[InterviewScheduleHistory] = 0  # derived in main from scenario plan


def one(s, model, **filters):
    return s.execute(select(model).filter_by(**filters)).scalar_one()


def add(s, model, **fields):
    obj = model(**fields)
    s.add(obj)
    s.flush()
    return obj


def counts(s):
    return {m: s.scalar(select(func.count()).select_from(m)) for m in MODELS}


def seed_calendar(s, clients, anchor):
    for code, client in clients.items():
        start = 8 if code == 'CL003' else 9
        days = 5 if code == 'CL002' else 6
        for day in range(7):
            working = day < days
            add(s, ClientWorkingHours, client_id=client.client_id, day_of_week=day,
                is_working_day=working, start_time=time(start) if working else None,
                end_time=time(start+9) if working else None)
        # Synthetic holiday within the historical demo period.
        holiday = anchor.astimezone(IST).date() + timedelta(days=2)
        add(s, ClientHoliday, client_id=client.client_id, holiday_date=holiday,
            holiday_name='Demo company holiday', holiday_type='COMPANY', is_active=True)
        for stage, party, standard, digital in STAGES:
            minutes = 60 * (digital if code == 'CL002' else standard)
            add(s, SLAPolicy, client_id=client.client_id, stage_code=stage,
                policy_name=stage.replace('_',' ').title(), responsible_party=party,
                sla_minutes=minutes, warning_minutes=max(15, minutes//4),
                pause_on_hold=True, is_active=True)


def review(s, bid, stage, reviewer, assigned, status, reason=None):
    return add(s, CandidateReview, bid_id=bid.bid_id, review_stage=stage,
               reviewer_id=reviewer, assigned_at=assigned, review_status=status,
               reviewed_at=assigned+H if status != 'PENDING' else None,
               rejection_reason=reason)


def interview(s, bid, hm, supplier_user, start, outcome, round_no, now):
    # All event timestamps are explicit; history is written in chronological order.
    if outcome == 'AT_RISK':
        # CL003: 8-hour SLA, 2-hour warning. Pick a recent working day at 08:00.
        day = now.astimezone(IST).date()
        while day.weekday() == 6 or datetime.combine(day,time(15),IST) > now:
            day -= D
        start = datetime.combine(day,time(8),IST)
    scheduled = start + 2*D
    events = []
    def event(kind, at, actor, status, slot, reason=None):
        events.append((kind, at, actor, status, slot, reason))
    event('INITIATED', start, hm, 'PENDING_SUPPLIER_CONFIRMATION', scheduled)
    if outcome == 'HM_CONFIRM':
        event('ALTERNATIVE_PROPOSED', start+H, supplier_user, 'PENDING_HM_CONFIRMATION', scheduled+D, 'Candidate unavailable')
        event('ALTERNATIVE_PROPOSED', start+2*H, hm, 'PENDING_SUPPLIER_CONFIRMATION', scheduled+2*D, 'Panel unavailable')
        event('ALTERNATIVE_PROPOSED', start+3*H, supplier_user, 'PENDING_HM_CONFIRMATION', scheduled+3*D, 'Candidate requested another slot')
    elif outcome not in ('SUPPLIER_CONFIRM','AT_RISK'):
        event('CONFIRMED', start+H, supplier_user, 'CONFIRMED', scheduled)
        event('CONDUCTED', scheduled+H, hm, 'PENDING_FEEDBACK', scheduled)
    kind, changed, actor, status, slot, reason = events[-1]
    proposals = [e for e in events if e[0] in ('INITIATED','ALTERNATIVE_PROPOSED')]
    proposal = proposals[-1]
    confirmed = next((e for e in events if e[0]=='CONFIRMED'), None)
    conducted = next((e for e in events if e[0]=='CONDUCTED'), None)
    feedback = outcome in ('SELECTED','NOT_SELECTED','NEXT_ROUND')
    if changed > now or (feedback and changed+H > now):
        raise ValueError('Existing requisition timeline is too recent for demo interview')
    obj = add(s, Interview, interview_code=f'INT{bid.bid_number[3:]}R{round_no}',
              bid_id=bid.bid_id, interview_round=round_no, interview_type='TECHNICAL',
              interview_mode='VIDEO', hiring_manager_id=hm, initiated_by=hm,
              initiated_at=start, scheduled_start_at=slot, scheduled_end_at=slot+H,
              proposed_by=proposal[2], proposed_at=proposal[1],
              confirmed_at=confirmed[1] if confirmed else None,
              confirmed_by=confirmed[2] if confirmed else None,
              conducted_at=conducted[1] if conducted else None,
              interview_status='COMPLETED' if feedback else status)
    previous = None
    for kind, at, actor, status, slot, reason in events:
        add(s, InterviewScheduleHistory, interview_id=obj.interview_id, event_type=kind,
            previous_start_at=previous[4] if previous else None,
            previous_end_at=previous[4]+H if previous else None,
            new_start_at=slot, new_end_at=slot+H,
            previous_status=previous[3] if previous else None, new_status=status,
            changed_by=actor, changed_at=at, change_reason=reason)
        previous = (kind,at,actor,status,slot,reason)
    if feedback:
        add(s, InterviewFeedback, interview_id=obj.interview_id, feedback_by=hm,
            feedback_at=conducted[1]+H, overall_rating=2 if outcome=='NOT_SELECTED' else 4,
            technical_rating=2 if outcome=='NOT_SELECTED' else 4,
            communication_rating=4, decision=outcome, feedback_comments='Synthetic interview evaluation',
            rejection_reason='Technical assessment below requirement' if outcome=='NOT_SELECTED' else None)
    return obj


def seed_workflow(s, now):
    for i, (rnum, snum, pnum, outcome, exp) in enumerate(CASES, 1):
        req = one(s, Requisition, requisition_code=f'REQ{rnum:04}')
        supplier = one(s, Supplier, supplier_code=f'SUP{snum:03}')
        user = one(s, User, user_code=f'USR{11+snum:03}')
        link = one(s, ClientSupplier, client_id=req.client_id, supplier_id=supplier.supplier_id)
        bs = one(s, BroadcastSupplier, requisition_id=req.requisition_id, client_supplier_id=link.client_supplier_id)
        pos = one(s, Position, requisition_id=req.requisition_id, position_number=f'POS{pnum:03}')
        if not (req.requisition_status=='OPEN' and pos.position_status=='OPEN' and bs.broadcast_status=='ACKNOWLEDGED' and bs.acknowledged_at and link.is_active and supplier.is_active and user.is_active and user.supplier_id==supplier.supplier_id):
            raise ValueError(f'Ineligible seed case: {req.requisition_code}, {supplier.supplier_code}')
        submitted = bs.acknowledged_at + H
        # REQ0008 has two historical hold periods; submit after the second resume.
        if rnum == 8:
            submitted = max(submitted, req.released_at + 7*D)
        if submitted+3*H > now:
            raise ValueError('Requisition seed timeline too recent')
        skills = req.required_skills if outcome != 'MSP_REJECTED' else 'Basic training'
        candidate = add(s, Candidate, candidate_code=f'CAN{i:04}', first_name='Demo',
                        last_name=f'Candidate{i:02}', email=f'demo.candidate{i:02}@example.com',
                        skills=skills, qualification=req.required_qualification,
                        total_experience_years=Decimal(exp), current_job_title=req.job_title,
                        resume_text=f'Synthetic profile: {skills}', created_by=user.user_id)
        status = outcome if outcome in ('SUBMITTED','MSP_REJECTED','HM_REVIEW_PENDING','HM_REJECTED','INTERVIEW_PENDING','SELECTED','NOT_SELECTED') else 'INTERVIEW_IN_PROGRESS'
        bid = add(s, Bid, bid_number=f'BID{i:04}', requisition_id=req.requisition_id,
                  position_id=pos.position_id, candidate_id=candidate.candidate_id,
                  broadcast_supplier_id=bs.broadcast_supplier_id, submitted_by=user.user_id,
                  submitted_at=submitted, bid_status=status,
                  candidate_snapshot={'skills':skills,'qualification':candidate.qualification,'total_experience_years':exp,'current_job_title':req.job_title})
        msp_status = 'PENDING' if outcome=='SUBMITTED' else 'REJECTED' if outcome=='MSP_REJECTED' else 'APPROVED'
        review(s,bid,'MSP_SCREENING',req.msp_recruiter_id,submitted,msp_status,
               'Experience below minimum' if msp_status=='REJECTED' else None)
        if msp_status!='APPROVED':
            continue
        hm_status = 'PENDING' if outcome=='HM_REVIEW_PENDING' else 'REJECTED' if outcome=='HM_REJECTED' else 'APPROVED'
        review(s,bid,'HM_REVIEW',req.hiring_manager_id,submitted+H,hm_status,
               'Profile not suitable for project' if hm_status=='REJECTED' else None)
        if hm_status!='APPROVED' or outcome=='INTERVIEW_PENDING':
            continue
        obj = interview(s,bid,req.hiring_manager_id,user.user_id,submitted+3*H,outcome,1,now)
        if outcome=='NEXT_ROUND':
            # First round feedback requests a second round; second round awaits supplier.
            interview(s,bid,req.hiring_manager_id,user.user_id,obj.conducted_at+2*H,'SUPPLIER_CONFIRM',2,now)


def main():
    now = datetime.now(IST)
    # Seven first-round interviews plus one second round; history counts follow event plans.
    outcomes = [c[3] for c in CASES if c[3] in ('SELECTED','NEXT_ROUND','SUPPLIER_CONFIRM','AT_RISK','HM_CONFIRM','NOT_SELECTED','FEEDBACK')]
    EXPECTED[Interview] = len(outcomes)+outcomes.count('NEXT_ROUND')
    EXPECTED[InterviewScheduleHistory] = sum(4 if x=='HM_CONFIRM' else 1 if x in ('SUPPLIER_CONFIRM','AT_RISK') else 3 for x in outcomes)+outcomes.count('NEXT_ROUND')
    with SessionLocal() as s:
        with s.begin():
            before = counts(s)
            if before == EXPECTED:
                print('Expected counts already present; no changes made. Verify business scenarios separately.')
            elif any(before.values()):
                raise RuntimeError('Target tables are not empty and counts differ; refusing to overwrite existing data.')
            else:
                clients = {code:one(s,Client,client_code=code,is_active=True) for code in ('CL001','CL002','CL003')}
                anchor = one(s,Requisition,requisition_code='REQ0001').released_at
                seed_calendar(s,clients,anchor)
                seed_workflow(s,now)
                actual = counts(s)
                if actual != EXPECTED:
                    raise RuntimeError(f'Seed count mismatch: {actual}')
        for model, count in counts(s).items():
            print(f'{model.__tablename__:30} {count:3}')
    print('Consolidated seed transaction finished.')


if __name__ == '__main__':
    main()
