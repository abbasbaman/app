import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from './ui/table';
import { ClockIcon } from '@heroicons/react/24/outline';
import { API } from '../App';
import { toast } from 'sonner';

export function JobsView() {
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchJobs = async () => {
    try {
      setLoading(true);
      const response = await fetch(`${API}/jobs`);
      if (response.ok) {
        const data = await response.json();
        setJobs(data);
      } else {
        // Mock data
        setJobs([
          {
            id: '1',
            job_type: 'scheduled',
            status: 'completed',
            started_at: new Date(),
            completed_at: new Date(),
            resources_scanned: 24,
            drifts_detected: 3,
            errors: []
          }
        ]);
      }
    } catch (error) {
      console.error('Error fetching jobs:', error);
      toast.error('Failed to load jobs');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchJobs();
  }, []);

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-bold text-white">Sync Jobs</h2>
          <p className="text-slate-400">View sync job history and status</p>
        </div>
        <Button onClick={fetchJobs} className="btn-primary">
          Refresh
        </Button>
      </div>

      <Card className="glass border-slate-700">
        <CardHeader>
          <CardTitle className="text-white">Job History</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow className="table-header border-slate-700">
                <TableHead>Job ID</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Started</TableHead>
                <TableHead>Duration</TableHead>
                <TableHead>Results</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {jobs.map((job) => (
                <TableRow key={job.id} className="table-row">
                  <TableCell className="font-mono text-slate-300">{job.id}</TableCell>
                  <TableCell className="capitalize text-slate-300">{job.job_type}</TableCell>
                  <TableCell>
                    <Badge className={job.status === 'completed' ? 'status-synced' : 'status-pending'}>
                      {job.status}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-slate-400">
                    {new Date(job.started_at).toLocaleString()}
                  </TableCell>
                  <TableCell className="text-slate-400">
                    {job.completed_at ? 
                      `${Math.round((new Date(job.completed_at) - new Date(job.started_at)) / 1000)}s` :
                      'Running...'
                    }
                  </TableCell>
                  <TableCell>
                    <div className="text-sm text-slate-300">
                      <div>{job.resources_scanned} resources scanned</div>
                      <div>{job.drifts_detected} drifts detected</div>
                    </div>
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