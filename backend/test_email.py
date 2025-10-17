#!/usr/bin/env python3
"""
Email Service Test Script
This script tests the email service functionality
"""

import sys
import os
import asyncio
from pathlib import Path

# Add the backend directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

async def test_email_service():
    """Test email service functionality"""
    print("🧪 Testing Email Service...")
    
    try:
        from app.services.email_service import EmailService
        
        # Create email service
        email_service = EmailService()
        
        # Test basic email sending
        print("📧 Testing basic email send...")
        result = await email_service.send_email(
            to_email="test@example.com",
            subject="Test Email",
            html_content="<h1>Test Email</h1><p>This is a test email.</p>",
            text_content="Test Email\n\nThis is a test email."
        )
        
        if result:
            print("✅ Email service is working (or configured to log emails)")
        else:
            print("❌ Email service failed")
            return False
        
        # Test welcome email
        print("📧 Testing welcome email...")
        welcome_result = await email_service.send_welcome_email(
            user_email="newuser@example.com",
            user_name="John Doe"
        )
        
        if welcome_result:
            print("✅ Welcome email service is working")
        else:
            print("❌ Welcome email service failed")
            return False
        
        # Test referral email
        print("📧 Testing referral email...")
        referral_result = await email_service.send_referral_email(
            invited_email="friend@example.com",
            inviter_name="Jane Doe",
            campaign_title="Help Me Go to College",
            referral_token="test-token-123"
        )
        
        if referral_result:
            print("✅ Referral email service is working")
        else:
            print("❌ Referral email service failed")
            return False
        
        print("✅ All email tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Email service test failed: {e}")
        return False

async def test_email_configuration():
    """Test email configuration"""
    print("\n🔧 Testing Email Configuration...")
    
    try:
        from app.core.config import settings
        
        print(f"SMTP Host: {settings.SMTP_HOST}")
        print(f"SMTP Port: {settings.SMTP_PORT}")
        print(f"SMTP Username: {settings.SMTP_USERNAME}")
        print(f"SMTP Password: {'***' if settings.SMTP_PASSWORD else 'Not set'}")
        
        if not all([settings.SMTP_HOST, settings.SMTP_USERNAME, settings.SMTP_PASSWORD]):
            print("⚠️  Email not fully configured - emails will be logged instead")
            print("💡 To configure email, update your .env file with SMTP settings")
        else:
            print("✅ Email configuration looks good")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

def main():
    """Main test function"""
    print("🎯 Email Service Test")
    print("=" * 50)
    
    # Run async tests
    async def run_tests():
        config_ok = await test_email_configuration()
        service_ok = await test_email_service()
        return config_ok and service_ok
    
    try:
        result = asyncio.run(run_tests())
        
        print("\n" + "=" * 50)
        if result:
            print("🎉 Email service is working correctly!")
            print("💡 Check the logs above to see email content")
        else:
            print("⚠️  Some email tests failed")
            print("💡 Check the error messages above")
        
        return result
        
    except Exception as e:
        print(f"❌ Test runner failed: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
