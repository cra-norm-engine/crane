from datetime import date
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import DBAPIError

from app.core.exceptions import ConflictException
from app.models.enums import RiskAssessmentStatus
from app.models.product import Product, ProductRelease
from app.models.risk_assessment import RiskAssessment
from app.models.user import User
from app.schemas.risk_assessment import RiskAssessmentApproveRequest, RiskAssessmentDuplicateVersionRequest, RiskAssessmentUpdate
from app.schemas.risk_workflow import RiskWorkflow, workflow_digest
from app.services.risk_assessment_service import RiskAssessmentService
from app.services.system_risk_service import assessment_snapshot


@pytest.fixture
def workflow_assessment(db_session):
    owner = User(email=f'workflow-{uuid4()}@example.com', full_name='Owner', hashed_password='unused', is_active=True)
    reviewer = User(email=f'reviewer-{uuid4()}@example.com', full_name='Reviewer', hashed_password='unused', is_active=True)
    product = Product(product_code=f'WF-{uuid4()}', name='Workflow product', manufacturer_name='Test', intended_use='Testing', product_type='software')
    db_session.add_all([owner, reviewer, product]); db_session.flush()
    release = ProductRelease(product_id=product.id, system_version=1)
    db_session.add(release); db_session.flush()
    assessment = RiskAssessment(product_id=product.id, product_release_id=release.id, system_version=1, title='Risk process', methodology='Qualitative', summary='Scope', owner_user_id=owner.id, status=RiskAssessmentStatus.draft)
    db_session.add(assessment); db_session.commit()
    return assessment, owner, reviewer


def test_process_records_save_roundtrip_conflicts_and_duplicate(db_session, workflow_assessment):
    assessment, owner, _ = workflow_assessment
    service = RiskAssessmentService(db_session)
    records = RiskWorkflow(acceptance_criteria='High risks require treatment.', next_review_on=date(2027, 3, 1), assets=[{'name': 'Unlock command', 'objectives': 'Authenticity'}])
    saved = service.update(assessment.id, RiskAssessmentUpdate(workflow_json=records), actor_user_id=owner.id)
    assert saved.workflow_json.next_review_on == date(2027, 3, 1)
    assert saved.workflow_digest == workflow_digest(records)
    assert service.get(assessment.id).workflow_json.assets[0].objectives == 'Authenticity'
    assert assessment_snapshot(db_session, assessment)['workflow_json']['next_review_on'] == '2027-03-01'
    with pytest.raises(ConflictException, match='changed'):
        service.update(assessment.id, RiskAssessmentUpdate(workflow_json=RiskWorkflow()), actor_user_id=owner.id)
    updated = service.update(assessment.id, RiskAssessmentUpdate(workflow_json=records.model_copy(update={'review_frequency': 'Quarterly'}), workflow_expected_digest=saved.workflow_digest), actor_user_id=owner.id)
    assert updated.workflow_digest != saved.workflow_digest
    duplicated = service.duplicate_version(assessment.id, RiskAssessmentDuplicateVersionRequest(), actor_user_id=owner.id)
    assert duplicated.status == RiskAssessmentStatus.draft
    assert duplicated.workflow_json == updated.workflow_json


def test_approval_retains_records_and_locks_edits(db_session, workflow_assessment):
    assessment, owner, reviewer = workflow_assessment
    service = RiskAssessmentService(db_session)
    service.update(assessment.id, RiskAssessmentUpdate(workflow_json=RiskWorkflow(communication_evidence='User manual revision 2')), actor_user_id=owner.id)
    service.submit_for_review(assessment.id, actor_user_id=owner.id)
    with pytest.raises(ConflictException, match='draft'):
        service.update(assessment.id, RiskAssessmentUpdate(workflow_json=RiskWorkflow()), actor_user_id=owner.id)
    service.approve(assessment.id, RiskAssessmentApproveRequest(), actor_user_id=reviewer.id)
    assert assessment.approval_snapshot_json['workflow_json']['communication_evidence'] == 'User manual revision 2'
    from app.services.system_risk_service import SystemRiskService
    from app.services.release_report_service import ReleaseReportService
    SystemRiskService(db_session).select_for_release(assessment.id, reviewer.id)
    report = ReleaseReportService(db_session)._risk_section(assessment.product_release_id, assessment.product_id)
    assert report['workflow_json']['communication_evidence'] == 'User manual revision 2'
    with pytest.raises(ConflictException, match='draft'):
        service.update(assessment.id, RiskAssessmentUpdate(workflow_json=RiskWorkflow()), actor_user_id=owner.id)
    with pytest.raises(DBAPIError), db_session.begin_nested():
        assessment.workflow_json = RiskWorkflow().model_dump(mode='json')
        db_session.flush()


