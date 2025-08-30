import React, { useState, useEffect } from "react";
import "./App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Toaster } from "./components/ui/sonner";
import { Dashboard } from "./components/Dashboard";
import { ResourcesView } from "./components/ResourcesView";
import { DriftsView } from "./components/DriftsView";
import { JobsView } from "./components/JobsView";
import { AuditView } from "./components/AuditView";
import { Navigation } from "./components/Navigation";
import { ConfigurationView } from "./components/ConfigurationView";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export { API };

function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className="App min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900">
      <BrowserRouter>
        <div className="flex h-screen">
          {/* Navigation Sidebar */}
          <Navigation sidebarOpen={sidebarOpen} setSidebarOpen={setSidebarOpen} />
          
          {/* Main Content */}
          <div className="flex-1 flex flex-col overflow-hidden">
            {/* Header */}
            <header className="bg-slate-800 border-b border-slate-700 px-6 py-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-4">
                  <button
                    onClick={() => setSidebarOpen(!sidebarOpen)}
                    className="lg:hidden p-2 rounded-md text-slate-300 hover:text-white hover:bg-slate-700"
                  >
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                    </svg>
                  </button>
                  <h1 className="text-2xl font-bold text-white">
                    Azure DR Validation & Monitoring
                  </h1>
                </div>
                
                <div className="flex items-center space-x-4">
                  <div className="flex items-center space-x-2 px-3 py-2 bg-green-900/50 rounded-lg border border-green-700/50">
                    <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                    <span className="text-green-300 text-sm font-medium">System Online</span>
                  </div>
                </div>
              </div>
            </header>
            
            {/* Content Area */}
            <main className="flex-1 overflow-auto p-6 bg-slate-900">
              <Routes>
                <Route path="/" element={<Dashboard />} />
                <Route path="/resources" element={<ResourcesView />} />
                <Route path="/drifts" element={<DriftsView />} />
                <Route path="/jobs" element={<JobsView />} />
                <Route path="/audit" element={<AuditView />} />
                <Route path="/configuration" element={<ConfigurationView />} />
              </Routes>
            </main>
          </div>
        </div>
        
        {/* Toast notifications */}
        <Toaster 
          position="top-right"
          theme="dark"
          richColors
        />
      </BrowserRouter>
    </div>
  );
}

export default App;