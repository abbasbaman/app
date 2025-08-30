import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';
import { Input } from './ui/input';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from './ui/table';
import { ServerIcon, MagnifyingGlassIcon } from '@heroicons/react/24/outline';
import { API } from '../App';
import { toast } from 'sonner';

export function ResourcesView() {
  const [resources, setResources] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    resourceType: 'all',
    regionType: 'all',
    search: ''
  });

  const fetchResources = async () => {
    try {
      setLoading(true);
      const params = new URLSearchParams();
      if (filters.resourceType !== 'all') {
        params.append('resource_type', filters.resourceType);
      }
      if (filters.regionType !== 'all') {
        params.append('region_type', filters.regionType);
      }
      
      const response = await fetch(`${API}/resources?${params}`);
      if (response.ok) {
        const data = await response.json();
        setResources(data);
      } else {
        // Mock data for development
        setResources([
          {
            id: '1',
            resource_id: '/subscriptions/sub1/resourceGroups/rg-eastus/providers/Microsoft.Compute/virtualMachines/vm-app-1',
            resource_type: 'Microsoft.Compute/virtualMachines',
            name: 'vm-app-1',
            location: 'eastus',
            resource_group: 'rg-eastus',
            region_type: 'primary',
            tags: { Environment: 'production', Owner: 'ops-team' },
            last_scanned: new Date()
          },
          {
            id: '2',
            resource_id: '/subscriptions/sub1/resourceGroups/rg-westus2/providers/Microsoft.Compute/virtualMachines/vm-app-1',
            resource_type: 'Microsoft.Compute/virtualMachines',
            name: 'vm-app-1',
            location: 'westus2',
            resource_group: 'rg-westus2',
            region_type: 'dr',
            tags: { Environment: 'production' },
            last_scanned: new Date()
          }
        ]);
      }
    } catch (error) {
      console.error('Error fetching resources:', error);
      toast.error('Failed to load resources');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchResources();
  }, [filters.resourceType, filters.regionType]);

  const filteredResources = resources.filter(resource => {
    const matchesSearch = resource.name.toLowerCase().includes(filters.search.toLowerCase()) ||
                         resource.resource_group.toLowerCase().includes(filters.search.toLowerCase());
    return matchesSearch;
  });

  const getResourceTypeIcon = (type) => {
    // Return appropriate icon based on resource type
    return <ServerIcon className="w-5 h-5" />;
  };

  const getRegionBadge = (regionType) => {
    return regionType === 'primary' ? 
      <Badge className="bg-blue-500/20 text-blue-300 border-blue-500/30">Primary</Badge> :
      <Badge className="bg-purple-500/20 text-purple-300 border-purple-500/30">DR</Badge>;
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-bold text-white">Resources</h2>
          <p className="text-slate-400">
            View and manage Azure resources across primary and DR regions
          </p>
        </div>
        <Button onClick={fetchResources} className="btn-primary">
          Refresh
        </Button>
      </div>

      {/* Filters */}
      <Card className="glass border-slate-700">
        <CardContent className="p-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="form-label">Resource Type</label>
              <Select value={filters.resourceType} onValueChange={(value) => 
                setFilters(prev => ({ ...prev, resourceType: value }))
              }>
                <SelectTrigger className="form-input">
                  <SelectValue placeholder="Select resource type" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Types</SelectItem>
                  <SelectItem value="Microsoft.Compute/virtualMachines">Virtual Machines</SelectItem>
                  <SelectItem value="Microsoft.Storage/storageAccounts">Storage Accounts</SelectItem>
                  <SelectItem value="Microsoft.Network/virtualNetworks">Virtual Networks</SelectItem>
                  <SelectItem value="Microsoft.Web/sites">App Services</SelectItem>
                  <SelectItem value="Microsoft.Sql/servers">SQL Servers</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div>
              <label className="form-label">Region</label>
              <Select value={filters.regionType} onValueChange={(value) => 
                setFilters(prev => ({ ...prev, regionType: value }))
              }>
                <SelectTrigger className="form-input">
                  <SelectValue placeholder="Select region" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Regions</SelectItem>
                  <SelectItem value="primary">Primary</SelectItem>
                  <SelectItem value="dr">DR</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div>
              <label className="form-label">Search</label>
              <div className="relative">
                <MagnifyingGlassIcon className="w-5 h-5 absolute left-3 top-1/2 transform -translate-y-1/2 text-slate-400" />
                <Input
                  placeholder="Search resources..."
                  value={filters.search}
                  onChange={(e) => setFilters(prev => ({ ...prev, search: e.target.value }))}
                  className="form-input pl-10"
                />
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Resources Table */}
      <Card className="glass border-slate-700">
        <CardHeader>
          <CardTitle className="text-white">
            Resources ({filteredResources.length})
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow className="table-header border-slate-700">
                  <TableHead>Resource</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Location</TableHead>
                  <TableHead>Region</TableHead>
                  <TableHead>Resource Group</TableHead>
                  <TableHead>Last Scanned</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {loading ? (
                  Array(5).fill(0).map((_, i) => (
                    <TableRow key={i}>
                      <TableCell><div className="skeleton h-4 w-32"></div></TableCell>
                      <TableCell><div className="skeleton h-4 w-24"></div></TableCell>
                      <TableCell><div className="skeleton h-4 w-20"></div></TableCell>
                      <TableCell><div className="skeleton h-4 w-16"></div></TableCell>
                      <TableCell><div className="skeleton h-4 w-28"></div></TableCell>
                      <TableCell><div className="skeleton h-4 w-24"></div></TableCell>
                    </TableRow>
                  ))
                ) : filteredResources.length > 0 ? (
                  filteredResources.map((resource) => (
                    <TableRow key={resource.id} className="table-row">
                      <TableCell>
                        <div className="flex items-center space-x-3">
                          <div className="flex-shrink-0 text-slate-400">
                            {getResourceTypeIcon(resource.resource_type)}
                          </div>
                          <div>
                            <div className="font-medium text-white">{resource.name}</div>
                            <div className="text-sm text-slate-500 font-mono">
                              {resource.resource_id.split('/').slice(-3).join('/')}
                            </div>
                          </div>
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="text-slate-300 font-medium">
                          {resource.resource_type.split('/')[1]}
                        </div>
                      </TableCell>
                      <TableCell>
                        <Badge className="bg-slate-500/20 text-slate-300 border-slate-500/30">
                          {resource.location}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        {getRegionBadge(resource.region_type)}
                      </TableCell>
                      <TableCell>
                        <div className="text-slate-300">{resource.resource_group}</div>
                      </TableCell>
                      <TableCell>
                        <div className="text-slate-400 text-sm">
                          {new Date(resource.last_scanned).toLocaleString()}
                        </div>
                      </TableCell>
                    </TableRow>
                  ))
                ) : (
                  <TableRow>
                    <TableCell colSpan={6} className="text-center py-8">
                      <div className="text-slate-500">No resources found</div>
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