import logging
import asyncio
from typing import Dict, Any, List, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)

class ConfigurationComparison:
    """
    Service for comparing and synchronizing configurations between primary and DR resources
    """
    
    def __init__(self):
        self.sync_strategies = {
            "tag_mismatch": self._sync_tags,
            "vm_config_mismatch": self._sync_vm_config,
            "storage_config_mismatch": self._sync_storage_config,
            "missing_dr_resource": self._create_missing_resource
        }
    
    async def sync_configuration(self, drift: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """
        Synchronize configuration based on drift type
        """
        try:
            drift_type = drift.get("drift_type", "")
            
            if drift_type not in self.sync_strategies:
                return False, {"error": f"No sync strategy available for drift type: {drift_type}"}
            
            # Execute appropriate sync strategy
            sync_func = self.sync_strategies[drift_type]
            success, details = await sync_func(drift)
            
            if success:
                logger.info(f"Configuration sync successful for drift {drift.get('id', 'unknown')}")
            else:
                logger.error(f"Configuration sync failed for drift {drift.get('id', 'unknown')}: {details}")
            
            return success, details
            
        except Exception as e:
            logger.error(f"Error in configuration sync: {str(e)}")
            return False, {"error": str(e)}
    
    async def _sync_tags(self, drift: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """
        Synchronize resource tags between primary and DR
        """
        try:
            logger.info(f"Syncing tags for drift: {drift.get('id')}")
            
            # Simulate API call delay
            await asyncio.sleep(1)
            
            # Mock implementation - in reality, this would use Azure SDK
            # to update the DR resource tags to match the primary resource
            
            drift_details = drift.get("details", {})
            synced_tags = []
            
            # Process tag differences
            for key, value in drift_details.items():
                if key.startswith("missing_in_dr_"):
                    tag_name = key.replace("missing_in_dr_", "")
                    synced_tags.append(f"Added tag '{tag_name}': '{value}' to DR resource")
                elif key.startswith("different_"):
                    tag_name = key.replace("different_", "")
                    if isinstance(value, dict) and "primary" in value:
                        synced_tags.append(f"Updated tag '{tag_name}' from '{value.get('dr')}' to '{value.get('primary')}'")
                elif key.startswith("extra_in_dr_"):
                    tag_name = key.replace("extra_in_dr_", "")
                    synced_tags.append(f"Removed extra tag '{tag_name}' from DR resource")
            
            return True, {
                "action": "tags_synchronized",
                "synced_tags": synced_tags,
                "primary_resource": drift.get("primary_resource_id"),
                "dr_resource": drift.get("dr_resource_id"),
                "sync_time": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return False, {"error": f"Failed to sync tags: {str(e)}"}
    
    async def _sync_vm_config(self, drift: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """
        Synchronize VM configuration between primary and DR
        """
        try:
            logger.info(f"Syncing VM configuration for drift: {drift.get('id')}")
            
            # Simulate API call delay
            await asyncio.sleep(2)
            
            drift_details = drift.get("details", {})
            config_changes = []
            
            # Process VM configuration differences
            if "vmSize" in drift_details:
                primary_size = drift_details["vmSize"]["primary"]
                config_changes.append(f"Updated VM size to '{primary_size}'")
            
            if "osType" in drift_details:
                primary_os = drift_details["osType"]["primary"]
                config_changes.append(f"Updated OS type to '{primary_os}'")
            
            # Note: In reality, changing VM size requires stopping the VM
            # This is a simplified implementation
            
            return True, {
                "action": "vm_config_synchronized",
                "config_changes": config_changes,
                "primary_resource": drift.get("primary_resource_id"),
                "dr_resource": drift.get("dr_resource_id"),
                "sync_time": datetime.utcnow().isoformat(),
                "note": "VM configuration sync may require resource restart"
            }
            
        except Exception as e:
            return False, {"error": f"Failed to sync VM config: {str(e)}"}
    
    async def _sync_storage_config(self, drift: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """
        Synchronize storage account configuration between primary and DR
        """
        try:
            logger.info(f"Syncing storage configuration for drift: {drift.get('id')}")
            
            # Simulate API call delay
            await asyncio.sleep(1)
            
            drift_details = drift.get("details", {})
            config_changes = []
            
            # Process storage configuration differences
            if "accountType" in drift_details:
                primary_type = drift_details["accountType"]["primary"]
                config_changes.append(f"Updated storage account type to '{primary_type}'")
            
            if "accessTier" in drift_details:
                primary_tier = drift_details["accessTier"]["primary"]
                config_changes.append(f"Updated access tier to '{primary_tier}'")
            
            return True, {
                "action": "storage_config_synchronized",
                "config_changes": config_changes,
                "primary_resource": drift.get("primary_resource_id"),
                "dr_resource": drift.get("dr_resource_id"),
                "sync_time": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return False, {"error": f"Failed to sync storage config: {str(e)}"}
    
    async def _create_missing_resource(self, drift: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """
        Create missing DR resource based on primary resource configuration
        """
        try:
            logger.info(f"Creating missing DR resource for drift: {drift.get('id')}")
            
            # Simulate resource creation delay
            await asyncio.sleep(3)
            
            # In reality, this would use Azure SDK to create the resource
            # based on the primary resource configuration
            
            primary_resource_id = drift.get("primary_resource_id", "")
            resource_type = drift.get("resource_type", "")
            
            # Extract resource name and create DR equivalent
            resource_name = primary_resource_id.split("/")[-1] if primary_resource_id else "unknown"
            dr_resource_name = f"{resource_name}-dr"
            
            # Generate mock DR resource ID
            dr_resource_id = primary_resource_id.replace("/eastus/", "/westus2/").replace(resource_name, dr_resource_name)
            
            return True, {
                "action": "dr_resource_created",
                "primary_resource": primary_resource_id,
                "created_dr_resource": dr_resource_id,
                "resource_type": resource_type,
                "creation_time": datetime.utcnow().isoformat(),
                "note": "New DR resource created based on primary resource configuration"
            }
            
        except Exception as e:
            return False, {"error": f"Failed to create missing DR resource: {str(e)}"}
    
    async def validate_configuration_sync(
        self,
        primary_resource_id: str,
        dr_resource_id: str
    ) -> Dict[str, Any]:
        """
        Validate that configuration sync was successful
        """
        try:
            logger.info(f"Validating configuration sync between {primary_resource_id} and {dr_resource_id}")
            
            # Simulate validation delay
            await asyncio.sleep(1)
            
            # Mock validation - in reality, this would query both resources
            # and compare their configurations
            
            validation_result = {
                "sync_validated": True,
                "primary_resource": primary_resource_id,
                "dr_resource": dr_resource_id,
                "validation_time": datetime.utcnow().isoformat(),
                "configuration_matches": True,
                "differences": []
            }
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Error validating configuration sync: {str(e)}")
            return {
                "sync_validated": False,
                "error": str(e),
                "validation_time": datetime.utcnow().isoformat()
            }
    
    def get_supported_drift_types(self) -> List[str]:
        """
        Get list of supported drift types that can be auto-remediated
        """
        return list(self.sync_strategies.keys())
    
    async def estimate_sync_impact(self, drift: Dict[str, Any]) -> Dict[str, Any]:
        """
        Estimate the impact and requirements for syncing a configuration drift
        """
        try:
            drift_type = drift.get("drift_type", "")
            resource_type = drift.get("resource_type", "")
            
            impact_assessment = {
                "drift_id": drift.get("id"),
                "drift_type": drift_type,
                "resource_type": resource_type,
                "estimated_duration": "Unknown",
                "requires_downtime": False,
                "impact_level": "Low",
                "prerequisites": [],
                "risks": []
            }
            
            # Assess impact based on drift type
            if drift_type == "tag_mismatch":
                impact_assessment.update({
                    "estimated_duration": "< 1 minute",
                    "requires_downtime": False,
                    "impact_level": "Low",
                    "risks": ["No significant risks"]
                })
            
            elif drift_type == "vm_config_mismatch":
                impact_assessment.update({
                    "estimated_duration": "5-15 minutes",
                    "requires_downtime": True,
                    "impact_level": "Medium",
                    "prerequisites": ["VM must be stopped"],
                    "risks": ["Temporary service interruption", "Configuration rollback may be needed"]
                })
            
            elif drift_type == "storage_config_mismatch":
                impact_assessment.update({
                    "estimated_duration": "2-5 minutes",
                    "requires_downtime": False,
                    "impact_level": "Low",
                    "risks": ["Brief service interruption possible"]
                })
            
            elif drift_type == "missing_dr_resource":
                impact_assessment.update({
                    "estimated_duration": "10-30 minutes",
                    "requires_downtime": False,
                    "impact_level": "High",
                    "prerequisites": ["Sufficient quota in DR region", "Network connectivity"],
                    "risks": ["Resource creation failure", "Additional costs", "Configuration complexity"]
                })
            
            return impact_assessment
            
        except Exception as e:
            logger.error(f"Error estimating sync impact: {str(e)}")
            return {"error": str(e)}