"""Integration tests for conservative automatic-draft generation."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.core.settings.service import ClinicSettingsService
from app.modules.billing.automatic_drafts import on_billable_visit_completed
from app.modules.billing.models import Invoice, InvoiceItem
from app.modules.budget.models import BudgetItem
from app.modules.odontogram.models import Treatment
from tests.modules.billing.helpers import accepted_budget, invoice_from_budget


async def _prepare(client, auth_headers, budget_clinic_setup, db_session):
    setup = budget_clinic_setup
    budget_id, item_id = await accepted_budget(client, auth_headers, setup)
    treatment = Treatment(
        clinic_id=UUID(setup["clinic_id"]),
        patient_id=UUID(setup["patient_id"]),
        catalog_item_id=UUID(setup["catalog_item_id"]),
        clinical_type="cleaning",
        scope="global_mouth",
        status="performed",
        recorded_at=datetime.now(UTC),
        performed_at=datetime.now(UTC),
    )
    db_session.add(treatment)
    await db_session.flush()
    line = await db_session.get(BudgetItem, UUID(item_id))
    line.treatment_id = treatment.id
    await db_session.commit()
    payload = {
        "clinic_id": setup["clinic_id"],
        "patient_id": setup["patient_id"],
        "budget_id": budget_id,
        "treatment_id": str(treatment.id),
        "session_id": str(uuid4()),
        "amount": "100.00",
        "actor_id": setup["user_id"],
    }
    return payload, item_id


async def _invoices(db_session, payload):
    return list(
        (
            await db_session.scalars(
                select(Invoice).where(Invoice.clinic_id == UUID(payload["clinic_id"]))
            )
        ).all()
    )


async def _enable(db_session, payload):
    await ClinicSettingsService.update(
        db_session, UUID(payload["clinic_id"]), "billing", {"automatic_visit_drafts": True}
    )


@pytest.mark.asyncio
async def test_opt_in_and_replay(client, auth_headers, budget_clinic_setup, db_session):
    payload, item_id = await _prepare(client, auth_headers, budget_clinic_setup, db_session)
    await on_billable_visit_completed(payload, db=db_session)
    assert await _invoices(db_session, payload) == []

    await _enable(db_session, payload)
    await on_billable_visit_completed(payload, db=db_session)
    await db_session.commit()
    await on_billable_visit_completed(payload, db=db_session)
    invoices = await _invoices(db_session, payload)
    assert len(invoices) == 1
    invoice = invoices[0]
    assert invoice.status == "draft"
    assert invoice.invoice_number is None
    assert invoice.total == Decimal("100.00")
    assert invoice.automatic_source_session_id == UUID(payload["session_id"])
    line = await db_session.scalar(select(InvoiceItem).where(InvoiceItem.invoice_id == invoice.id))
    assert line.budget_item_id == UUID(item_id)
    assert line.quantity == 1


@pytest.mark.asyncio
async def test_manual_invoice_blocks_auto_draft(
    client, auth_headers, budget_clinic_setup, db_session
):
    payload, item_id = await _prepare(client, auth_headers, budget_clinic_setup, db_session)
    await _enable(db_session, payload)
    await invoice_from_budget(client, auth_headers, payload["budget_id"], item_id)
    await on_billable_visit_completed(payload, db=db_session)
    invoices = await _invoices(db_session, payload)
    assert len(invoices) == 1
    assert invoices[0].automatic_source_session_id is None


@pytest.mark.asyncio
async def test_price_mismatch_skips(client, auth_headers, budget_clinic_setup, db_session):
    payload, _ = await _prepare(client, auth_headers, budget_clinic_setup, db_session)
    await _enable(db_session, payload)
    payload["amount"] = "50.00"
    await on_billable_visit_completed(payload, db=db_session)
    assert await _invoices(db_session, payload) == []
