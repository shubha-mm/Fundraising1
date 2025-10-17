from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
import logging

from app.core.database import get_supabase
from app.core.auth import get_current_user
from app.models.user import User
from app.models.payment import Payment, PaymentCreate, PaymentResponse, PaymentStatus, PaymentMethod
from app.services.payment_service import PaymentService
from app.core.exceptions import NotFoundException, ValidationException, PaymentException

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/", response_model=PaymentResponse)
async def create_payment(
    payment_data: PaymentCreate,
    current_user: Optional[User] = Depends(get_current_user)
):
    """Create a new payment/donation"""
    try:
        supabase = get_supabase()
        payment_service = PaymentService(supabase)
        
        # Create payment
        payment = await payment_service.create_payment(payment_data, current_user)
        
        return PaymentResponse(
            id=payment.id,
            campaign_id=payment.campaign_id,
            donor_email=payment.donor_email,
            donor_name=payment.donor_name,
            amount=payment.amount,
            method=payment.method,
            status=payment.status,
            transaction_id=payment.transaction_id,
            is_anonymous=payment.is_anonymous,
            message=payment.message,
            created_at=payment.created_at,
            processed_at=payment.processed_at
        )
    except Exception as e:
        logger.error(f"Error creating payment: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/campaign/{campaign_id}", response_model=List[PaymentResponse])
async def get_campaign_payments(
    campaign_id: int,
    current_user: Optional[User] = Depends(get_current_user)
):
    """Get payments for a specific campaign"""
    try:
        supabase = get_supabase()
        payment_service = PaymentService(supabase)
        
        payments = await payment_service.get_campaign_payments(campaign_id)
        
        payment_responses = []
        for payment in payments:
            payment_responses.append(PaymentResponse(
                id=payment.id,
                campaign_id=payment.campaign_id,
                donor_email=payment.donor_email,
                donor_name=payment.donor_name,
                amount=payment.amount,
                method=payment.method,
                status=payment.status,
                transaction_id=payment.transaction_id,
                is_anonymous=payment.is_anonymous,
                message=payment.message,
                created_at=payment.created_at,
                processed_at=payment.processed_at
            ))
        
        return payment_responses
    except Exception as e:
        logger.error(f"Error getting campaign payments: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: int,
    current_user: Optional[User] = Depends(get_current_user)
):
    """Get a specific payment"""
    try:
        supabase = get_supabase()
        payment_service = PaymentService(supabase)
        
        payment = await payment_service.get_payment_by_id(payment_id)
        if not payment:
            raise NotFoundException("Payment not found")
        
        return PaymentResponse(
            id=payment.id,
            campaign_id=payment.campaign_id,
            donor_email=payment.donor_email,
            donor_name=payment.donor_name,
            amount=payment.amount,
            method=payment.method,
            status=payment.status,
            transaction_id=payment.transaction_id,
            is_anonymous=payment.is_anonymous,
            message=payment.message,
            created_at=payment.created_at,
            processed_at=payment.processed_at
        )
    except Exception as e:
        logger.error(f"Error getting payment: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{payment_id}/process")
async def process_payment(
    payment_id: int,
    current_user: User = Depends(get_current_user)
):
    """Process a payment (admin only)"""
    try:
        if current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Not authorized")
        
        supabase = get_supabase()
        payment_service = PaymentService(supabase)
        
        result = await payment_service.process_payment(payment_id)
        if not result:
            raise PaymentException("Failed to process payment")
        
        return {"message": "Payment processed successfully"}
    except Exception as e:
        logger.error(f"Error processing payment: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{payment_id}/refund")
async def refund_payment(
    payment_id: int,
    current_user: User = Depends(get_current_user)
):
    """Refund a payment"""
    try:
        supabase = get_supabase()
        payment_service = PaymentService(supabase)
        
        # Check if user is authorized to refund
        payment = await payment_service.get_payment_by_id(payment_id)
        if not payment:
            raise NotFoundException("Payment not found")
        
        # Only campaign owner or admin can refund
        campaign = await payment_service.get_campaign_by_payment_id(payment_id)
        if not campaign:
            raise NotFoundException("Campaign not found")
        
        if campaign.user_id != current_user.id and current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Not authorized to refund this payment")
        
        result = await payment_service.refund_payment(payment_id)
        if not result:
            raise PaymentException("Failed to refund payment")
        
        return {"message": "Payment refunded successfully"}
    except Exception as e:
        logger.error(f"Error refunding payment: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/user/{user_id}", response_model=List[PaymentResponse])
async def get_user_payments(
    user_id: int,
    current_user: User = Depends(get_current_user)
):
    """Get payments made by a user"""
    try:
        # Check if user is requesting their own payments or is admin
        if user_id != current_user.id and current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Not authorized to view these payments")
        
        supabase = get_supabase()
        payment_service = PaymentService(supabase)
        
        payments = await payment_service.get_user_payments(user_id)
        
        payment_responses = []
        for payment in payments:
            payment_responses.append(PaymentResponse(
                id=payment.id,
                campaign_id=payment.campaign_id,
                donor_email=payment.donor_email,
                donor_name=payment.donor_name,
                amount=payment.amount,
                method=payment.method,
                status=payment.status,
                transaction_id=payment.transaction_id,
                is_anonymous=payment.is_anonymous,
                message=payment.message,
                created_at=payment.created_at,
                processed_at=payment.processed_at
            ))
        
        return payment_responses
    except Exception as e:
        logger.error(f"Error getting user payments: {e}")
        raise HTTPException(status_code=400, detail=str(e))
