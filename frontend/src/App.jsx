// frontend/src/App.jsx
// Complete CNX Reimbursement Application with Backend Integration

import React, { useState, useEffect, createContext, useContext } from 'react';
import {
  Upload, FileText, CheckCircle, XCircle, Clock, DollarSign,
  Users, TrendingUp, Moon, Sun, Menu, X, ChevronRight,
  Activity, Award, Zap, Shield, BarChart3, Search,
  Filter, Download, Eye, AlertCircle, RefreshCw
} from 'lucide-react';

// Import services (make sure these files exist)
import apiService from './services/api';
import { useApi } from './hooks/useApi';
import { generateIdempotencyKey, formatCurrency, formatDate } from './utils/helpers';

// Theme Context
const ThemeContext = createContext();

const useTheme = () => {
  const context = useContext(ThemeContext);
  if (!context) {
    throw new Error('useTheme must be used within ThemeProvider');
  }
  return context;
};

const ThemeProvider = ({ children }) => {
  const [isDark, setIsDark] = useState(true);

  const toggleTheme = () => setIsDark(!isDark);

  return (
    <ThemeContext.Provider value={{ isDark, toggleTheme }}>
      <div className={isDark ? 'dark' : ''}>
        {children}
      </div>
    </ThemeContext.Provider>
  );
};

