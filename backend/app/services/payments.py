"""
Mobile Money payments, in demonstration mode (per the proposal, no real
funds are processed). `MockMobileMoneyProvider` simulates CamPay's role for
MTN/Orange Mobile Money synchronously, so there is no webhook/callback dance
to stand up locally. Swapping in real CamPay later means implementing this
same two-method interface against their sandbox/live API and wiring it into
`get_payment_provider()`. Nothing else in the codebase changes.
"""

import uuid
from typing import Protocol, TypedDict


class PaymentOutcome(TypedDict):
    success: bool
    provider_reference: str | None
    failure_reason: str | None


class PaymentProviderClient(Protocol):
    def charge(self, phone_number: str, amount_xaf: int) -> PaymentOutcome: ...


class MockMobileMoneyProvider:
    """
    Always succeeds, except for an obvious test case (phone number
    "000000000") kept around to exercise the failure path in demos/tests
    without needing a real declined transaction.
    """

    def charge(self, phone_number: str, amount_xaf: int) -> PaymentOutcome:
        if phone_number.strip() == "000000000":
            return PaymentOutcome(
                success=False, provider_reference=None, failure_reason="Insufficient funds (simulated)"
            )
        if amount_xaf <= 0:
            return PaymentOutcome(success=False, provider_reference=None, failure_reason="Invalid amount")

        return PaymentOutcome(
            success=True, provider_reference=f"DEMO-{uuid.uuid4().hex[:12].upper()}", failure_reason=None
        )


def get_payment_provider() -> PaymentProviderClient:
    return MockMobileMoneyProvider()
