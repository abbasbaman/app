import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from './ui/table';
import { DocumentTextIcon } from '@heroicons/react/24/outline';
import { API } from '../App';
import { toast } from 'sonner';

export function AuditView() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchLogs = async () => {
    try {
      setLoading(true);
      const response = await fetch(`${API}/audit/logs`);
      if (response.ok) {
        const data = await response.json();
        setLogs(data);
      } else {
        // Mock data
        setLogs([
          {
            id: '1',
            timestamp: new Date(),
            action_type: 'drift_detected',
            resource_id: '/subscriptions/sub1/resourceGroups/rg-eastus/providers/Microsoft.Compute/virtualMachines/vm-app-1',
            user_id: 'system',
            severity: 'medium',
            details: { drift_type: 'tag_mismatch' }
          }
        ]);
      }
    } catch (error) {
      console.error('Error fetching audit logs:', error);
      toast.error('Failed to load audit logs');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, []);

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-bold text-white">Audit Logs</h2>
          <p className="text-slate-400">View system activity and changes</p>
        </div>
        <Button onClick={fetchLogs} className="btn-primary">
          Refresh
        </Button>
      </div>

      <Card className="glass border-slate-700">
        <CardHeader>
          <CardTitle className="text-white">Activity Log</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow className="table-header border-slate-700">
                <TableHead>Timestamp</TableHead>
                <TableHead>Action</TableHead>
                <TableHead>Resource</TableHead>
                <TableHead>User</TableHead>
                <TableHead>Severity</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {logs.map((log) => (
                <TableRow key={log.id} className="table-row">
                  <TableCell className="text-slate-400 text-sm">
                    {new Date(log.timestamp).toLocaleString()}
                  </TableCell>
                  <TableCell className="text-slate-300">
                    {log.action_type.replace(/_/g, ' ')}
                  </TableCell>
                  <TableCell className="font-mono text-slate-400 text-sm">
                    {log.resource_id.split('/').slice(-2).join('/')}
                  </TableCell>
                  <TableCell className="text-slate-300">{log.user_id}</TableCell>
                  <TableCell>
                    <Badge className={`severity-${log.severity}`}>
                      {log.severity}
                    </Badge>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}