def test_process_schema_rejects_bad_dates_blank_assets_and_unknown_fields():
    for payload in [{'next_review_on': '2027-99-99'}, {'assets': [{'name': '', 'objectives': 'Integrity'}]}, {'schema_version': 2}, {'approved': True}, {'users': 'x' * 8001}]:
        with pytest.raises(ValidationError):
            RiskWorkflow.model_validate(payload)
    assert workflow_digest({}) == workflow_digest(RiskWorkflow())


def test_changed_ratings_reopen_verification_but_assignments_do_not(db_session, workflow_assessment):
    from app.models.enums import RiskItemStatus, RiskLevel
    from app.schemas.risk_item import RiskItemCreate, RiskItemUpdate
    from app.schemas.system_risk import SystemRiskReview
    from app.services.risk_item_service import RiskItemService

    assessment, owner, _ = workflow_assessment
    service = RiskItemService(db_session)
    risk = service.create(RiskItemCreate(risk_assessment_id=assessment.id, title='Replay', description='Replay of unlock', threat_scenario='No nonce', asset_affected='Unlock command', likelihood=RiskLevel.low, impact=RiskLevel.high, risk_level=RiskLevel.medium, mitigation_plan='Challenge response', residual_risk_level=RiskLevel.low, status=RiskItemStatus.mitigated, system_review=SystemRiskReview(likelihood_reason='Local access', consequence='Unauthorised entry', residual_reason='Control tested', controls_verified=True)), actor_user_id=owner.id)
    service.update(risk.id, RiskItemUpdate(owner_user_id=owner.id), actor_user_id=owner.id)
    assert risk.system_review['controls_verified']
    service.update(risk.id, RiskItemUpdate(likelihood=RiskLevel.high), actor_user_id=owner.id)
    assert not risk.system_review['controls_verified']
    assert risk.residual_risk_level is None
    assert risk.status == RiskItemStatus.open


def test_criteria_changes_reopen_downstream_risk_review(db_session, workflow_assessment):
    from app.models.enums import RiskItemStatus, RiskLevel
    from app.models.risk_item import RiskItem
    assessment, owner, _ = workflow_assessment
    assessment.workflow_json = RiskWorkflow(acceptance_criteria='Medium is acceptable', aggregate_risk_conclusion='Accepted', communication_evidence='Manual v1', review_record='Reviewed').model_dump(mode='json')
    risk = RiskItem(risk_assessment_id=assessment.id, title='Replay', description='Replay', threat_scenario='No nonce', asset_affected='Unlock', likelihood=RiskLevel.low, impact=RiskLevel.high, risk_level=RiskLevel.medium, mitigation_plan='Nonce', residual_risk_level=RiskLevel.low, status=RiskItemStatus.accepted, system_review={'controls_verified': True})
    db_session.add(risk); db_session.commit()
    original_digest = workflow_digest(assessment.workflow_json)
    changed = RiskWorkflow.model_validate(assessment.workflow_json).model_copy(update={'acceptance_criteria': 'Only low is acceptable'})
    RiskAssessmentService(db_session).update(assessment.id, RiskAssessmentUpdate(workflow_json=changed, workflow_expected_digest=original_digest), actor_user_id=owner.id)
    assert risk.status == RiskItemStatus.open
    assert risk.residual_risk_level is None
    assert not risk.system_review['controls_verified']
    assert assessment.workflow_json['aggregate_risk_conclusion'] == ''
    assert assessment.workflow_json['communication_evidence'] == ''
    assert assessment.workflow_json['review_record'] == ''


def test_workflow_http_roundtrip_validation_and_conflict(db_session, workflow_assessment):
    from types import SimpleNamespace
    from fastapi.testclient import TestClient
    from app.api.deps import get_current_user
    from app.core.database import get_db
    from app.core.permissions import Permission
    from app.main import app

    assessment, owner, _ = workflow_assessment
    grants = [SimpleNamespace(permission=SimpleNamespace(key=permission.value)) for permission in Permission]
    user = SimpleNamespace(id=owner.id, roles=[SimpleNamespace(role=SimpleNamespace(permissions=grants))])
    previous = dict(app.dependency_overrides)
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: db_session
    try:
        client = TestClient(app)
        path = f'/api/v1/risk-assessments/{assessment.id}'
        saved = client.patch(path, json={'workflow_json': {'acceptance_criteria': 'Only low residual risks', 'next_review_on': '2027-03-01'}})
        assert saved.status_code == 200, saved.text
        assert saved.json()['workflow_json']['next_review_on'] == '2027-03-01'
        assert len(saved.json()['workflow_digest']) == 64
        assert client.get(path).json()['workflow_json']['acceptance_criteria'] == 'Only low residual risks'
        assert client.patch(path, json={'workflow_json': {}}).status_code == 409
        assert client.patch(path, json={'workflow_json': {'next_review_on': 'invalid'}}).status_code == 422
        user.roles = []
        assert client.patch(path, json={'workflow_json': {}}).status_code == 403
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)
