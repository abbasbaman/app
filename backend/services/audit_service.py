import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from motor.motor_asyncio import AsyncIOMotorDatabase
import uuid

logger = logging.getLogger(__name__)

class AuditService:
    """
    Service for logging and managing audit trails of all DR monitoring activities
    """
    
    def __init__(self, database: AsyncIOMotorDatabase):
        self.db = database
    
    async def log_action(
        self,
        action_type: str,
        resource_id: str,
        details: Dict[str, Any] = None,
        user_id: str = "system",
        severity: str = "info"
    ) -> str:
        """
        Log an audit action
        """
        try:
            audit_entry = {
                "id": str(uuid.uuid4()),
                "timestamp": datetime.utcnow(),
                "action_type": action_type,
                "resource_id": resource_id,
                "user_id": user_id,
                "severity": severity,
                "details": details or {},
                "session_id": None  # Could be added for user session tracking
            }
            
            # Store in database
            await self.db.audit_logs.insert_one(audit_entry)
            
            logger.info(f"Audit log created: {action_type} for resource {resource_id}")
            return audit_entry["id"]
            
        except Exception as e:
            logger.error(f"Failed to create audit log: {str(e)}")
            raise
    
    async def get_audit_logs(
        self,
        limit: int = 100,
        action_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        user_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve audit logs with optional filtering
        """
        try:
            # Build query filter
            query = {}
            
            if action_type:
                query["action_type"] = action_type
            
            if resource_id:
                query["resource_id"] = resource_id
            
            if user_id:
                query["user_id"] = user_id
            
            if start_date or end_date:
                date_filter = {}
                if start_date:
                    date_filter["$gte"] = start_date
                if end_date:
                    date_filter["$lte"] = end_date
                query["timestamp"] = date_filter
            
            # Retrieve logs
            cursor = self.db.audit_logs.find(query).sort("timestamp", -1).limit(limit)
            logs = await cursor.to_list(length=limit)
            
            return logs
            
        except Exception as e:
            logger.error(f"Failed to retrieve audit logs: {str(e)}")
            raise
    
    async def log_drift_detection(
        self,
        drift_id: str,
        primary_resource_id: str,
        dr_resource_id: str,
        drift_type: str,
        severity: str,
        details: Dict[str, Any]
    ) -> str:
        """
        Log configuration drift detection
        """
        return await self.log_action(
            action_type="drift_detected",
            resource_id=primary_resource_id,
            details={
                "drift_id": drift_id,
                "primary_resource_id": primary_resource_id,
                "dr_resource_id": dr_resource_id,
                "drift_type": drift_type,
                "drift_severity": severity,
                "drift_details": details
            },
            severity=severity
        )
    
    async def log_sync_job(
        self,
        job_id: str,
        job_type: str,
        resource_types: List[str],
        regions: List[str],
        status: str,
        results: Dict[str, Any] = None
    ) -> str:
        """
        Log sync job execution
        """
        return await self.log_action(
            action_type="sync_job_executed",
            resource_id=job_id,
            details={
                "job_id": job_id,
                "job_type": job_type,
                "resource_types": resource_types,
                "regions": regions,
                "status": status,
                "results": results or {}
            },
            severity="info" if status == "completed" else "warning"
        )
    
    async def log_healing_action(
        self,
        action_id: str,
        drift_id: str,
        action_type: str,
        status: str,
        details: Dict[str, Any] = None
    ) -> str:
        """
        Log self-healing action
        """
        return await self.log_action(
            action_type="self_healing_executed",
            resource_id=drift_id,
            details={
                "action_id": action_id,
                "drift_id": drift_id,
                "healing_action_type": action_type,
                "status": status,
                "action_details": details or {}
            },
            severity="info" if status == "completed" else "warning"
        )
    
    async def log_notification_sent(
        self,
        drift_id: str,
        notification_type: str,
        recipients: List[str],
        success: bool,
        details: Dict[str, Any] = None
    ) -> str:
        """
        Log notification sending
        """
        return await self.log_action(
            action_type="notification_sent",
            resource_id=drift_id,
            details={
                "drift_id": drift_id,
                "notification_type": notification_type,
                "recipients": recipients,
                "success": success,
                "notification_details": details or {}
            },
            severity="info" if success else "warning"
        )
    
    async def get_resource_audit_history(
        self,
        resource_id: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get audit history for a specific resource
        """
        try:
            cursor = self.db.audit_logs.find(
                {"resource_id": resource_id}
            ).sort("timestamp", -1).limit(limit)
            
            return await cursor.to_list(length=limit)
            
        except Exception as e:
            logger.error(f"Failed to retrieve resource audit history: {str(e)}")
            raise
    
    async def get_audit_statistics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get audit statistics for reporting
        """
        try:
            # Build date filter
            date_filter = {}
            if start_date:
                date_filter["$gte"] = start_date
            if end_date:
                date_filter["$lte"] = end_date
            
            match_stage = {}
            if date_filter:
                match_stage["timestamp"] = date_filter
            
            # Aggregation pipeline
            pipeline = []
            
            if match_stage:
                pipeline.append({"$match": match_stage})
            
            # Group by action type
            pipeline.extend([
                {
                    "$group": {
                        "_id": "$action_type",
                        "count": {"$sum": 1},
                        "latest": {"$max": "$timestamp"}
                    }
                },
                {"$sort": {"count": -1}}
            ])
            
            action_stats = []
            async for result in self.db.audit_logs.aggregate(pipeline):
                action_stats.append({
                    "action_type": result["_id"],
                    "count": result["count"],
                    "latest": result["latest"]
                })
            
            # Get total count
            total_query = {"timestamp": date_filter} if date_filter else {}
            total_count = await self.db.audit_logs.count_documents(total_query)
            
            # Get severity breakdown
            severity_pipeline = []
            if match_stage:
                severity_pipeline.append({"$match": match_stage})
            
            severity_pipeline.extend([
                {
                    "$group": {
                        "_id": "$severity",
                        "count": {"$sum": 1}
                    }
                }
            ])
            
            severity_stats = []
            async for result in self.db.audit_logs.aggregate(severity_pipeline):
                severity_stats.append({
                    "severity": result["_id"],
                    "count": result["count"]
                })
            
            return {
                "total_entries": total_count,
                "action_breakdown": action_stats,
                "severity_breakdown": severity_stats,
                "period": {
                    "start_date": start_date.isoformat() if start_date else None,
                    "end_date": end_date.isoformat() if end_date else None
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to get audit statistics: {str(e)}")
            raise
    
    async def cleanup_old_logs(self, days_to_keep: int = 365) -> int:
        """
        Clean up old audit logs to manage storage
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
            
            result = await self.db.audit_logs.delete_many({
                "timestamp": {"$lt": cutoff_date}
            })
            
            deleted_count = result.deleted_count
            logger.info(f"Cleaned up {deleted_count} old audit log entries")
            
            return deleted_count
            
        except Exception as e:
            logger.error(f"Failed to cleanup old audit logs: {str(e)}")
            raise
    
    async def export_audit_logs(
        self,
        start_date: datetime,
        end_date: datetime,
        format: str = "json"
    ) -> Dict[str, Any]:
        """
        Export audit logs for compliance reporting
        """
        try:
            query = {
                "timestamp": {
                    "$gte": start_date,
                    "$lte": end_date
                }
            }
            
            cursor = self.db.audit_logs.find(query).sort("timestamp", 1)
            logs = await cursor.to_list(length=None)
            
            export_data = {
                "export_info": {
                    "generated_at": datetime.utcnow().isoformat(),
                    "period": {
                        "start_date": start_date.isoformat(),
                        "end_date": end_date.isoformat()
                    },
                    "format": format,
                    "total_entries": len(logs)
                },
                "audit_logs": logs
            }
            
            logger.info(f"Exported {len(logs)} audit log entries for period {start_date} to {end_date}")
            
            return export_data
            
        except Exception as e:
            logger.error(f"Failed to export audit logs: {str(e)}")
            raise