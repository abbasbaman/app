import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from './ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from './ui/dialog';
import { ExclamationTriangleIcon, WrenchScrewdriverIcon, CheckIcon } from '@heroicons/react/24/outline';
import { API } from '../App';
import { toast } from 'sonner';

export function DriftsView() {
  const [drifts, setDrifts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    resolved: 'false',
    severity: 'all'
  });
  const [selectedDrift, setSelectedDrift] = useState(null);

  const fetchDrifts = async () => {
    try {
      setLoading(true);
      const params = new URLSearchParams();
      if (filters.resolved !== 'all') {
        params.append('resolved', filters.resolved);
      }
      if (filters.severity !== 'all') {
        params.append('severity', filters.severity);
      }

      const response = await fetch(`${API}/drifts?${params}`);
      if (response.ok) {
        const data = await response.json();
        setDrifts(data);
      } else {
        // Mock data for development
        setDrifts([
          {
            id: '1',
            primary_resource_id: '/subscriptions/sub1/resourceGroups/rg-eastus/providers/Microsoft.Compute/virtualMachines/vm-app-1',
            dr_resource_id: '/subscriptions/sub1/resourceGroups/rg-westus2/providers/Microsoft.Compute/virtualMachines/vm-app-1',
            resource_type: 'Microsoft.Compute/virtualMachines',
            drift_type: 'tag_mismatch',
            severity: 'medium',
            detected_at: new Date(),
            resolved: false,
            details: {
              missing_in_dr_Owner: 'ops-team',
              different_Environment: {
                primary: 'production',
                dr: 'prod'
              }
            }
          },
          {
            id: '2',
            primary_resource_id: '/subscriptions/sub1/resourceGroups/rg-eastus/providers/Microsoft.Storage/storageAccounts/stappeast1',
            dr_resource_id: '',
            resource_type: 'Microsoft.Storage/storageAccounts',
            drift_type: 'missing_dr_resource',
            severity: 'high',
            detected_at: new Date(Date.now() - 3600000),
            resolved: false,
            details: {
              message: 'Resource stappeast1 exists in primary but not in DR region',
              primary_location: 'eastus'
            }
          }
        ]);
      }
    } catch (error) {
      console.error('Error fetching drifts:', error);
      toast.error('Failed to load drifts');
    } finally {
      setLoading(false);
    }
  };

  const resolveDrift = async (driftId) => {
    try {
      const response = await fetch(`${API}/drifts/${driftId}/resolve`, {
        method: 'POST'
      });
      
      if (response.ok) {
        toast.success('Drift marked as resolved');
        fetchDrifts(); // Refresh the list
      } else {
        toast.error('Failed to resolve drift');
      }
    } catch (error) {
      console.error('Error resolving drift:', error);
      toast.error('Error resolving drift');
    }
  };

  const triggerSelfHealing = async (driftId, actionType) => {
    try {
      const response = await fetch(`${API}/healing/trigger/${driftId}?action_type=${actionType}`, {
        method: 'POST'
      });
      
      if (response.ok) {
        toast.success(`Self-healing action (${actionType}) initiated`);
      } else {
        toast.error('Failed to trigger self-healing');
      }
    } catch (error) {
      console.error('Error triggering self-healing:', error);
      toast.error('Error triggering self-healing');
    }
  };

  useEffect(() => {
    fetchDrifts();
  }, [filters.resolved, filters.severity]);

  const getSeverityBadge = (severity) => {
    const variants = {
      critical: 'severity-critical',
      high: 'severity-high',
      medium: 'severity-medium',
      low: 'severity-low'
    };
    return variants[severity] || 'bg-gray-600';
  };

  const formatDriftType = (driftType) => {
    return driftType.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-bold text-white">Configuration Drifts</h2>
          <p className="text-slate-400">
            Monitor and resolve configuration discrepancies between regions
          </p>
        </div>
        <Button onClick={fetchDrifts} className="btn-primary">
          Refresh
        </Button>
      </div>

      {/* Filters */}
      <Card className="glass border-slate-700">
        <CardContent className="p-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="form-label">Status</label>
              <Select value={filters.resolved} onValueChange={(value) => 
                setFilters(prev => ({ ...prev, resolved: value }))
              }>
                <SelectTrigger className="form-input">
                  <SelectValue placeholder="Select status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="false">Active Drifts</SelectItem>
                  <SelectItem value="true">Resolved</SelectItem>
                  <SelectItem value="all">All</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div>
              <label className="form-label">Severity</label>
              <Select value={filters.severity} onValueChange={(value) => 
                setFilters(prev => ({ ...prev, severity: value }))
              }>
                <SelectTrigger className="form-input">
                  <SelectValue placeholder="Select severity" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Severities</SelectItem>
                  <SelectItem value="critical">Critical</SelectItem>
                  <SelectItem value="high">High</SelectItem>
                  <SelectItem value="medium">Medium</SelectItem>
                  <SelectItem value="low">Low</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Drifts Table */}
      <Card className="glass border-slate-700">
        <CardHeader>
          <CardTitle className="text-white">
            Drifts ({drifts.length})
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow className="table-header border-slate-700">
                  <TableHead>Resource</TableHead>
                  <TableHead>Drift Type</TableHead>
                  <TableHead>Severity</TableHead>
                  <TableHead>Detected</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {loading ? (
                  Array(5).fill(0).map((_, i) => (
                    <TableRow key={i}>
                      <TableCell><div className="skeleton h-4 w-32"></div></TableCell>
                      <TableCell><div className="skeleton h-4 w-24"></div></TableCell>
                      <TableCell><div className="skeleton h-4 w-16"></div></TableCell>
                      <TableCell><div className="skeleton h-4 w-20"></div></TableCell>
                      <TableCell><div className="skeleton h-4 w-16"></div></TableCell>
                      <TableCell><div className="skeleton h-4 w-24"></div></TableCell>
                    </TableRow>
                  ))
                ) : drifts.length > 0 ? (
                  drifts.map((drift) => (
                    <TableRow key={drift.id} className="table-row">
                      <TableCell>
                        <div>
                          <div className="font-medium text-white">
                            {drift.primary_resource_id.split('/').pop()}
                          </div>
                          <div className="text-sm text-slate-500">
                            {drift.resource_type.split('/')[1]}
                          </div>
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="text-slate-300">
                          {formatDriftType(drift.drift_type)}
                        </div>
                      </TableCell>
                      <TableCell>
                        <Badge className={`${getSeverityBadge(drift.severity)} text-white text-xs px-2 py-1`}>
                          {drift.severity.toUpperCase()}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <div className="text-slate-400 text-sm">
                          {new Date(drift.detected_at).toLocaleString()}
                        </div>
                      </TableCell>
                      <TableCell>
                        {drift.resolved ? (
                          <Badge className="status-synced">Resolved</Badge>
                        ) : (
                          <Badge className="status-drift">Active</Badge>
                        )}
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center space-x-2">
                          <Dialog>
                            <DialogTrigger asChild>
                              <Button
                                variant="outline"
                                size="sm"
                                className="btn-secondary"
                                onClick={() => setSelectedDrift(drift)}
                              >
                                View
                              </Button>
                            </DialogTrigger>
                            <DialogContent className="glass border-slate-700 text-white max-w-2xl">
                              <DialogHeader>
                                <DialogTitle>Drift Details</DialogTitle>
                              </DialogHeader>
                              {selectedDrift && (
                                <div className="space-y-4">
                                  <div>
                                    <h4 className="font-semibold text-slate-300 mb-2">Resource Information</h4>
                                    <div className="bg-slate-800/50 p-4 rounded-lg space-y-2">
                                      <p><span className="text-slate-400">Primary:</span> {selectedDrift.primary_resource_id}</p>
                                      <p><span className="text-slate-400">DR:</span> {selectedDrift.dr_resource_id || 'Not Found'}</p>
                                      <p><span className="text-slate-400">Type:</span> {selectedDrift.resource_type}</p>
                                    </div>
                                  </div>
                                  <div>
                                    <h4 className="font-semibold text-slate-300 mb-2">Drift Details</h4>
                                    <div className="bg-slate-800/50 p-4 rounded-lg">
                                      <pre className="text-sm text-slate-300 whitespace-pre-wrap">
                                        {JSON.stringify(selectedDrift.details, null, 2)}
                                      </pre>
                                    </div>
                                  </div>
                                  <div className="flex space-x-2 pt-4">
                                    <Button
                                      onClick={() => triggerSelfHealing(selectedDrift.id, 'config_sync')}
                                      className="btn-primary"
                                      size="sm"
                                    >
                                      <WrenchScrewdriverIcon className="w-4 h-4 mr-2" />
                                      Auto-Fix
                                    </Button>
                                    <Button
                                      onClick={() => resolveDrift(selectedDrift.id)}
                                      className="btn-success"
                                      size="sm"
                                    >
                                      <CheckIcon className="w-4 h-4 mr-2" />
                                      Mark Resolved
                                    </Button>
                                  </div>
                                </div>
                              )}
                            </DialogContent>
                          </Dialog>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))
                ) : (
                  <TableRow>
                    <TableCell colSpan={6} className="text-center py-8">
                      <div className="text-slate-500">No drifts found</div>
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}