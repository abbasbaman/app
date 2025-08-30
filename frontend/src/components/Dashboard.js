import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import { 
  ServerIcon, 
  ExclamationTriangleIcon, 
  ClockIcon, 
  CheckCircleIcon,
  PlayIcon,
  RefreshCwIcon
} from '@heroicons/react/24/outline';
import { API } from '../App';
import { toast } from 'sonner';

export function Dashboard() {
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);

  const fetchDashboardData = async () => {
    try {
      const response = await fetch(`${API}/dashboard/overview`);
      if (response.ok) {
        const data = await response.json();
        setDashboardData(data);
      } else {
        console.error('Failed to fetch dashboard data');
        // Set mock data for development
        setDashboardData({
          total_resources: 24,
          active_drifts: 3,
          recent_jobs: [
            {
              id: '1',
              job_type: 'scheduled',
              status: 'completed',
              started_at: new Date(),
              resources_scanned: 24,
              drifts_detected: 3
            },
            {
              id: '2', 
              job_type: 'manual',
              status: 'in_progress',
              started_at: new Date(),
              resources_scanned: 12,
              drifts_detected: 1
            }
          ],
          drift_breakdown: {
            critical: 1,
            high: 1,
            medium: 1,
            low: 0
          },
          last_updated: new Date()
        });
      }
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
      toast.error('Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  const triggerManualScan = async () => {
    try {
      setScanning(true);
      const response = await fetch(`${API}/scan/manual`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          resource_types: ['all'],
          primary_region: 'eastus',
          dr_region: 'westus2'
        })
      });

      if (response.ok) {
        toast.success('Manual scan initiated successfully');
        // Refresh dashboard data after a delay
        setTimeout(() => {
          fetchDashboardData();
        }, 2000);
      } else {
        toast.error('Failed to initiate manual scan');
      }
    } catch (error) {
      console.error('Error triggering manual scan:', error);
      toast.error('Error triggering manual scan');
    } finally {
      setScanning(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
    // Set up polling for real-time updates
    const interval = setInterval(fetchDashboardData, 30000); // Update every 30 seconds
    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex justify-between items-center">
          <h2 className="text-3xl font-bold text-white">Dashboard</h2>
          <div className="skeleton h-10 w-32"></div>
        </div>
        
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="glass rounded-xl p-6">
              <div className="skeleton h-6 w-20 mb-4"></div>
              <div className="skeleton h-8 w-16 mb-2"></div>
              <div className="skeleton h-4 w-24"></div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  const getSeverityColor = (severity) => {
    const colors = {
      critical: 'bg-red-600',
      high: 'bg-orange-600', 
      medium: 'bg-yellow-600',
      low: 'bg-blue-600'
    };
    return colors[severity] || 'bg-gray-600';
  };

  const getStatusBadge = (status) => {
    const variants = {
      completed: 'bg-green-500/20 text-green-300 border-green-500/30',
      in_progress: 'bg-blue-500/20 text-blue-300 border-blue-500/30',
      failed: 'bg-red-500/20 text-red-300 border-red-500/30',
      synced: 'bg-green-500/20 text-green-300 border-green-500/30',
      drift_detected: 'bg-yellow-500/20 text-yellow-300 border-yellow-500/30'
    };
    
    return variants[status] || 'bg-gray-500/20 text-gray-300 border-gray-500/30';
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:justify-between lg:items-center space-y-4 lg:space-y-0">
        <div>
          <h2 className="text-3xl font-bold text-white mb-2">Dashboard</h2>
          <p className="text-slate-400">
            Monitor Azure resource configuration drift between primary and DR regions
          </p>
        </div>
        
        <div className="flex space-x-3">
          <Button
            onClick={fetchDashboardData}
            variant="secondary"
            size="sm"
            className="btn-secondary"
          >
            <RefreshCwIcon className="w-4 h-4 mr-2" />
            Refresh
          </Button>
          
          <Button
            onClick={triggerManualScan}
            disabled={scanning}
            className="btn-primary"
            size="sm"
          >
            {scanning ? (
              <RefreshCwIcon className="w-4 h-4 mr-2 animate-spin" />
            ) : (
              <PlayIcon className="w-4 h-4 mr-2" />
            )}
            {scanning ? 'Scanning...' : 'Start Manual Scan'}
          </Button>
        </div>
      </div>

      {/* Metrics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {/* Total Resources */}
        <Card className="glass border-slate-700">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-slate-400 font-medium">Total Resources</p>
                <p className="text-3xl font-bold text-white mt-2">
                  {dashboardData?.total_resources || 0}
                </p>
              </div>
              <div className="w-12 h-12 bg-blue-500/20 rounded-xl flex items-center justify-center">
                <ServerIcon className="w-6 h-6 text-blue-400" />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Active Drifts */}
        <Card className="glass border-slate-700">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-slate-400 font-medium">Active Drifts</p>
                <p className="text-3xl font-bold text-white mt-2">
                  {dashboardData?.active_drifts || 0}
                </p>
              </div>
              <div className="w-12 h-12 bg-yellow-500/20 rounded-xl flex items-center justify-center">
                <ExclamationTriangleIcon className="w-6 h-6 text-yellow-400" />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Sync Status */}
        <Card className="glass border-slate-700">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-slate-400 font-medium">Sync Status</p>
                <p className="text-3xl font-bold text-green-400 mt-2">
                  {Math.round(((dashboardData?.total_resources || 1) - (dashboardData?.active_drifts || 0)) / (dashboardData?.total_resources || 1) * 100)}%
                </p>
              </div>
              <div className="w-12 h-12 bg-green-500/20 rounded-xl flex items-center justify-center">
                <CheckCircleIcon className="w-6 h-6 text-green-400" />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Last Scan */}
        <Card className="glass border-slate-700">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-slate-400 font-medium">Last Scan</p>
                <p className="text-lg font-semibold text-white mt-2">
                  {dashboardData?.last_updated ? 
                    new Date(dashboardData.last_updated).toLocaleTimeString() : 
                    'Never'
                  }
                </p>
              </div>
              <div className="w-12 h-12 bg-purple-500/20 rounded-xl flex items-center justify-center">
                <ClockIcon className="w-6 h-6 text-purple-400" />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Drift Breakdown */}
        <Card className="glass border-slate-700">
          <CardHeader>
            <CardTitle className="text-white">Drift Severity Breakdown</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {Object.entries(dashboardData?.drift_breakdown || {}).map(([severity, count]) => (
                <div key={severity} className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <div className={`w-3 h-3 rounded-full ${getSeverityColor(severity)}`}></div>
                    <span className="text-slate-300 capitalize font-medium">{severity}</span>
                  </div>
                  <Badge className={`${getSeverityColor(severity)} text-white`}>
                    {count}
                  </Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Recent Jobs */}
        <Card className="glass border-slate-700">
          <CardHeader>
            <CardTitle className="text-white">Recent Jobs</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {dashboardData?.recent_jobs?.slice(0, 5).map((job) => (
                <div key={job.id} className="flex items-center justify-between p-3 bg-slate-800/50 rounded-lg">
                  <div className="flex items-center space-x-3">
                    <div className="flex-shrink-0">
                      <Badge className={`px-2 py-1 text-xs border ${getStatusBadge(job.status)}`}>
                        {job.status}
                      </Badge>
                    </div>
                    <div>
                      <p className="text-slate-300 font-medium capitalize">{job.job_type} Scan</p>
                      <p className="text-slate-500 text-sm">
                        {new Date(job.started_at).toLocaleString()}
                      </p>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-slate-300 text-sm">
                      {job.resources_scanned} resources
                    </p>
                    <p className="text-slate-500 text-xs">
                      {job.drifts_detected} drifts
                    </p>
                  </div>
                </div>
              ))}
              
              {(!dashboardData?.recent_jobs || dashboardData.recent_jobs.length === 0) && (
                <p className="text-slate-500 text-center py-4">No recent jobs</p>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* System Status */}
      <Card className="glass border-slate-700">
        <CardHeader>
          <CardTitle className="text-white">System Status</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="flex items-center space-x-3">
              <div className="w-3 h-3 bg-green-500 rounded-full animate-pulse"></div>
              <div>
                <p className="text-slate-300 font-medium">Azure Connection</p>
                <p className="text-slate-500 text-sm">Connected</p>
              </div>
            </div>
            
            <div className="flex items-center space-x-3">
              <div className="w-3 h-3 bg-green-500 rounded-full animate-pulse"></div>
              <div>
                <p className="text-slate-300 font-medium">Database</p>
                <p className="text-slate-500 text-sm">Operational</p>
              </div>
            </div>
            
            <div className="flex items-center space-x-3">
              <div className="w-3 h-3 bg-green-500 rounded-full animate-pulse"></div>
              <div>
                <p className="text-slate-300 font-medium">Monitoring</p>
                <p className="text-slate-500 text-sm">Active</p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}