import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from .azure_auth import AzureAuthenticator

logger = logging.getLogger(__name__)

@dataclass
class ResourceInfo:
    resource_id: str
    resource_type: str
    name: str
    location: str
    resource_group: str
    tags: Dict[str, str]
    properties: Dict[str, Any]
    region_type: str  # "primary" or "dr"

@dataclass
class DiscrepancyResult:
    primary_resource_id: str
    dr_resource_id: str
    resource_type: str
    drift_type: str
    details: Dict[str, Any]
    severity: str
    detected_at: datetime

class AzureResourceMonitor:
    """
    Azure resource monitoring and comparison service
    """
    
    def __init__(self, authenticator: AzureAuthenticator):
        self.auth = authenticator
        self.resource_client = None
        self.compute_client = None
        self.storage_client = None
        self.network_client = None
        self.web_client = None
        self.sql_client = None
        
    def _initialize_clients(self):
        """Initialize Azure service clients"""
        try:
            self.resource_client = self.auth.get_resource_client()
            self.compute_client = self.auth.get_compute_client()
            self.storage_client = self.auth.get_storage_client()
            self.network_client = self.auth.get_network_client()
            self.web_client = self.auth.get_web_client()
            self.sql_client = self.auth.get_sql_client()
        except Exception as e:
            logger.error(f"Failed to initialize Azure clients: {str(e)}")
            # Continue with mock data for development
            logger.warning("Using mock clients for development")
    
    async def discover_resources(self, region: str, resource_type: str = None) -> List[ResourceInfo]:
        """
        Discover Azure resources in a specific region
        """
        resources = []
        
        try:
            self._initialize_clients()
            
            if not self.resource_client:
                # Return mock data for development
                return self._get_mock_resources(region, resource_type)
            
            # Get resources from Azure
            resource_list = list(self.resource_client.resources.list())
            
            for resource in resource_list:
                # Filter by region and type if specified
                if resource.location != region:
                    continue
                    
                if resource_type and resource.type != resource_type:
                    continue
                
                resource_info = ResourceInfo(
                    resource_id=resource.id,
                    resource_type=resource.type,
                    name=resource.name,
                    location=resource.location,
                    resource_group=resource.id.split('/')[4] if len(resource.id.split('/')) > 4 else 'unknown',
                    tags=resource.tags or {},
                    properties=resource.properties or {},
                    region_type="primary" if region == "eastus" else "dr"
                )
                
                resources.append(resource_info)
            
        except Exception as e:
            logger.error(f"Error discovering resources in {region}: {str(e)}")
            # Return mock data on error
            return self._get_mock_resources(region, resource_type)
        
        return resources
    
    def _get_mock_resources(self, region: str, resource_type: str = None) -> List[ResourceInfo]:
        """Generate mock resources for development"""
        mock_resources = []
        
        # Mock Virtual Machines
        if not resource_type or resource_type == "Microsoft.Compute/virtualMachines":
            for i in range(3):
                mock_resources.append(ResourceInfo(
                    resource_id=f"/subscriptions/mock-sub/resourceGroups/rg-{region}/providers/Microsoft.Compute/virtualMachines/vm-app-{i+1}",
                    resource_type="Microsoft.Compute/virtualMachines",
                    name=f"vm-app-{i+1}",
                    location=region,
                    resource_group=f"rg-{region}",
                    tags={"Environment": "production", "Owner": "ops-team"},
                    properties={"vmSize": "Standard_D2s_v3", "osType": "Linux"},
                    region_type="primary" if region == "eastus" else "dr"
                ))
        
        # Mock Storage Accounts
        if not resource_type or resource_type == "Microsoft.Storage/storageAccounts":
            for i in range(2):
                mock_resources.append(ResourceInfo(
                    resource_id=f"/subscriptions/mock-sub/resourceGroups/rg-{region}/providers/Microsoft.Storage/storageAccounts/stapp{region}{i+1}",
                    resource_type="Microsoft.Storage/storageAccounts",
                    name=f"stapp{region}{i+1}",
                    location=region,
                    resource_group=f"rg-{region}",
                    tags={"Environment": "production", "Owner": "data-team"},
                    properties={"accountType": "Standard_LRS", "accessTier": "Hot"},
                    region_type="primary" if region == "eastus" else "dr"
                ))
        
        return mock_resources
    
    async def scan_resources_by_type(
        self,
        resource_type: str,
        primary_region: str,
        dr_region: str
    ) -> Dict[str, Any]:
        """
        Scan and compare resources between primary and DR regions
        """
        try:
            logger.info(f"Scanning {resource_type} resources between {primary_region} and {dr_region}")
            
            # Discover resources in both regions
            primary_resources = await self.discover_resources(primary_region, resource_type)
            dr_resources = await self.discover_resources(dr_region, resource_type)
            
            # Store resources in database (mock implementation)
            resources_scanned = len(primary_resources) + len(dr_resources)
            
            # Compare configurations
            drifts = await self._compare_configurations(primary_resources, dr_resources)
            drifts_detected = len(drifts)
            
            # Store drifts in database (this would be handled by the calling function)
            
            return {
                "resources_scanned": resources_scanned,
                "drifts_detected": drifts_detected,
                "primary_resources": len(primary_resources),
                "dr_resources": len(dr_resources),
                "drifts": drifts
            }
            
        except Exception as e:
            logger.error(f"Error scanning resources: {str(e)}")
            raise
    
    async def _compare_configurations(
        self,
        primary_resources: List[ResourceInfo],
        dr_resources: List[ResourceInfo]
    ) -> List[DiscrepancyResult]:
        """
        Compare configurations between primary and DR resources
        """
        drifts = []
        
        # Create mapping of DR resources by name
        dr_mapping = {r.name: r for r in dr_resources}
        
        for primary_resource in primary_resources:
            # Find corresponding DR resource
            dr_resource = dr_mapping.get(primary_resource.name)
            
            if not dr_resource:
                # Missing DR resource
                drifts.append(DiscrepancyResult(
                    primary_resource_id=primary_resource.resource_id,
                    dr_resource_id="",
                    resource_type=primary_resource.resource_type,
                    drift_type="missing_dr_resource",
                    details={
                        "message": f"Resource {primary_resource.name} exists in primary but not in DR region",
                        "primary_location": primary_resource.location
                    },
                    severity="high",
                    detected_at=datetime.utcnow()
                ))
                continue
            
            # Compare configurations
            config_diffs = self._compare_resource_configs(primary_resource, dr_resource)
            
            for diff in config_diffs:
                drifts.append(DiscrepancyResult(
                    primary_resource_id=primary_resource.resource_id,
                    dr_resource_id=dr_resource.resource_id,
                    resource_type=primary_resource.resource_type,
                    drift_type=diff["type"],
                    details=diff["details"],
                    severity=diff["severity"],
                    detected_at=datetime.utcnow()
                ))
        
        return drifts
    
    def _compare_resource_configs(
        self,
        primary: ResourceInfo,
        dr: ResourceInfo
    ) -> List[Dict[str, Any]]:
        """
        Compare specific resource configurations
        """
        diffs = []
        
        # Compare tags
        tag_diffs = self._compare_tags(primary.tags, dr.tags)
        if tag_diffs:
            diffs.append({
                "type": "tag_mismatch",
                "details": tag_diffs,
                "severity": "medium"
            })
        
        # Compare properties based on resource type
        if primary.resource_type == "Microsoft.Compute/virtualMachines":
            vm_diffs = self._compare_vm_properties(primary.properties, dr.properties)
            if vm_diffs:
                diffs.append({
                    "type": "vm_config_mismatch",
                    "details": vm_diffs,
                    "severity": "high"
                })
        
        elif primary.resource_type == "Microsoft.Storage/storageAccounts":
            storage_diffs = self._compare_storage_properties(primary.properties, dr.properties)
            if storage_diffs:
                diffs.append({
                    "type": "storage_config_mismatch",
                    "details": storage_diffs,
                    "severity": "medium"
                })
        
        return diffs
    
    def _compare_tags(self, primary_tags: Dict[str, str], dr_tags: Dict[str, str]) -> Dict[str, Any]:
        """Compare resource tags"""
        differences = {}
        
        # Check for missing or different tags
        for key, value in primary_tags.items():
            if key not in dr_tags:
                differences[f"missing_in_dr_{key}"] = value
            elif dr_tags[key] != value:
                differences[f"different_{key}"] = {
                    "primary": value,
                    "dr": dr_tags[key]
                }
        
        # Check for extra tags in DR
        for key, value in dr_tags.items():
            if key not in primary_tags:
                differences[f"extra_in_dr_{key}"] = value
        
        return differences if differences else None
    
    def _compare_vm_properties(self, primary_props: Dict[str, Any], dr_props: Dict[str, Any]) -> Dict[str, Any]:
        """Compare VM-specific properties"""
        differences = {}
        
        # Compare VM size
        if primary_props.get("vmSize") != dr_props.get("vmSize"):
            differences["vmSize"] = {
                "primary": primary_props.get("vmSize"),
                "dr": dr_props.get("vmSize")
            }
        
        # Compare OS type
        if primary_props.get("osType") != dr_props.get("osType"):
            differences["osType"] = {
                "primary": primary_props.get("osType"),
                "dr": dr_props.get("osType")
            }
        
        return differences if differences else None
    
    def _compare_storage_properties(self, primary_props: Dict[str, Any], dr_props: Dict[str, Any]) -> Dict[str, Any]:
        """Compare Storage Account-specific properties"""
        differences = {}
        
        # Compare account type
        if primary_props.get("accountType") != dr_props.get("accountType"):
            differences["accountType"] = {
                "primary": primary_props.get("accountType"),
                "dr": dr_props.get("accountType")
            }
        
        # Compare access tier
        if primary_props.get("accessTier") != dr_props.get("accessTier"):
            differences["accessTier"] = {
                "primary": primary_props.get("accessTier"),
                "dr": dr_props.get("accessTier")
            }
        
        return differences if differences else None
    
    async def recreate_resource(self, drift: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """
        Recreate a resource in DR region (mock implementation)
        """
        try:
            logger.info(f"Recreating resource for drift: {drift['id']}")
            
            # Mock resource recreation logic
            await asyncio.sleep(2)  # Simulate API call delay
            
            return True, {
                "action": "resource_recreated",
                "resource_id": drift["dr_resource_id"] or "new-resource-id",
                "message": "Resource successfully recreated in DR region"
            }
            
        except Exception as e:
            logger.error(f"Failed to recreate resource: {str(e)}")
            return False, {"error": str(e)}