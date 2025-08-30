import asyncio
import smtplib
import logging
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any, List
from datetime import datetime
import os
import json

logger = logging.getLogger(__name__)

class NotificationService:
    """
    Service for handling email and PagerDuty notifications
    """
    
    def __init__(self):
        self.email_enabled = os.getenv('EMAIL_ENABLED', 'true').lower() == 'true'
        self.pagerduty_enabled = os.getenv('PAGERDUTY_ENABLED', 'true').lower() == 'true'
        
        # Email configuration
        self.smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.email_user = os.getenv('EMAIL_USER', 'noreply@company.com')
        self.email_password = os.getenv('EMAIL_PASSWORD', '')
        self.email_recipients = os.getenv('EMAIL_RECIPIENTS', 'ops@company.com').split(',')
        
        # PagerDuty configuration
        self.pagerduty_routing_key = os.getenv('PAGERDUTY_ROUTING_KEY', '')
        self.pagerduty_url = "https://events.pagerduty.com/v2/enqueue"
        
    async def send_drift_alert(self, drift: Dict[str, Any]) -> Dict[str, bool]:
        """
        Send drift alert via configured channels
        """
        results = {}
        
        try:
            # Send email notification
            if self.email_enabled:
                results['email'] = await self._send_email_alert(drift)
            
            # Send PagerDuty notification
            if self.pagerduty_enabled and self.pagerduty_routing_key:
                results['pagerduty'] = await self._send_pagerduty_alert(drift)
            
        except Exception as e:
            logger.error(f"Error sending drift alert: {str(e)}")
            results['error'] = str(e)
        
        return results
    
    async def _send_email_alert(self, drift: Dict[str, Any]) -> bool:
        """
        Send email alert for configuration drift
        """
        try:
            if not self.email_password:
                logger.warning("Email password not configured, skipping email alert")
                return False
            
            # Create email content
            subject = f"Azure DR Configuration Drift Detected - {drift.get('severity', 'Unknown').upper()}"
            
            # HTML email body
            html_body = self._generate_email_html(drift)
            
            # Text email body
            text_body = self._generate_email_text(drift)
            
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.email_user
            msg['To'] = ', '.join(self.email_recipients)
            
            # Add text and HTML parts
            text_part = MIMEText(text_body, 'plain')
            html_part = MIMEText(html_body, 'html')
            
            msg.attach(text_part)
            msg.attach(html_part)
            
            # Send email
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.email_user, self.email_password)
            
            text = msg.as_string()
            server.sendmail(self.email_user, self.email_recipients, text)
            server.quit()
            
            logger.info(f"Email alert sent successfully for drift: {drift.get('id', 'unknown')}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email alert: {str(e)}")
            return False
    
    async def _send_pagerduty_alert(self, drift: Dict[str, Any]) -> bool:
        """
        Send PagerDuty alert for configuration drift
        """
        try:
            # Create PagerDuty event payload
            payload = {
                "routing_key": self.pagerduty_routing_key,
                "event_action": "trigger",
                "dedup_key": f"azure-dr-drift-{drift.get('id', 'unknown')}",
                "payload": {
                    "summary": f"Azure DR Configuration Drift: {drift.get('drift_type', 'Unknown')}",
                    "source": drift.get('primary_resource_id', 'Unknown'),
                    "severity": drift.get('severity', 'error'),
                    "timestamp": drift.get('detected_at', datetime.utcnow()).isoformat(),
                    "component": drift.get('resource_type', 'Azure Resource'),
                    "group": "azure-dr-monitoring",
                    "class": drift.get('drift_type', 'configuration_drift'),
                    "custom_details": drift.get('details', {})
                },
                "links": [
                    {
                        "href": "https://portal.azure.com",
                        "text": "Azure Portal"
                    }
                ]
            }
            
            # Send to PagerDuty
            response = requests.post(
                self.pagerduty_url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            
            if response.status_code == 202:
                logger.info(f"PagerDuty alert sent successfully for drift: {drift.get('id', 'unknown')}")
                return True
            else:
                logger.error(f"PagerDuty alert failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to send PagerDuty alert: {str(e)}")
            return False
    
    def _generate_email_html(self, drift: Dict[str, Any]) -> str:
        """Generate HTML email content for drift alert"""
        severity_colors = {
            'critical': '#dc3545',
            'high': '#fd7e14',
            'medium': '#ffc107',
            'low': '#17a2b8'
        }
        
        severity = drift.get('severity', 'medium')
        color = severity_colors.get(severity, '#6c757d')
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .alert-header {{ background-color: {color}; color: white; padding: 15px; border-radius: 5px 5px 0 0; }}
        .alert-body {{ border: 2px solid {color}; border-top: none; padding: 20px; border-radius: 0 0 5px 5px; }}
        .detail-table {{ width: 100%; border-collapse: collapse; margin: 15px 0; }}
        .detail-table th, .detail-table td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        .detail-table th {{ background-color: #f8f9fa; }}
        .severity-{severity} {{ color: {color}; font-weight: bold; }}
    </style>
</head>
<body>
    <div class="alert-header">
        <h2>Azure DR Configuration Drift Detected</h2>
        <p>Severity: <span class="severity-{severity}">{severity.upper()}</span></p>
    </div>
    
    <div class="alert-body">
        <table class="detail-table">
            <tr><th>Drift Type</th><td>{drift.get('drift_type', 'Unknown')}</td></tr>
            <tr><th>Resource Type</th><td>{drift.get('resource_type', 'Unknown')}</td></tr>
            <tr><th>Primary Resource</th><td>{drift.get('primary_resource_id', 'Unknown')}</td></tr>
            <tr><th>DR Resource</th><td>{drift.get('dr_resource_id', 'Not Found')}</td></tr>
            <tr><th>Detected At</th><td>{drift.get('detected_at', datetime.utcnow()).strftime('%Y-%m-%d %H:%M:%S UTC')}</td></tr>
        </table>
        
        <h3>Details:</h3>
        <pre style="background-color: #f8f9fa; padding: 15px; border-radius: 5px; overflow-x: auto;">
{json.dumps(drift.get('details', {}), indent=2)}
        </pre>
        
        <p style="margin-top: 20px;">
            <a href="https://portal.azure.com" 
               style="background-color: #007bff; color: white; padding: 10px 15px; 
                      text-decoration: none; border-radius: 5px; display: inline-block;">
                View in Azure Portal
            </a>
        </p>
        
        <p style="font-size: 12px; color: #6c757d; margin-top: 30px;">
            This alert was generated by the Azure DR Monitoring System.
            Please review and take appropriate action to resolve the configuration drift.
        </p>
    </div>
</body>
</html>
        """
        
        return html
    
    def _generate_email_text(self, drift: Dict[str, Any]) -> str:
        """Generate plain text email content for drift alert"""
        text = f"""
Azure DR Configuration Drift Detected - {drift.get('severity', 'Unknown').upper()}

Drift Details:
- Drift Type: {drift.get('drift_type', 'Unknown')}
- Resource Type: {drift.get('resource_type', 'Unknown')}
- Primary Resource: {drift.get('primary_resource_id', 'Unknown')}
- DR Resource: {drift.get('dr_resource_id', 'Not Found')}
- Detected At: {drift.get('detected_at', datetime.utcnow()).strftime('%Y-%m-%d %H:%M:%S UTC')}

Configuration Details:
{json.dumps(drift.get('details', {}), indent=2)}

Please review this drift and take appropriate action to resolve the configuration mismatch between primary and DR regions.

Azure Portal: https://portal.azure.com

---
This alert was generated by the Azure DR Monitoring System.
        """
        
        return text
    
    async def send_test_notification(self, notification_type: str = "both") -> Dict[str, Any]:
        """
        Send test notification to verify configuration
        """
        test_drift = {
            "id": "test-drift-123",
            "drift_type": "test_notification",
            "resource_type": "Microsoft.Test/testResources",
            "primary_resource_id": "/subscriptions/test/resourceGroups/primary/providers/Microsoft.Test/testResources/test-resource",
            "dr_resource_id": "/subscriptions/test/resourceGroups/dr/providers/Microsoft.Test/testResources/test-resource",
            "severity": "low",
            "detected_at": datetime.utcnow(),
            "details": {
                "message": "This is a test notification to verify the notification system is working correctly.",
                "test_property": "test_value"
            }
        }
        
        results = {}
        
        if notification_type in ["email", "both"] and self.email_enabled:
            results['email'] = await self._send_email_alert(test_drift)
        
        if notification_type in ["pagerduty", "both"] and self.pagerduty_enabled:
            results['pagerduty'] = await self._send_pagerduty_alert(test_drift)
        
        return results