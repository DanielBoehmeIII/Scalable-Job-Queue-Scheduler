"""Web dashboard for monitoring job status and metrics."""
from flask import Flask, render_template_string, jsonify, request
from flask_cors import CORS
from queue_manager import QueueManager
from config import DASHBOARD_HOST, DASHBOARD_PORT
import json

app = Flask(__name__)
CORS(app)

queue_manager = QueueManager()

# Dashboard HTML template
DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Job Queue Dashboard</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .header {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            margin-bottom: 20px;
        }
        
        .header h1 {
            color: #333;
            margin-bottom: 10px;
        }
        
        .header p {
            color: #666;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }
        
        .stat-card {
            background: white;
            padding: 25px;
            border-radius: 10px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            text-align: center;
            transition: transform 0.2s;
        }
        
        .stat-card:hover {
            transform: translateY(-5px);
        }
        
        .stat-card h3 {
            color: #666;
            font-size: 14px;
            text-transform: uppercase;
            margin-bottom: 10px;
            letter-spacing: 1px;
        }
        
        .stat-card .value {
            font-size: 36px;
            font-weight: bold;
            color: #667eea;
        }
        
        .stat-card.pending .value { color: #f39c12; }
        .stat-card.processing .value { color: #3498db; }
        .stat-card.completed .value { color: #27ae60; }
        .stat-card.failed .value { color: #e74c3c; }
        
        .jobs-section {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        
        .jobs-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
        }
        
        .jobs-header h2 {
            color: #333;
        }
        
        .filter-buttons {
            display: flex;
            gap: 10px;
        }
        
        .filter-btn {
            padding: 8px 16px;
            border: 2px solid #667eea;
            background: white;
            color: #667eea;
            border-radius: 5px;
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .filter-btn:hover, .filter-btn.active {
            background: #667eea;
            color: white;
        }
        
        .refresh-btn {
            padding: 10px 20px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-weight: bold;
            transition: background 0.2s;
        }
        
        .refresh-btn:hover {
            background: #5568d3;
        }
        
        .jobs-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }
        
        .jobs-table th {
            background: #f8f9fa;
            padding: 15px;
            text-align: left;
            font-weight: 600;
            color: #333;
            border-bottom: 2px solid #dee2e6;
        }
        
        .jobs-table td {
            padding: 15px;
            border-bottom: 1px solid #dee2e6;
        }
        
        .jobs-table tr:hover {
            background: #f8f9fa;
        }
        
        .status-badge {
            display: inline-block;
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
        }
        
        .status-pending { background: #fff3cd; color: #856404; }
        .status-processing { background: #cfe2ff; color: #084298; }
        .status-completed { background: #d1e7dd; color: #0f5132; }
        .status-failed { background: #f8d7da; color: #842029; }
        
        .job-id {
            font-family: monospace;
            color: #667eea;
            font-size: 12px;
        }
        
        .loading {
            text-align: center;
            padding: 40px;
            color: #666;
        }
        
        .empty {
            text-align: center;
            padding: 40px;
            color: #999;
        }
        
        .error {
            background: #f8d7da;
            color: #842029;
            padding: 15px;
            border-radius: 5px;
            margin-bottom: 20px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 Job Queue Dashboard</h1>
            <p>Monitor your distributed task queue in real-time</p>
        </div>
        
        <div class="stats-grid">
            <div class="stat-card submitted">
                <h3>Total Submitted</h3>
                <div class="value" id="stat-submitted">0</div>
            </div>
            <div class="stat-card pending">
                <h3>Pending</h3>
                <div class="value" id="stat-pending">0</div>
            </div>
            <div class="stat-card processing">
                <h3>Processing</h3>
                <div class="value" id="stat-processing">0</div>
            </div>
            <div class="stat-card completed">
                <h3>Completed</h3>
                <div class="value" id="stat-completed">0</div>
            </div>
            <div class="stat-card failed">
                <h3>Failed</h3>
                <div class="value" id="stat-failed">0</div>
            </div>
        </div>
        
        <div class="jobs-section">
            <div class="jobs-header">
                <h2>Recent Jobs</h2>
                <div style="display: flex; gap: 10px; align-items: center;">
                    <div class="filter-buttons">
                        <button class="filter-btn active" onclick="filterJobs('all')">All</button>
                        <button class="filter-btn" onclick="filterJobs('pending')">Pending</button>
                        <button class="filter-btn" onclick="filterJobs('processing')">Processing</button>
                        <button class="filter-btn" onclick="filterJobs('completed')">Completed</button>
                        <button class="filter-btn" onclick="filterJobs('failed')">Failed</button>
                    </div>
                    <button class="refresh-btn" onclick="refreshData()">Refresh</button>
                </div>
            </div>
            
            <div id="error-container"></div>
            <div id="jobs-container">
                <div class="loading">Loading jobs...</div>
            </div>
        </div>
    </div>
    
    <script>
        let currentFilter = 'all';
        let allJobs = [];
        
        function formatDate(dateString) {
            if (!dateString) return 'N/A';
            const date = new Date(dateString);
            return date.toLocaleString();
        }
        
        function getStatusBadge(status) {
            const badges = {
                'pending': '<span class="status-badge status-pending">Pending</span>',
                'processing': '<span class="status-badge status-processing">Processing</span>',
                'completed': '<span class="status-badge status-completed">Completed</span>',
                'failed': '<span class="status-badge status-failed">Failed</span>'
            };
            return badges[status] || status;
        }
        
        function renderJobs(jobs) {
            const container = document.getElementById('jobs-container');
            
            if (jobs.length === 0) {
                container.innerHTML = '<div class="empty">No jobs found</div>';
                return;
            }
            
            let html = '<table class="jobs-table"><thead><tr>';
            html += '<th>Job ID</th><th>Task</th><th>Status</th><th>Queue</th>';
            html += '<th>Created</th><th>Completed</th><th>Retries</th>';
            html += '</tr></thead><tbody>';
            
            jobs.forEach(job => {
                html += '<tr>';
                html += `<td class="job-id">${job.id.substring(0, 8)}...</td>`;
                html += `<td>${job.task_name}</td>`;
                html += `<td>${getStatusBadge(job.status)}</td>`;
                html += `<td>${job.queue}</td>`;
                html += `<td>${formatDate(job.created_at)}</td>`;
                html += `<td>${formatDate(job.completed_at)}</td>`;
                html += `<td>${job.retry_count || 0}/${job.max_retries || 0}</td>`;
                html += '</tr>';
            });
            
            html += '</tbody></table>';
            container.innerHTML = html;
        }
        
        function filterJobs(status) {
            currentFilter = status;
            
            // Update active button
            document.querySelectorAll('.filter-btn').forEach(btn => {
                btn.classList.remove('active');
            });
            event.target.classList.add('active');
            
            let filtered = allJobs;
            if (status !== 'all') {
                filtered = allJobs.filter(job => job.status === status);
            }
            
            renderJobs(filtered);
        }
        
        async function refreshData() {
            try {
                // Fetch stats
                const statsResponse = await fetch('/api/stats');
                const stats = await statsResponse.json();
                
                document.getElementById('stat-submitted').textContent = stats.submitted || 0;
                document.getElementById('stat-pending').textContent = 
                    (stats.pending?.default || 0) + (stats.pending?.priority || 0);
                document.getElementById('stat-processing').textContent = stats.processing || 0;
                document.getElementById('stat-completed').textContent = stats.completed || 0;
                document.getElementById('stat-failed').textContent = stats.failed || 0;
                
                // Fetch jobs
                const jobsResponse = await fetch('/api/jobs?limit=100');
                const jobsData = await jobsResponse.json();
                allJobs = jobsData.jobs || [];
                
                // Apply current filter
                let filtered = allJobs;
                if (currentFilter !== 'all') {
                    filtered = allJobs.filter(job => job.status === currentFilter);
                }
                
                renderJobs(filtered);
                
                // Clear errors
                document.getElementById('error-container').innerHTML = '';
                
            } catch (error) {
                document.getElementById('error-container').innerHTML = 
                    `<div class="error">Error loading data: ${error.message}</div>`;
            }
        }
        
        // Initial load
        refreshData();
        
        // Auto-refresh every 5 seconds
        setInterval(refreshData, 5000);
    </script>
</body>
</html>
"""


@app.route('/')
def dashboard():
    """Serve the dashboard HTML."""
    return render_template_string(DASHBOARD_TEMPLATE)


@app.route('/api/stats')
def get_stats():
    """Get queue statistics."""
    stats = queue_manager.get_queue_stats()
    return jsonify(stats)


@app.route('/api/jobs')
def get_jobs():
    """Get jobs list."""
    status = request.args.get('status')
    limit = int(request.args.get('limit', 100))
    
    if status:
        jobs = queue_manager.get_jobs_by_status(status, limit=limit)
    else:
        # Return recent jobs (simplified - in production use pagination)
        jobs = queue_manager.get_jobs_by_status('completed', limit=limit)
    
    return jsonify({
        'jobs': jobs,
        'count': len(jobs)
    })


if __name__ == '__main__':
    print(f"[Dashboard] Starting dashboard on {DASHBOARD_HOST}:{DASHBOARD_PORT}")
    app.run(host=DASHBOARD_HOST, port=DASHBOARD_PORT, debug=False)

