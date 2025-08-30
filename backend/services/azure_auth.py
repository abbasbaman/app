import os
import logging
from azure.identity import DefaultAzureCredential, ClientSecretCredential
from azure.mgmt.resource import ResourceManagementClient
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.storage import StorageManagementClient
from azure.mgmt.network import NetworkManagementClient
from azure.mgmt.web import WebSiteManagementClient
from azure.mgmt.sql import SqlManagementClient
from azure.mgmt.monitor import MonitorManagementClient
from azure.monitor.query import LogsQueryClient
from typing import Optional

logger = logging.getLogger(__name__)

class AzureAuthenticator:
    """
    Centralized Azure authentication management using Service Principal credentials
    """
    
    def __init__(self):
        self.credential = None
        self.subscription_id = None
        self._initialize_authentication()
    
    def _initialize_authentication(self):
        """Initialize Azure authentication using Service Principal credentials"""
        try:
            # Get credentials from environment variables
            tenant_id = os.getenv('AZURE_TENANT_ID')
            client_id = os.getenv('AZURE_CLIENT_ID')
            client_secret = os.getenv('AZURE_CLIENT_SECRET')
            self.subscription_id = os.getenv('AZURE_SUBSCRIPTION_ID')
            
            if all([tenant_id, client_id, client_secret, self.subscription_id]):
                # Use Service Principal authentication
                self.credential = ClientSecretCredential(
                    tenant_id=tenant_id,
                    client_id=client_id,
                    client_secret=client_secret
                )
                logger.info("Azure Service Principal authentication configured")
            else:
                # Fall back to DefaultAzureCredential for development
                self.credential = DefaultAzureCredential()
                logger.warning("Using DefaultAzureCredential - ensure proper authentication is configured")
                
                # Try to get subscription ID if not set
                if not self.subscription_id:
                    self.subscription_id = os.getenv('AZURE_SUBSCRIPTION_ID', 'default-subscription')
            
            # Test authentication
            self._test_authentication()
            
        except Exception as e:
            logger.error(f"Failed to initialize Azure authentication: {str(e)}")
            raise
    
    def _test_authentication(self):
        """Test authentication by getting a token"""
        try:
            token = self.credential.get_token("https://management.azure.com/.default")
            logger.info("Azure authentication test successful")
        except Exception as e:
            logger.error(f"Azure authentication test failed: {str(e)}")
            # Don't raise exception in development mode, just log the warning
            logger.warning("Continuing without verified Azure credentials - some features may not work")
    
    def get_resource_client(self) -> ResourceManagementClient:
        """Get Resource Management client"""
        return ResourceManagementClient(self.credential, self.subscription_id)
    
    def get_compute_client(self) -> ComputeManagementClient:
        """Get Compute Management client"""
        return ComputeManagementClient(self.credential, self.subscription_id)
    
    def get_storage_client(self) -> StorageManagementClient:
        """Get Storage Management client"""
        return StorageManagementClient(self.credential, self.subscription_id)
    
    def get_network_client(self) -> NetworkManagementClient:
        """Get Network Management client"""
        return NetworkManagementClient(self.credential, self.subscription_id)
    
    def get_web_client(self) -> WebSiteManagementClient:
        """Get Web Site Management client"""
        return WebSiteManagementClient(self.credential, self.subscription_id)
    
    def get_sql_client(self) -> SqlManagementClient:
        """Get SQL Management client"""
        return SqlManagementClient(self.credential, self.subscription_id)
    
    def get_monitor_client(self) -> MonitorManagementClient:
        """Get Monitor Management client"""
        return MonitorManagementClient(self.credential, self.subscription_id)
    
    def get_logs_client(self) -> LogsQueryClient:
        """Get Logs Query client"""
        return LogsQueryClient(self.credential)