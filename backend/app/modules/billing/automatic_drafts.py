"""Conservative opt-in drafts; no fiscal issue, payment or external I/O."""

from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.settings.service import ClinicSettingsService
from app.modules.budget.models import Budget, BudgetItem
from app.modules.budget.pricing import allocate_global_discount, net_line_amount

from .models import Invoice, InvoiceItem
from .payment_bridge import lock_budget
from .service import InvoiceService


async def on_billable_visit_completed(data: dict[str, Any], *, db: AsyncSession) -> None:
    """Consume only untouched, explicitly linked, accepted quote lines.

    Same transaction as the clinical event; no independent commit. Serialize
    against the existing manual budget invoicing path. Source-session index
    protects replay, including after editing/soft deletion of the draft.
    """
    try:
        clinic_id, patient_id, budget_id, treatment_id, session_id, actor_id = (
            UUID(str(data[key]))
            for key in (
                "clinic_id",
                "patient_id",
                "budget_id",
                "treatment_id",
                "session_id",
                "actor_id",
            )
        )
        earned = Decimal(str(data["amount"]))
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return
    if not earned.is_finite() or earned <= 0:
        return

    settings = await ClinicSettingsService.get_values(db, clinic_id, "billing")
    if settings.get("automatic_visit_drafts") is not True:
        return

    await lock_budget(db, clinic_id, budget_id)
    budget = await db.scalar(
        select(Budget)
        .where(
            Budget.id == budget_id,
            Budget.clinic_id == clinic_id,
            Budget.patient_id == patient_id,
            Budget.status.in_(("accepted", "completed")),
            Budget.deleted_at.is_(None),
        )
        .execution_options(populate_existing=True)
    )
    if budget is None:
        return
    if await db.scalar(
        select(Invoice.id)
        .where(
            Invoice.clinic_id == clinic_id,
            Invoice.automatic_source_session_id == session_id,
        )
        .limit(1)
    ):
        return

    lines = list(
        (
            await db.scalars(
                select(BudgetItem)
                .where(BudgetItem.budget_id == budget_id, BudgetItem.clinic_id == clinic_id)
                .order_by(BudgetItem.display_order, BudgetItem.id)
                .execution_options(populate_existing=True)
            )
        ).all()
    )
    selected = [line for line in lines if line.treatment_id == treatment_id]
    if not selected or any(line.quantity <= 0 or line.invoiced_quantity != 0 for line in selected):
        return

    # Unlinked historical/manual invoices may already cover this treatment.
    # A prior linked treatment invoice (even credited/voided) also needs review.
    ambiguous = await db.scalar(
        select(Invoice.id)
        .outerjoin(InvoiceItem, InvoiceItem.invoice_id == Invoice.id)
        .outerjoin(BudgetItem, BudgetItem.id == InvoiceItem.budget_item_id)
        .where(
            Invoice.clinic_id == clinic_id,
            Invoice.patient_id == patient_id,
            or_(
                Invoice.budget_id.is_(None),
                InvoiceItem.budget_item_id.is_(None),
                BudgetItem.treatment_id == treatment_id,
            ),
        )
        .limit(1)
    )
    if ambiguous:
        return

    shares = allocate_global_discount(
        budget.global_discount_type, budget.global_discount_value, lines
    )
    net = sum(
        (
            net_line_amount(line, share)
            for line, share in zip(lines, shares, strict=True)
            if line.treatment_id == treatment_id
        ),
        Decimal("0"),
    )
    # Earned sessions are ex-tax. Never guess when pricing does not reconcile.
    if net != earned or net <= 0:
        return

    invoice = await InvoiceService.create_from_budget(
        db,
        clinic_id=clinic_id,
        created_by=actor_id,
        budget_id=budget_id,
        items=[{"budget_item_id": line.id, "quantity": line.quantity} for line in selected],
        payment_term_days=settings["default_payment_term_days"],
        notes={"internal_notes": "Automatic draft from completed visit. Review before issue."},
    )
    invoice.automatic_source_session_id = session_id
    await db.flush()