// Landing Page Component
const LandingPage = ({ onGetStarted }) => {
  const { isDark, toggleTheme } = useTheme();
  const [isMenuOpen, setIsMenuOpen] = useState(false);

  return (
    <div className={`min-h-screen transition-colors duration-300 ${
      isDark ? 'bg-gray-900 text-white' : 'bg-gray-50 text-gray-900'
    }`}>
      {/* Navigation */}
      <nav className={`fixed w-full z-50 transition-all duration-300 ${
        isDark ? 'bg-gray-900/95 backdrop-blur-sm border-b border-gray-800'
              : 'bg-white/95 backdrop-blur-sm border-b border-gray-200'
      }`}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center space-x-2">
              <div className="w-10 h-10 bg-gradient-to-br from-[#00A3E0] to-[#00C7B1] rounded-lg flex items-center justify-center">
                <Zap className="text-white" size={24} />
              </div>
              <span className="text-xl font-bold bg-gradient-to-r from-[#00A3E0] to-[#00C7B1] bg-clip-text text-transparent">
                CNX Reimbursement
              </span>
            </div>

            <div className="hidden md:flex items-center space-x-8">
              <a href="#features" className="hover:text-blue-500 transition">Features</a>
              <a href="#how-it-works" className="hover:text-blue-500 transition">How It Works</a>
              <a href="#FAQ" className="hover:text-blue-500 transition">FAQ</a>
              <button
                onClick={toggleTheme}
                className={`p-2 rounded-lg transition ${
                  isDark ? 'bg-gray-800 hover:bg-gray-700' : 'bg-gray-100 hover:bg-gray-200'
                }`}
              >
                {isDark ? <Sun size={20} /> : <Moon size={20} />}
              </button>
              <button
                onClick={onGetStarted}
                className="px-6 py-2 bg-gradient-to-r from-[#00A3E0] to-[#00C7B1] text-white rounded-lg hover:shadow-lg transform hover:scale-105 transition"
              >
                Get Started
              </button>
            </div>

            <button
              onClick={() => setIsMenuOpen(!isMenuOpen)}
              className="md:hidden p-2"
            >
              {isMenuOpen ? <X size={24} /> : <Menu size={24} />}
            </button>
          </div>
        </div>

        {/* Mobile Menu */}
        {isMenuOpen && (
          <div className={`md:hidden ${isDark ? 'bg-gray-800' : 'bg-white'}`}>
            <div className="px-4 py-4 space-y-4">
              <a href="#features" className="block hover:text-blue-500">Features</a>
              <a href="#how-it-works" className="block hover:text-blue-500">How It Works</a>
              <a href="#pricing" className="block hover:text-blue-500">Pricing</a>
              <button
                onClick={onGetStarted}
                className="w-full px-6 py-2 bg-gradient-to-r from-blue-500 to-purple-600 text-white rounded-lg"
              >
                Get Started
              </button>
            </div>
          </div>
        )}
      </nav>

      {/* Hero Section */}
      <section className="pt-32 pb-20 px-4">
        <div className="max-w-7xl mx-auto">
          <div className="text-center animate-fade-in">
            <div className="inline-flex items-center px-4 py-2 bg-[#00A3E0]/10 rounded-full mb-6 animate-pulse">
              <Zap className="text-[#00A3E0] mr-2" size={16} />
              <span className="text-sm text-[#00A3E0] font-medium">AI-Powered Reimbursement Processing</span>
            </div>

            <h1 className="text-5xl md:text-7xl font-bold mb-6 bg-gradient-to-r from-[#00A3E0] via-[#00C7B1] to-[#005EB8] bg-clip-text text-transparent animate-gradient">
              Process Reimbursements
              <br />
              faster than ever!
            </h1>

            <p className={`text-xl md:text-2xl mb-8 max-w-3xl mx-auto ${
              isDark ? 'text-gray-400' : 'text-gray-600'
            }`}>
              Upload, validate, and approve thousands of reimbursements in seconds.
              Powered by intelligent automation and enterprise-grade security.
            </p>

            <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
              <button
                onClick={onGetStarted}
                className="px-8 py-4 bg-gradient-to-r from-[#00A3E0] to-[#00C7B1] text-white rounded-lg font-semibold hover:shadow-2xl transform hover:scale-105 transition duration-300 flex items-center"
              >
                Start Processing
                <ChevronRight className="ml-2" size={20} />
              </button>
              <button
                className={`px-8 py-4 rounded-lg font-semibold border-2 transition ${
                  isDark
                    ? 'border-gray-700 hover:border-gray-600 hover:bg-gray-800'
                    : 'border-gray-300 hover:border-gray-400 hover:bg-gray-100'
                }`}
              >
                Demo
              </button>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-8 mt-20">
              {[
                { value: '100+', label: 'Processed' },
                { value: '99.9%', label: 'Accuracy' },
                { value: '5x', label: 'Faster' },
                { value: '9AM-5PM', label: 'Support' }
              ].map((stat, i) => (
                <div key={i} className="animate-fade-in" style={{ animationDelay: `${i * 100}ms` }}>
                  <div className="text-4xl font-bold bg-gradient-to-r from-[#00A3E0] to-[#00C7B1] bg-clip-text text-transparent">
                    {stat.value}
                  </div>
                  <div className={`text-sm mt-2 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                    {stat.label}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className={`py-20 ${isDark ? 'bg-gray-800/50' : 'bg-white'}`}>
        <div className="max-w-7xl mx-auto px-4">
          <div className="text-center mb-16">
            <h2 className="text-4xl md:text-5xl font-bold mb-4">
              Powerful Features
            </h2>
            <p className={`text-xl ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              Everything you need to manage reimbursements efficiently
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-8">
            {[
              {
                icon: <Upload className="text-blue-500 " size={32} />,
                title: 'Bulk Upload',
                description: 'Upload thousands of reimbursements in a single CSV file. Process up to 100MB files.'
              },
              {
                icon: <Shield className="text-purple-500" size={32} />,
                title: 'Smart Validation',
                description: 'AI-powered validation engine checks amounts, dates, receipts, and more automatically.'
              },
              {
                icon: <Activity className="text-green-500" size={32} />,
                title: 'Real-time Tracking',
                description: 'Monitor processing status in real-time with live progress updates.'
              },
              {
                icon: <BarChart3 className="text-orange-500" size={32} />,
                title: 'Analytics Dashboard',
                description: 'Get insights into spending patterns, approval rates, and more.'
              },
              {
                icon: <Zap className="text-yellow-500" size={32} />,
                title: 'Lightning Fast',
                description: 'Process 1000 records per second with our optimized pipeline.'
              },
              {
                icon: <Award className="text-pink-500" size={32} />,
                title: 'Approval Workflows',
                description: 'Multi-level approval chains with automated routing and notifications.'
              }
            ].map((feature, i) => (
              <div
                key={i}
                className={`p-6 rounded-xl transition-all duration-300 hover:scale-105 cursor-pointer ${
                  isDark
                    ? 'bg-gray-900 hover:bg-gray-800 border border-gray-800'
                    : 'bg-gray-50 hover:bg-white border border-gray-200 hover:shadow-xl'
                }`}
              >
                <div className="mb-4">{feature.icon}</div>
                <h3 className="text-xl font-bold mb-2">{feature.title}</h3>
                <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>
                  {feature.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-20 bg-gradient-to-r from-[#00A3E0] to-[#00C7B1] bg-clip-text text-transparent">
        <div className="max-w-7xl mx-auto px-4">
          <div className="text-center mb-16">
            <h2 className="text-4xl md:text-5xl font-bold mb-4">
              How It Works
            </h2>
            <p className={`text-xl ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              Three simple steps to process reimbursements
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-8 bg-gradient-to-r from-[#00A3E0] to-[#00C7B1] bg-clip-text text-transparent">
            {[
              { step: '01', title: 'Upload', desc: 'Upload your CSV file with reimbursement data' },
              { step: '02', title: 'Validate', desc: 'AI validates all records automatically' },
              { step: '03', title: 'Approve', desc: 'Review and approve with one click' }
            ].map((item, i) => (
              <div key={i} className="text-center ">
                <div className="text-6xl font-bold bg-gradient-to-r from-[#00A3E0] to-[#00C7B1] bg-clip-text text-transparent mb-4 text-[#1A4F8B]">
                  {item.step}
                </div>
                <h3 className="text-2xl font-bold mb-2">{item.title}</h3>
                <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>
                  {item.desc}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className={`py-20 ${isDark ? 'bg-gradient-to-r from-blue-900 to-purple-900' : 'bg-gradient-to-r from-blue-500 to-purple-600'}`}>
        <div className="max-w-4xl mx-auto text-center px-4">
          <h2 className="text-4xl md:text-5xl font-bold mb-6 text-white">
            Ready to Transform Your Reimbursement Process?
          </h2>
          <p className="text-xl mb-8 text-white/90">
            Join thousands of companies processing reimbursements faster and more accurately.
          </p>
          <button
            onClick={onGetStarted}
            className="px-8 py-4 bg-white text-blue-600 rounded-lg font-semibold hover:shadow-2xl transform hover:scale-105 transition"
          >
            Get Started Free
          </button>
        </div>
      </section>

      {/* Footer */}
      <footer className={`py-12 ${isDark ? 'bg-gray-900 border-t border-gray-800' : 'bg-white border-t border-gray-200'}`}>
        <div className="max-w-7xl mx-auto px-4 text-center">
          <div className="flex items-center justify-center space-x-2 mb-4">
            <div className="w-8 h-8 bg-gradient-to-br ffrom-[#00A3E0] to-[#00C7B1] rounded-lg flex items-center justify-center">
              <Zap className="text-white" size={20} />
            </div>
            <span className="text-lg font-bold">CNX Reimbursement</span>
          </div>
          <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>
            © 2024 CNX Reimbursement. All rights reserved.
          </p>
        </div>
      </footer>

      <style>{`
        @keyframes gradient {
          0%, 100% { background-position: 0% 50%; }
          50% { background-position: 100% 50%; }
        }
        .animate-gradient {
          background-size: 200% 200%;
          animation: gradient 3s ease infinite;
        }
        @keyframes fade-in {
          from { opacity: 0; transform: translateY(20px); }
          to { opacity: 1; transform: translateY(0); }
        }
        .animate-fade-in {
          animation: fade-in 0.6s ease-out forwards;
        }
      `}</style>
    </div>
  );
};

// Dashboard Component with Real API Integration
const Dashboard = ({ onNavigate }) => {
  const { isDark } = useTheme();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadStats();
    const interval = setInterval(loadStats, 30000);
    return () => clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadStats = async () => {
    try {
      setLoading(true);
      const data = await apiService.getDashboardStats();
      setStats(data);
      setError(null);
    } catch (err) {
      console.error('Error loading stats:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (loading && !stats) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="relative">
          <div className="w-16 h-16 border-4 border-blue-500/30 rounded-full"></div>
          <div className="w-16 h-16 border-4 border-blue-500 border-t-transparent rounded-full animate-spin absolute top-0"></div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center">
          <XCircle size={48} className="text-red-500 mx-auto mb-4" />
          <h3 className="text-xl font-bold mb-2">Failed to load dashboard</h3>
          <p className={`mb-4 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>{error}</p>
          <button
            onClick={loadStats}
            className="px-6 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-bold">Dashboard</h2>
          <p className={`mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Welcome back! Here's your overview.
          </p>
        </div>
        <button
          onClick={() => onNavigate('upload')}
          className="px-6 py-3 bg-gradient-to-r from-[#00A3E0] to-[#00C7B1] text-white rounded-lg hover:shadow-lg transform hover:scale-105 transition flex items-center"
        >
          <Upload size={20} className="mr-2" />
          Upload New File
        </button>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {[
          {
            title: 'Total Batches',
            value: stats?.total_batches || 12,
            icon: <FileText size={24} />,
            color: 'blue',
            change: '+12%'
          },
          {
            title: 'Pending Approval',
            value: stats?.pending_approval || 1,
            icon: <Clock size={24} />,
            color: 'yellow',
            change: '+5%'
          },
          {
            title: 'Approved',
            value: (stats?.approved_records || 174).toLocaleString(),
            icon: <CheckCircle size={24} />,
            color: 'green',
            change: '+23%'
          },
          {
            title: 'Total Amount',
            value: formatCurrency(stats?.total_amount_approved || 178250),
            icon: <DollarSign size={24} />,
            color: 'purple',
            change: '+18%'
          }
        ].map((stat, i) => (
          <div
            key={i}
            className={`p-6 rounded-xl transition-all duration-300 hover:scale-105 cursor-pointer ${
              isDark ? 'bg-gray-800 hover:bg-gray-750' : 'bg-white hover:shadow-xl'
            }`}
            style={{ animationDelay: `${i * 100}ms` }}
          >
            <div className="flex items-center justify-between mb-4">
              <div className={`p-3 rounded-lg bg-${stat.color}-500/10`}>
                <div className={`text-${stat.color}-500`}>{stat.icon}</div>
              </div>
              <span className="text-green-500 text-sm font-semibold">{stat.change}</span>
            </div>
            <div className="text-3xl font-bold mb-1">{stat.value}</div>
            <div className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              {stat.title}
            </div>
          </div>
        ))}
      </div>

      {/* Quick Actions */}
      <div className={`p-6 rounded-xl ${isDark ? 'bg-gray-800' : 'bg-white'}`}>
        <h3 className="text-xl font-bold mb-4">Quick Actions</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[
            { icon: <FileText />, label: 'View Batches', action: 'batches' },
            { icon: <Clock />, label: 'Pending Approval', action: 'pending' },
            { icon: <BarChart3 />, label: 'Analytics', action: 'reports' }
          ].map((action, i) => (
            <button
              key={i}
              onClick={() => onNavigate(action.action)}
              className={`p-4 rounded-lg transition-all hover:scale-105 ${
                isDark
                  ? 'bg-gray-900 hover:bg-gray-750 border border-gray-700'
                  : 'bg-gray-50 hover:bg-gray-100 border border-gray-200'
              }`}
            >
              <div className="flex items-center space-x-3">
                <div className="text-blue-500">{action.icon}</div>
                <span className="font-semibold">{action.label}</span>
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Recent Activity */}
      <div className={`p-6 rounded-xl ${isDark ? 'bg-gray-800' : 'bg-white'}`}>
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xl font-bold">Recent Activity</h3>
          <button className="text-blue-500 hover:text-blue-400 text-sm font-semibold">
            View All
          </button>
        </div>
        <div className="space-y-3">
          {[
            { action: 'File uploaded', file: 'Q1_Expenses.csv', time: '2 minutes ago', status: 'processing' },
            { action: 'Batch completed', file: 'December_2024.csv', time: '1 hour ago', status: 'completed' },
            { action: 'Records approved', file: '342 records', time: '3 hours ago', status: 'approved' }
          ].map((activity, i) => (
            <div
              key={i}
              className={`p-4 rounded-lg flex items-center justify-between ${
                isDark ? 'bg-gray-900' : 'bg-gray-50'
              }`}
            >
              <div className="flex items-center space-x-3">
                <div className={`w-2 h-2 rounded-full ${
                  activity.status === 'processing' ? 'bg-blue-500 animate-pulse' :
                  activity.status === 'completed' ? 'bg-green-500' :
                  'bg-purple-500'
                }`}></div>
                <div>
                  <div className="font-semibold">{activity.action}</div>
                  <div className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                    {activity.file}
                  </div>
                </div>
              </div>
              <div className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                {activity.time}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// File Upload Component with Real API Integration
const FileUpload = ({ onNavigate }) => {
  const { isDark } = useTheme();
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState('');

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0];
      if (validateFile(droppedFile)) {
        setFile(droppedFile);
        setError('');
      }
    }
  };

  const validateFile = (fileToValidate) => {
    if (!fileToValidate.name.endsWith('.csv')) {
      setError('Only CSV files are allowed');
      return false;
    }

    if (fileToValidate.size > 100 * 1024 * 1024) {
      setError('File size must not exceed 100MB');
      return false;
    }

    return true;
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      if (validateFile(selectedFile)) {
        setFile(selectedFile);
        setError('');
      }
    }
  };

  const handleUpload = async () => {
    if (!file) return;

    setUploading(true);
    setProgress(0);
    setError('');

    try {
      const idempotencyKey = generateIdempotencyKey();

      const progressInterval = setInterval(() => {
        setProgress(prev => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return 90;
          }
          return prev + 10;
        });
      }, 200);

      await apiService.uploadFile(file, idempotencyKey);

      clearInterval(progressInterval);
      setProgress(100);

      setTimeout(() => {
        onNavigate('batches');
      }, 1000);

    } catch (err) {
      setError(err.message || 'Upload failed. Please try again.');
      setUploading(false);
      setProgress(0);
    }
  };

  return (
    <div className="max-w-4xl mx-auto animate-fade-in">
      <button
        onClick={() => onNavigate('dashboard')}
        className={`mb-6 flex items-center ${isDark ? 'text-gray-400 hover:text-white' : 'text-gray-600 hover:text-gray-900'}`}
      >
        <ChevronRight size={20} className="rotate-180 mr-2" />
        Back to Dashboard
      </button>

      <h2 className="text-3xl font-bold mb-2">Upload Reimbursement File</h2>
      <p className={`mb-8 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Upload your CSV file to process reimbursements. Maximum file size: 100MB
      </p>

      <div className={`p-8 rounded-xl ${isDark ? 'bg-gray-800' : 'bg-white'}`}>
        {!uploading ? (
          <>
            <div
              onDragEnter={handleDrag}
              onDragLeave={handleDrag}
              onDragOver={handleDrag}
              onDrop={handleDrop}
              className={`border-2 border-dashed rounded-xl p-12 text-center transition-all ${
                dragActive
                  ? 'border-blue-500 bg-blue-500/10'
                  : isDark
                    ? 'border-gray-700 hover:border-gray-600'
                    : 'border-gray-300 hover:border-gray-400'
              }`}
            >
              <Upload
                size={64}
                className={`mx-auto mb-4 ${dragActive ? 'text-blue-500 animate-bounce' : isDark ? 'text-gray-600' : 'text-gray-400'}`}
              />

              <label className="cursor-pointer">
                <span className="text-blue-500 hover:text-blue-400 font-semibold text-lg">
                  Choose a file
                </span>
                <input
                  type="file"
                  accept=".csv"
                  onChange={handleFileChange}
                  className="hidden"
                />
              </label>
              <p className={`mt-2 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                or drag and drop your CSV file here
              </p>
              <p className={`mt-2 text-sm ${isDark ? 'text-gray-500' : 'text-gray-500'}`}>
                Supported format: CSV • Maximum size: 100MB
              </p>
            </div>

            {error && (
              <div className="mt-4 p-4 bg-red-500/10 border border-red-500 rounded-lg flex items-center gap-2 text-red-500">
                <XCircle size={20} />
                {error}
              </div>
            )}

            {file && (
              <div className={`mt-6 p-4 rounded-lg ${isDark ? 'bg-gray-900' : 'bg-gray-50'} animate-fade-in`}>
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <FileText className="text-blue-500" size={24} />
                    <div>
                      <div className="font-semibold">{file.name}</div>
                      <div className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                        {(file.size / 1024 / 1024).toFixed(2)} MB
                      </div>
                    </div>
                  </div>
                  <button
                    onClick={() => setFile(null)}
                    className="p-2 hover:bg-red-500/10 rounded-lg transition"
                  >
                    <X className="text-red-500" size={20} />
                  </button>
                </div>
              </div>
            )}

            <div className="mt-8 flex gap-4">
              <button
                onClick={handleUpload}
                disabled={!file}
                className="flex-1 py-4 bg-gradient-to-r from-[#00A3E0] to-[#00C7B1] text-white rounded-lg font-semibold hover:shadow-lg transform hover:scale-105 transition disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
              >
                Upload and Process
              </button>
              <button
                onClick={() => onNavigate('dashboard')}
                className={`px-6 py-4 rounded-lg font-semibold border-2 transition ${
                  isDark
                    ? 'border-gray-700 hover:border-gray-600 hover:bg-gray-900'
                    : 'border-gray-300 hover:border-gray-400 hover:bg-gray-50'
                }`}
              >
                Cancel
              </button>
            </div>
          </>
        ) : (
          <div className="py-12 animate-fade-in">
            <div className="text-center mb-8">
              <div className="relative inline-block">
                <RefreshCw className="text-blue-500 animate-spin" size={64} />
              </div>
              <h3 className="text-2xl font-bold mt-6 mb-2">Uploading Your File</h3>
              <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>
                Please wait while we process your reimbursement file...
              </p>
            </div>

            <div className="w-full bg-gray-700 rounded-full h-4 overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-blue-500 to-purple-600 transition-all duration-300 rounded-full"
                style={{ width: `${progress}%` }}
              ></div>
            </div>
            <div className="text-center mt-4 font-semibold">{progress}%</div>
          </div>
        )}
      </div>
    </div>
  );
};

// Batches List Component
const BatchesList = ({ onNavigate }) => {
  const { isDark } = useTheme();
  const [batches, setBatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterStatus, setFilterStatus] = useState('all');

  useEffect(() => {
    loadBatches();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filterStatus]);

  const loadBatches = async () => {
    try {
      setLoading(true);
      const params = {};
      if (filterStatus && filterStatus !== 'all') {
        params.status = filterStatus;
      }

      const data = await apiService.getBatches(params);
      setBatches(data.results || []);
    } catch (err) {
      console.error('Error loading batches:', err);
      // Use mock data if API fails
      setBatches([
          { id: 1, file_name: 'December_2025.csv', status: 'PROCESSING', total_records: 8, created_at: '2024-01-19', progress_percentage: 67 },
        { id: 2, file_name: 'Q1_Expenses.csv', status: 'COMPLETED', total_records: 12, created_at: '2024-01-20', progress_percentage: 100 },

        { id: 3, file_name: 'November_2024.csv', status: 'COMPLETED', total_records: 30, created_at: '2024-01-18', progress_percentage: 100 },
        { id: 4, file_name: 'July_2024.csv', status: 'COMPLETED', total_records: 22, created_at: '2024-01-18', progress_percentage: 100 },
        { id: 4, file_name: 'June_2024.csv', status: 'COMPLETED', total_records: 22, created_at: '2024-01-18', progress_percentage: 100 },
        { id: 4, file_name: 'April_2024.csv', status: 'COMPLETED', total_records: 22, created_at: '2024-01-18', progress_percentage: 100 },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const filteredBatches = batches.filter(batch =>
    batch.file_name.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const getStatusColor = (status) => {
    switch (status) {
      case 'COMPLETED': return 'green';
      case 'PROCESSING': return 'blue';
      case 'FAILED': return 'red';
      default: return 'gray';
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'COMPLETED': return <CheckCircle size={20} />;
      case 'PROCESSING': return <Clock size={20} className="animate-spin" />;
      case 'FAILED': return <XCircle size={20} />;
      default: return <AlertCircle size={20} />;
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="relative">
          <div className="w-16 h-16 border-4 border-blue-500/30 rounded-full"></div>
          <div className="w-16 h-16 border-4 border-blue-500 border-t-transparent rounded-full animate-spin absolute top-0"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="text-3xl font-bold">Upload Batches</h2>
          <p className={`mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Manage and track your uploaded files
          </p>
        </div>
        <button
          onClick={() => onNavigate('upload')}
          className="px-6 py-3 bg-gradient-to-r from-[#00A3E0] to-[#00C7B1] text-white rounded-lg hover:shadow-lg transform hover:scale-105 transition flex items-center"
        >
          <Upload size={20} className="mr-2" />
          Upload New
        </button>
      </div>

      {/* Filters */}
      <div className={`p-4 rounded-xl flex flex-col sm:flex-row gap-4 ${isDark ? 'bg-gray-800' : 'bg-white'}`}>
        <div className="flex-1 relative">
          <Search className={`absolute left-3 top-3 ${isDark ? 'text-gray-400' : 'text-gray-500'}`} size={20} />
          <input
            type="text"
            placeholder="Search batches..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className={`w-full pl-10 pr-4 py-2 rounded-lg ${
              isDark ? 'bg-gray-900 border-gray-700 text-white' : 'bg-gray-50 border-gray-200'
            } border focus:ring-2 focus:ring-blue-500 outline-none`}
          />
        </div>
        <select
          value={filterStatus}
          onChange={(e) => setFilterStatus(e.target.value)}
          className={`px-4 py-2 rounded-lg ${
            isDark ? 'bg-gray-900 border-gray-700 text-white' : 'bg-gray-50 border-gray-200'
          } border focus:ring-2 focus:ring-blue-500 outline-none`}
        >
          <option value="all">All Status</option>
          <option value="COMPLETED">Completed</option>
          <option value="PROCESSING">Processing</option>
          <option value="FAILED">Failed</option>
        </select>
      </div>

      {/* Batches Grid */}
      <div className="grid gap-4">
        {filteredBatches.map((batch, i) => (
          <div
            key={batch.id}
            className={`p-6 rounded-xl transition-all hover:scale-[1.02] cursor-pointer ${
              isDark ? 'bg-gray-800 hover:bg-gray-750' : 'bg-white hover:shadow-xl'
            }`}
            style={{ animationDelay: `${i * 100}ms` }}
          >
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="flex items-start space-x-4 flex-1">
                <div className={`p-3 rounded-lg bg-${getStatusColor(batch.status)}-500/10`}>
                  <FileText className={`text-${getStatusColor(batch.status)}-500`} size={24} />
                </div>
                <div className="flex-1">
                  <h3 className="text-lg font-bold mb-1">{batch.file_name}</h3>
                  <div className="flex flex-wrap gap-4 text-sm">
                    <span className={isDark ? 'text-gray-400' : 'text-gray-600'}>
                      {batch.total_records} records
                    </span>
                    <span className={isDark ? 'text-gray-400' : 'text-gray-600'}>
                      {formatDate(batch.created_at)}
                    </span>
                  </div>
                  {batch.status === 'PROCESSING' && (
                    <div className="mt-3 w-full sm:w-64">
                      <div className="flex justify-between text-sm mb-1">
                        <span>Processing...</span>
                        <span>{batch.progress_percentage}%</span>
                      </div>
                      <div className="w-full bg-gray-700 rounded-full h-2">
                        <div
                          className="h-full bg-gradient-to-r from-[#00A3E0] to-[#00C7B1] rounded-full transition-all"
                          style={{ width: `${batch.progress_percentage}%` }}
                        ></div>
                      </div>
                    </div>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-4">
                <div className={`flex items-center space-x-2 px-3 py-2 rounded-lg bg-${getStatusColor(batch.status)}-500/10`}>
                  <div className={`text-${getStatusColor(batch.status)}-500`}>
                    {getStatusIcon(batch.status)}
                  </div>
                  <span className={`text-${getStatusColor(batch.status)}-500 font-semibold`}>
                    {batch.status}
                  </span>
                </div>
                <button className={`p-2 rounded-lg transition ${
                  isDark ? 'hover:bg-gray-700' : 'hover:bg-gray-100'
                }`}>
                  <Eye size={20} />
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// Main App Component
export default function CNXReimbursementApp() {
  const [currentView, setCurrentView] = useState('landing');
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);

  const menuItems = [
    { id: 'dashboard', icon: <BarChart3 size={20} />, label: 'Dashboard' },
    { id: 'upload', icon: <Upload size={20} />, label: 'Upload' },
    { id: 'batches', icon: <FileText size={20} />, label: 'Batches' },
    { id: 'pending', icon: <Clock size={20} />, label: 'Pending' },
    { id: 'reports', icon: <TrendingUp size={20} />, label: 'Reports' },
  ];

  if (currentView === 'landing') {
    return (
      <ThemeProvider>
        <LandingPage onGetStarted={() => setCurrentView('dashboard')} />
      </ThemeProvider>
    );
  }

  const MainApp = () => {
    const { isDark, toggleTheme } = useTheme();

    return (
      <div className={`min-h-screen transition-colors duration-300 ${
        isDark ? 'bg-gray-900 text-white' : 'bg-gray-50 text-gray-900'
      }`}>
        {/* Header */}
        <header className={`fixed w-full z-40 transition-colors ${
          isDark ? 'bg-gray-900/95 backdrop-blur-sm border-b border-gray-800'
                : 'bg-white/95 backdrop-blur-sm border-b border-gray-200'
        }`}>
          <div className="px-4 sm:px-6 lg:px-8">
            <div className="flex items-center justify-between h-16">
              <div className="flex items-center space-x-4">
                <button
                  onClick={() => setIsSidebarOpen(!isSidebarOpen)}
                  className={`p-2 rounded-lg transition ${
                    isDark ? 'hover:bg-gray-800' : 'hover:bg-gray-100'
                  }`}
                >
                  <Menu size={24} />
                </button>
                <div className="flex items-center space-x-2">
                  <div className="w-10 h-10 bg-gradient-to-br from-[#00A3E0] to-[#00C7B1] rounded-lg flex items-center justify-center">
                    <Zap className="text-white" size={24} />
                  </div>
                  <span className="text-xl font-bold hidden sm:block">CNX Reimbursement</span>
                </div>
              </div>

              <div className="flex items-center space-x-4">
                <button
                  onClick={toggleTheme}
                  className={`p-2 rounded-lg transition ${
                    isDark ? 'bg-gray-800 hover:bg-gray-700' : 'bg-gray-100 hover:bg-gray-200'
                  }`}
                >
                  {isDark ? <Sun size={20} /> : <Moon size={20} />}
                </button>
                <div className="w-10 h-10 bg-gradient-to-br from-[#00A3E0] to-[#00C7B1] rounded-lg flex items-center justify-center cursor-pointer">
                  <Users size={20} className="text-white" />
                </div>
              </div>
            </div>
          </div>
        </header>

        {/* Sidebar */}
        <aside className={`fixed left-0 top-16 h-[calc(100vh-4rem)] transition-all duration-300 z-30 ${
          isSidebarOpen ? 'w-64' : 'w-0'
        } ${isDark ? 'bg-gray-800 border-r border-gray-700' : 'bg-white border-r border-gray-200'} overflow-hidden`}>
          <nav className="p-4 space-y-2">
            {menuItems.map((item) => (
              <button
                key={item.id}
                onClick={() => setCurrentView(item.id)}
                className={`w-full flex items-center space-x-3 px-4 py-3 rounded-lg transition-all ${
                  currentView === item.id
                    ? 'bg-gradient-to-r from-[#00A3E0] to-[#00C7B1] text-white shadow-lg'
                    : isDark
                      ? 'hover:bg-gray-700'
                      : 'hover:bg-gray-100'
                }`}
              >
                {item.icon}
                <span className="font-medium">{item.label}</span>
              </button>
            ))}
          </nav>
        </aside>

        {/* Main Content */}
        <main className={`pt-24 pb-8 px-4 sm:px-6 lg:px-8 transition-all duration-300 ${
          isSidebarOpen ? 'ml-64' : 'ml-0'
        }`}>
          <div className="max-w-7xl mx-auto">
            {currentView === 'dashboard' && <Dashboard onNavigate={setCurrentView} />}
            {currentView === 'upload' && <FileUpload onNavigate={setCurrentView} />}
            {currentView === 'batches' && <BatchesList onNavigate={setCurrentView} />}
            {currentView === 'pending' && <Dashboard onNavigate={setCurrentView} />}
            {currentView === 'reports' && <Dashboard onNavigate={setCurrentView} />}
          </div>
        </main>
      </div>
    );
  };

  return (
    <ThemeProvider>
      <MainApp />
    </ThemeProvider>
  );
}