from fastapi import FastAPI, APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from enum import Enum
import os
import logging
import uuid
import asyncio
import json

# Import our services
from services.azure_auth import AzureAuthenticator
from services.azure_monitor import AzureResourceMonitor
from services.notification_service import NotificationService
from services.comparison_engine import ConfigurationComparison
from services.audit_service import AuditService

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create the main app
app = FastAPI(
    title="Azure DR Validation and Monitoring API",
    description="Comprehensive Azure resource monitoring and DR validation system",
    version="1.0.0"
)

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Enums
class ResourceType(str, Enum):
    VIRTUAL_MACHINE = "Microsoft.Compute/virtualMachines"
    STORAGE_ACCOUNT = "Microsoft.Storage/storageAccounts"
    NETWORK = "Microsoft.Network/virtualNetworks"
    APP_SERVICE = "Microsoft.Web/sites"
    SQL_DATABASE = "Microsoft.Sql/servers"
    ALL = "all"

class AlertSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class ComparisonStatus(str, Enum):
    SYNCED = "synced"
    DRIFT_DETECTED = "drift_detected"
    FAILED = "failed"

# Pydantic Models
class ResourceInfo(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    resource_id: str
    resource_type: str
    name: str
    location: str
    resource_group: str
    tags: Dict[str, str] = Field(default_factory=dict)
    properties: Dict[str, Any] = Field(default_factory=dict)
    last_scanned: datetime = Field(default_factory=datetime.utcnow)
    region_type: str  # "primary" or "dr"

class ConfigurationDrift(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    primary_resource_id: str
    dr_resource_id: str
    resource_type: str
    drift_type: str
    details: Dict[str, Any]
    severity: AlertSeverity
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    resolved: bool = False
    resolved_at: Optional[datetime] = None

class SyncJob(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    job_type: str  # "scheduled" or "manual"
    resource_types: List[ResourceType]
    status: ComparisonStatus
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    resources_scanned: int = 0
    drifts_detected: int = 0
    errors: List[str] = Field(default_factory=list)

class AlertConfig(BaseModel):
    email_enabled: bool = True
    pagerduty_enabled: bool = True
    email_recipients: List[str] = Field(default_factory=list)
    alert_threshold: AlertSeverity = AlertSeverity.MEDIUM

class ManualScanRequest(BaseModel):
    resource_types: List[ResourceType]
    primary_region: str = "eastus"
    dr_region: str = "westus2"

class SelfHealingAction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    drift_id: str
    action_type: str  # "config_sync", "resource_recreation", "notification_only"
    status: str  # "pending", "in_progress", "completed", "failed"
    details: Dict[str, Any]
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

# Global services
azure_auth: Optional[AzureAuthenticator] = None
azure_monitor: Optional[AzureResourceMonitor] = None
notification_service: Optional[NotificationService] = None
comparison_engine: Optional[ConfigurationComparison] = None
audit_service: Optional[AuditService] = None

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global azure_auth, azure_monitor, notification_service, comparison_engine, audit_service
    
    try:
        logger.info("Initializing Azure DR Validation API...")
        
        # Initialize Azure authentication
        azure_auth = AzureAuthenticator()
        azure_monitor = AzureResourceMonitor(azure_auth)
        
        # Initialize notification service
        notification_service = NotificationService()
        
        # Initialize comparison engine
        comparison_engine = ConfigurationComparison()
        
        # Initialize audit service
        audit_service = AuditService(db)
        
        logger.info("Azure DR Validation API initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize services: {str(e)}")
        raise

# Dashboard endpoints
@api_router.get("/dashboard/overview")
async def get_dashboard_overview():
    """Get comprehensive dashboard overview"""
    try:
        # Get total resources
        total_resources = await db.resources.count_documents({})
        
        # Get active drifts
        active_drifts = await db.drifts.count_documents({"resolved": False})
        
        # Get recent sync jobs
        recent_jobs = await db.sync_jobs.find().sort("started_at", -1).limit(5).to_list(5)
        
        # Get drift breakdown by severity
        drift_pipeline = [
            {"$match": {"resolved": False}},
            {"$group": {"_id": "$severity", "count": {"$sum": 1}}}
        ]
        drift_breakdown = {}
        async for result in db.drifts.aggregate(drift_pipeline):
            drift_breakdown[result["_id"]] = result["count"]
        
        return {
            "total_resources": total_resources,
            "active_drifts": active_drifts,
            "recent_jobs": [SyncJob(**job) for job in recent_jobs],
            "drift_breakdown": drift_breakdown,
            "last_updated": datetime.utcnow()
        }
        
    except Exception as e:
        logger.error(f"Error fetching dashboard overview: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch dashboard data")

@api_router.get("/resources", response_model=List[ResourceInfo])
async def get_resources(
    resource_type: Optional[ResourceType] = None,
    region_type: Optional[str] = None,
    limit: int = 100
):
    """Get resources with optional filtering"""
    try:
        query = {}
        if resource_type and resource_type != ResourceType.ALL:
            query["resource_type"] = resource_type.value
        if region_type:
            query["region_type"] = region_type
            
        resources = await db.resources.find(query).limit(limit).to_list(limit)
        return [ResourceInfo(**resource) for resource in resources]
        
    except Exception as e:
        logger.error(f"Error fetching resources: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch resources")

@api_router.get("/drifts", response_model=List[ConfigurationDrift])
async def get_drifts(
    resolved: Optional[bool] = None,
    severity: Optional[AlertSeverity] = None,
    limit: int = 100
):
    """Get configuration drifts with optional filtering"""
    try:
        query = {}
        if resolved is not None:
            query["resolved"] = resolved
        if severity:
            query["severity"] = severity.value
            
        drifts = await db.drifts.find(query).sort("detected_at", -1).limit(limit).to_list(limit)
        return [ConfigurationDrift(**drift) for drift in drifts]
        
    except Exception as e:
        logger.error(f"Error fetching drifts: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch drifts")

@api_router.post("/scan/manual")
async def trigger_manual_scan(
    scan_request: ManualScanRequest,
    background_tasks: BackgroundTasks
):
    """Trigger manual resource scan"""
    try:
        # Create sync job record
        sync_job = SyncJob(
            job_type="manual",
            resource_types=scan_request.resource_types,
            status=ComparisonStatus.SYNCED
        )
        
        # Store job in database
        await db.sync_jobs.insert_one(sync_job.dict())
        
        # Start background scan
        background_tasks.add_task(
            perform_resource_scan,
            sync_job.id,
            scan_request.resource_types,
            scan_request.primary_region,
            scan_request.dr_region
        )
        
        await audit_service.log_action(
            action_type="manual_scan_triggered",
            resource_id="system",
            details={
                "resource_types": [rt.value for rt in scan_request.resource_types],
                "regions": [scan_request.primary_region, scan_request.dr_region]
            }
        )
        
        return {
            "message": "Manual scan initiated successfully",
            "job_id": sync_job.id,
            "status": "started"
        }
        
    except Exception as e:
        logger.error(f"Error triggering manual scan: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to trigger manual scan")

@api_router.post("/drifts/{drift_id}/resolve")
async def resolve_drift(drift_id: str):
    """Mark a drift as resolved"""
    try:
        result = await db.drifts.update_one(
            {"id": drift_id},
            {
                "$set": {
                    "resolved": True,
                    "resolved_at": datetime.utcnow()
                }
            }
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Drift not found")
        
        await audit_service.log_action(
            action_type="drift_resolved",
            resource_id=drift_id,
            details={"resolved_by": "manual"}
        )
        
        return {"message": "Drift marked as resolved"}
        
    except Exception as e:
        logger.error(f"Error resolving drift: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to resolve drift")

@api_router.post("/healing/trigger/{drift_id}")
async def trigger_self_healing(
    drift_id: str,
    action_type: str,  # "config_sync", "resource_recreation", "notification_only"
    background_tasks: BackgroundTasks
):
    """Trigger self-healing action for a specific drift"""
    try:
        # Get the drift
        drift = await db.drifts.find_one({"id": drift_id})
        if not drift:
            raise HTTPException(status_code=404, detail="Drift not found")
        
        # Create healing action record
        healing_action = SelfHealingAction(
            drift_id=drift_id,
            action_type=action_type,
            status="pending",
            details={"initiated_by": "manual"}
        )
        
        await db.healing_actions.insert_one(healing_action.dict())
        
        # Start background healing process
        background_tasks.add_task(
            perform_self_healing,
            healing_action.id,
            drift_id,
            action_type
        )
        
        return {
            "message": "Self-healing action initiated",
            "action_id": healing_action.id,
            "status": "pending"
        }
        
    except Exception as e:
        logger.error(f"Error triggering self-healing: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to trigger self-healing")

@api_router.get("/jobs", response_model=List[SyncJob])
async def get_sync_jobs(limit: int = 50):
    """Get sync job history"""
    try:
        jobs = await db.sync_jobs.find().sort("started_at", -1).limit(limit).to_list(limit)
        return [SyncJob(**job) for job in jobs]
        
    except Exception as e:
        logger.error(f"Error fetching sync jobs: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch sync jobs")

@api_router.get("/audit/logs")
async def get_audit_logs(
    limit: int = 100,
    action_type: Optional[str] = None
):
    """Get audit logs"""
    try:
        return await audit_service.get_audit_logs(limit=limit, action_type=action_type)
        
    except Exception as e:
        logger.error(f"Error fetching audit logs: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch audit logs")

# Background task functions
async def perform_resource_scan(
    job_id: str,
    resource_types: List[ResourceType],
    primary_region: str,
    dr_region: str
):
    """Perform resource scan in background"""
    try:
        logger.info(f"Starting resource scan job {job_id}")
        
        # Update job status
        await db.sync_jobs.update_one(
            {"id": job_id},
            {"$set": {"status": "in_progress"}}
        )
        
        resources_scanned = 0
        drifts_detected = 0
        errors = []
        
        # Scan resources for each type
        for resource_type in resource_types:
            try:
                if resource_type == ResourceType.ALL:
                    # Scan all resource types
                    all_types = [ResourceType.VIRTUAL_MACHINE, ResourceType.STORAGE_ACCOUNT, 
                               ResourceType.NETWORK, ResourceType.APP_SERVICE, ResourceType.SQL_DATABASE]
                    for rt in all_types:
                        scan_result = await azure_monitor.scan_resources_by_type(
                            rt.value, primary_region, dr_region
                        )
                        resources_scanned += scan_result.get("resources_scanned", 0)
                        drifts_detected += scan_result.get("drifts_detected", 0)
                else:
                    scan_result = await azure_monitor.scan_resources_by_type(
                        resource_type.value, primary_region, dr_region
                    )
                    resources_scanned += scan_result.get("resources_scanned", 0)
                    drifts_detected += scan_result.get("drifts_detected", 0)
                    
            except Exception as scan_error:
                error_msg = f"Failed to scan {resource_type.value}: {str(scan_error)}"
                errors.append(error_msg)
                logger.error(error_msg)
        
        # Update job completion
        await db.sync_jobs.update_one(
            {"id": job_id},
            {
                "$set": {
                    "status": ComparisonStatus.DRIFT_DETECTED.value if drifts_detected > 0 else ComparisonStatus.SYNCED.value,
                    "completed_at": datetime.utcnow(),
                    "resources_scanned": resources_scanned,
                    "drifts_detected": drifts_detected,
                    "errors": errors
                }
            }
        )
        
        logger.info(f"Resource scan job {job_id} completed. Resources scanned: {resources_scanned}, Drifts detected: {drifts_detected}")
        
    except Exception as e:
        logger.error(f"Error in resource scan job {job_id}: {str(e)}")
        await db.sync_jobs.update_one(
            {"id": job_id},
            {
                "$set": {
                    "status": ComparisonStatus.FAILED.value,
                    "completed_at": datetime.utcnow(),
                    "errors": [str(e)]
                }
            }
        )

async def perform_self_healing(action_id: str, drift_id: str, action_type: str):
    """Perform self-healing action in background"""
    try:
        logger.info(f"Starting self-healing action {action_id} for drift {drift_id}")
        
        # Update action status
        await db.healing_actions.update_one(
            {"id": action_id},
            {"$set": {"status": "in_progress"}}
        )
        
        # Get drift details
        drift = await db.drifts.find_one({"id": drift_id})
        if not drift:
            raise Exception("Drift not found")
        
        success = False
        details = {}
        
        if action_type == "config_sync":
            # Implement configuration synchronization
            success, details = await comparison_engine.sync_configuration(drift)
        elif action_type == "resource_recreation":
            # Implement resource recreation
            success, details = await azure_monitor.recreate_resource(drift)
        elif action_type == "notification_only":
            # Send notification only
            await notification_service.send_drift_alert(drift)
            success = True
            details = {"notification_sent": True}
        
        # Update action completion
        await db.healing_actions.update_one(
            {"id": action_id},
            {
                "$set": {
                    "status": "completed" if success else "failed",
                    "completed_at": datetime.utcnow(),
                    "details": details
                }
            }
        )
        
        # If successful, mark drift as resolved
        if success and action_type != "notification_only":
            await db.drifts.update_one(
                {"id": drift_id},
                {
                    "$set": {
                        "resolved": True,
                        "resolved_at": datetime.utcnow()
                    }
                }
            )
        
        logger.info(f"Self-healing action {action_id} completed successfully: {success}")
        
    except Exception as e:
        logger.error(f"Error in self-healing action {action_id}: {str(e)}")
        await db.healing_actions.update_one(
            {"id": action_id},
            {
                "$set": {
                    "status": "failed",
                    "completed_at": datetime.utcnow(),
                    "details": {"error": str(e)}
                }
            }
        )

# Include the router in the main app
app.include_router(api_router)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()