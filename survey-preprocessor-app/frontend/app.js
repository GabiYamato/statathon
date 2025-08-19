/**
 * Survey Data Preprocessor - Frontend Application
 * Black & White Theme - Minimal Interaction Interface
 */

class SurveyPreprocessor {
    constructor() {
        this.currentStep = 1;
        this.sessionId = this.generateSessionId();
        this.apiBaseUrl = '/api/v1';
        this.sessionData = {};
        
        this.initializeApp();
    }
    
    initializeApp() {
        this.setupEventListeners();
        this.updateStatus('Ready to upload dataset');
        this.updateSessionInfo();
        console.log('Survey Data Preprocessor initialized');
    }
    
    generateSessionId() {
        return 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    }
    
    setupEventListeners() {
        // File upload listeners
        document.getElementById('dataset-file').addEventListener('change', (e) => this.handleDatasetFile(e));
        document.getElementById('schema-file').addEventListener('change', (e) => this.handleSchemaFile(e));
        document.getElementById('has-schema').addEventListener('change', (e) => this.toggleSchemaUpload(e));
        document.getElementById('upload-btn').addEventListener('click', () => this.uploadFiles());
        
        // Navigation listeners
        document.getElementById('schema-back-btn').addEventListener('click', () => this.goToStep(1));
        document.getElementById('schema-next-btn').addEventListener('click', () => this.goToStep(3));
        document.getElementById('clean-back-btn').addEventListener('click', () => this.goToStep(2));
        document.getElementById('apply-cleaning-btn').addEventListener('click', () => this.applyCleaning());
        document.getElementById('weights-back-btn').addEventListener('click', () => this.goToStep(3));
        document.getElementById('apply-weights-btn').addEventListener('click', () => this.applyWeights());
        document.getElementById('report-back-btn').addEventListener('click', () => this.goToStep(4));
        document.getElementById('generate-report-btn').addEventListener('click', () => this.generateReport());
        document.getElementById('start-new-btn').addEventListener('click', () => this.startNew());
        
        // Cleaning section listeners
        document.getElementById('apply-auto-btn').addEventListener('click', () => this.applyAutoRecommendations());
        document.getElementById('preview-cleaning-btn').addEventListener('click', () => this.previewCleaning());
        
        // Weight section listeners
        document.getElementById('preview-weights-btn').addEventListener('click', () => this.previewWeights());
        
        // Progress bar listeners
        document.querySelectorAll('.progress-step').forEach(step => {
            step.addEventListener('click', (e) => {
                const stepNumber = parseInt(e.target.dataset.step);
                if (stepNumber <= this.currentStep) {
                    this.goToStep(stepNumber);
                }
            });
        });
    }
    
    // File Handling
    handleDatasetFile(event) {
        const file = event.target.files[0];
        if (file) {
            const info = `${file.name} (${this.formatFileSize(file.size)})`;
            document.getElementById('dataset-info').textContent = info;
            this.checkUploadReady();
        }
    }
    
    handleSchemaFile(event) {
        const file = event.target.files[0];
        if (file) {
            const info = `${file.name} (${this.formatFileSize(file.size)})`;
            document.getElementById('schema-info').textContent = info;
        }
    }
    
    toggleSchemaUpload(event) {
        const schemaUpload = document.getElementById('schema-upload');
        schemaUpload.style.display = event.target.checked ? 'block' : 'none';
    }
    
    checkUploadReady() {
        const datasetFile = document.getElementById('dataset-file').files[0];
        const uploadBtn = document.getElementById('upload-btn');
        uploadBtn.disabled = !datasetFile;
    }
    
    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
    
    // Upload Process
    async uploadFiles() {
        const datasetFile = document.getElementById('dataset-file').files[0];
        const schemaFile = document.getElementById('schema-file').files[0];
        
        if (!datasetFile) {
            this.showError('Please select a dataset file');
            return;
        }
        
        this.showLoading('Uploading and analyzing dataset...');
        
        try {
            const formData = new FormData();
            formData.append('dataset', datasetFile);
            formData.append('session_id', this.sessionId);
            
            if (schemaFile) {
                formData.append('schema', schemaFile);
            }
            
            const response = await fetch(`${this.apiBaseUrl}/upload`, {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            if (result.status === 'success') {
                this.sessionData = result;
                this.updateStatus(`Dataset uploaded: ${result.dataset_info.rows} rows, ${result.dataset_info.columns} columns`);
                this.displaySchemaReview(result);
                this.goToStep(2);
            } else {
                throw new Error(result.detail || 'Upload failed');
            }
        } catch (error) {
            this.showError(`Upload error: ${error.message}`);
        } finally {
            this.hideLoading();
        }
    }
    
    // Schema Review
    displaySchemaReview(data) {
        // Display dataset preview
        this.displayDataPreview(data.preview);
        
        // Display schema table
        this.displaySchemaTable(data.schema);
    }
    
    displayDataPreview(previewData) {
        const container = document.getElementById('preview-table');
        
        if (!previewData || previewData.length === 0) {
            container.innerHTML = '<p>No preview data available</p>';
            return;
        }
        
        const columns = Object.keys(previewData[0]);
        
        let html = '<div class="data-preview"><table>';
        
        // Header
        html += '<thead><tr>';
        columns.forEach(col => {
            html += `<th>${col}</th>`;
        });
        html += '</tr></thead>';
        
        // Rows
        html += '<tbody>';
        previewData.slice(0, 5).forEach(row => {
            html += '<tr>';
            columns.forEach(col => {
                html += `<td>${row[col] || ''}</td>`;
            });
            html += '</tr>';
        });
        html += '</tbody></table></div>';
        
        container.innerHTML = html;
    }
    
    displaySchemaTable(schema) {
        const container = document.getElementById('schema-table');
        const columns = schema.columns;
        
        let html = '<table>';
        html += '<thead><tr><th>Column</th><th>Data Type</th><th>Missing %</th><th>Unique Count</th><th>Roles</th></tr></thead>';
        html += '<tbody>';
        
        Object.entries(columns).forEach(([colName, colInfo]) => {
            html += '<tr>';
            html += `<td><strong>${colName}</strong></td>`;
            html += `<td>${colInfo.data_type || 'unknown'}</td>`;
            html += `<td>${colInfo.missing_percentage || 0}%</td>`;
            html += `<td>${colInfo.unique_count || 0}</td>`;
            html += `<td>${(colInfo.potential_roles || []).join(', ')}</td>`;
            html += '</tr>';
        });
        
        html += '</tbody></table>';
        container.innerHTML = html;
    }
    
    // Cleaning Process
    async loadCleaningRecommendations() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/clean/suggestions/${this.sessionId}`);
            const result = await response.json();
            
            if (result.status === 'success') {
                this.displayRecommendations(result.suggestions);
            }
        } catch (error) {
            console.error('Error loading recommendations:', error);
        }
    }
    
    displayRecommendations(suggestions) {
        const container = document.getElementById('recommendations-list');
        let html = '<div class="recommendations-list">';
        
        suggestions.priority_actions.forEach(action => {
            html += `<div class="recommendation-item">`;
            html += `<div class="recommendation-text">`;
            html += `<strong>${action.action.replace('_', ' ').toUpperCase()}</strong>: ${action.description}`;
            html += `</div>`;
            html += `<span class="severity ${action.severity}">${action.severity.toUpperCase()}</span>`;
            html += `</div>`;
        });
        
        html += '</div>';
        
        // Add quality score
        html += `<div class="quality-score quality-${this.getQualityClass(suggestions.data_quality_score)}">`;
        html += `Quality Score: ${suggestions.data_quality_score}%`;
        html += `</div>`;
        
        container.innerHTML = html;
    }
    
    getQualityClass(score) {
        if (score >= 80) return 'excellent';
        if (score >= 60) return 'good';
        return 'poor';
    }
    
    async applyAutoRecommendations() {
        this.showLoading('Applying AI recommendations...');
        
        try {
            const response = await fetch(`${this.apiBaseUrl}/clean`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    auto_apply: true
                })
            });
            
            const result = await response.json();
            
            if (result.status === 'success') {
                this.updateStatus('Data cleaning completed successfully');
                this.displayCleaningResults(result);
                this.goToStep(4); // Skip to weights step
            } else {
                throw new Error(result.detail || 'Cleaning failed');
            }
        } catch (error) {
            this.showError(`Cleaning error: ${error.message}`);
        } finally {
            this.hideLoading();
        }
    }
    
    async previewCleaning() {
        this.showLoading('Generating cleaning preview...');
        
        try {
            const response = await fetch(`${this.apiBaseUrl}/clean/preview`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    auto_apply: true
                })
            });
            
            const result = await response.json();
            
            if (result.status === 'success') {
                this.displayCleaningPreview(result.preview);
            }
        } catch (error) {
            this.showError(`Preview error: ${error.message}`);
        } finally {
            this.hideLoading();
        }
    }
    
    displayCleaningPreview(preview) {
        const container = document.getElementById('cleaning-preview-content');
        let html = '<h4>Cleaning Preview</h4>';
        
        // Imputation preview
        if (preview.imputation_preview) {
            html += '<h5>Missing Value Imputation</h5>';
            Object.entries(preview.imputation_preview).forEach(([col, info]) => {
                html += `<p><strong>${col}</strong>: ${info.method} (${info.missing_count} values)</p>`;
            });
        }
        
        // Outlier preview
        if (preview.outlier_preview) {
            html += '<h5>Outlier Detection</h5>';
            Object.entries(preview.outlier_preview).forEach(([col, info]) => {
                html += `<p><strong>${col}</strong>: ${info.detection_method} (${info.outliers_count} outliers)</p>`;
            });
        }
        
        container.innerHTML = html;
    }
    
    async applyCleaning() {
        this.showLoading('Applying data cleaning...');
        
        try {
            const response = await fetch(`${this.apiBaseUrl}/clean`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    auto_apply: true
                })
            });
            
            const result = await response.json();
            
            if (result.status === 'success') {
                this.updateStatus('Data cleaning completed');
                this.displayCleaningResults(result);
                this.goToStep(4);
            } else {
                throw new Error(result.detail || 'Cleaning failed');
            }
        } catch (error) {
            this.showError(`Cleaning error: ${error.message}`);
        } finally {
            this.hideLoading();
        }
    }
    
    displayCleaningResults(result) {
        // Store cleaning results for later use
        this.cleaningResults = result;
    }
    
    // Weight Application
    async loadWeightRecommendations() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/weights/recommendations/${this.sessionId}`);
            const result = await response.json();
            
            if (result.status === 'success') {
                this.displayWeightRecommendations(result.recommendations);
            }
        } catch (error) {
            console.error('Error loading weight recommendations:', error);
        }
    }
    
    displayWeightRecommendations(recommendations) {
        const container = document.getElementById('weight-detection-result');
        let html = '';
        
        if (recommendations.detected_weight_columns.length > 0) {
            html += `<p><strong>Detected weight column:</strong> ${recommendations.detected_weight_columns[0]}</p>`;
            html += `<p><strong>Recommended method:</strong> ${recommendations.recommended_method}</p>`;
        } else {
            html += '<p>No weight column detected. Consider using equal weights or post-stratification.</p>';
        }
        
        container.innerHTML = html;
    }
    
    async previewWeights() {
        const method = document.querySelector('input[name="weight-method"]:checked').value;
        
        this.showLoading('Generating weight preview...');
        
        try {
            const response = await fetch(`${this.apiBaseUrl}/weights/preview`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    weight_method: method
                })
            });
            
            const result = await response.json();
            
            if (result.status === 'success') {
                this.displayWeightPreview(result.preview);
            }
        } catch (error) {
            this.showError(`Weight preview error: ${error.message}`);
        } finally {
            this.hideLoading();
        }
    }
    
    displayWeightPreview(preview) {
        const container = document.getElementById('weight-preview-content');
        let html = '<h4>Weight Preview</h4>';
        
        if (preview.weight_column) {
            html += `<p><strong>Weight Column:</strong> ${preview.weight_column}</p>`;
            
            if (preview.weight_distribution) {
                const dist = preview.weight_distribution;
                html += '<div class="metrics">';
                html += `<div class="metric"><span class="metric-value">${dist.mean.toFixed(2)}</span><span class="metric-label">Mean Weight</span></div>`;
                html += `<div class="metric"><span class="metric-value">${dist.min.toFixed(2)}</span><span class="metric-label">Min Weight</span></div>`;
                html += `<div class="metric"><span class="metric-value">${dist.max.toFixed(2)}</span><span class="metric-label">Max Weight</span></div>`;
                html += '</div>';
            }
            
            if (preview.effective_sample_size) {
                html += `<p><strong>Effective Sample Size:</strong> ${preview.effective_sample_size.toFixed(0)}</p>`;
            }
        }
        
        container.innerHTML = html;
    }
    
    async applyWeights() {
        const method = document.querySelector('input[name="weight-method"]:checked').value;
        
        this.showLoading('Applying survey weights...');
        
        try {
            const response = await fetch(`${this.apiBaseUrl}/weights/apply`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    weight_method: method,
                    compute_margins: true
                })
            });
            
            const result = await response.json();
            
            if (result.status === 'success') {
                this.updateStatus('Survey weights applied successfully');
                this.weightsResults = result;
                this.goToStep(5);
            } else {
                throw new Error(result.detail || 'Weight application failed');
            }
        } catch (error) {
            this.showError(`Weight application error: ${error.message}`);
        } finally {
            this.hideLoading();
        }
    }
    
    // Report Generation
    async generateReport() {
        const reportType = document.getElementById('report-type').value;
        const outputFormat = document.getElementById('output-format').value;
        const includeViz = document.getElementById('include-visualizations').checked;
        const includeData = document.getElementById('include-raw-data').checked;
        
        this.showLoading('Generating report...');
        document.getElementById('report-progress').style.display = 'block';
        
        try {
            const response = await fetch(`${this.apiBaseUrl}/report/generate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    report_type: reportType,
                    output_format: outputFormat,
                    include_visualizations: includeViz,
                    include_raw_data: includeData
                })
            });
            
            const result = await response.json();
            
            if (result.status === 'success') {
                this.updateStatus('Report generated successfully');
                this.displayReportLinks(result);
            } else {
                throw new Error(result.detail || 'Report generation failed');
            }
        } catch (error) {
            this.showError(`Report generation error: ${error.message}`);
        } finally {
            this.hideLoading();
            document.getElementById('report-progress').style.display = 'none';
        }
    }
    
    displayReportLinks(result) {
        const container = document.getElementById('report-links');
        const filename = result.report_path.split('/').pop();
        
        let html = '<div class="success-message">';
        html += `<p><strong>Report Generated Successfully!</strong></p>`;
        html += `<p>Generation time: ${result.generation_time.toFixed(2)} seconds</p>`;
        html += `<p><a href="${result.report_url}" target="_blank" class="btn primary">Download Report</a></p>`;
        html += '</div>';
        
        container.innerHTML = html;
    }
    
    // Processing Summary
    displayProcessingSummary() {
        const container = document.getElementById('final-summary');
        let html = '<h4>Processing Summary</h4>';
        
        if (this.sessionData) {
            html += `<p><strong>Dataset:</strong> ${this.sessionData.dataset_info.filename}</p>`;
            html += `<p><strong>Rows:</strong> ${this.sessionData.dataset_info.rows}</p>`;
            html += `<p><strong>Columns:</strong> ${this.sessionData.dataset_info.columns}</p>`;
        }
        
        if (this.cleaningResults) {
            html += `<p><strong>Missing values handled:</strong> ${this.cleaningResults.cleaning_summary.missing_values_before - this.cleaningResults.cleaning_summary.missing_values_after}</p>`;
        }
        
        if (this.weightsResults) {
            html += `<p><strong>Weights applied:</strong> ${this.weightsResults.weights_summary.method}</p>`;
        }
        
        container.innerHTML = html;
    }
    
    // Navigation
    goToStep(stepNumber) {
        // Hide all sections
        document.querySelectorAll('.step-section').forEach(section => {
            section.classList.remove('active');
        });
        
        // Show target section
        const targetSection = document.querySelector(`#${this.getStepSectionId(stepNumber)}`);
        if (targetSection) {
            targetSection.classList.add('active');
        }
        
        // Update progress bar
        document.querySelectorAll('.progress-step').forEach(step => {
            const stepNum = parseInt(step.dataset.step);
            step.classList.remove('active', 'completed');
            
            if (stepNum === stepNumber) {
                step.classList.add('active');
            } else if (stepNum < stepNumber) {
                step.classList.add('completed');
            }
        });
        
        this.currentStep = stepNumber;
        
        // Load step-specific data
        this.loadStepData(stepNumber);
    }
    
    getStepSectionId(stepNumber) {
        const sections = ['upload-section', 'schema-section', 'clean-section', 'weights-section', 'report-section'];
        return sections[stepNumber - 1];
    }
    
    async loadStepData(stepNumber) {
        switch (stepNumber) {
            case 3:
                await this.loadCleaningRecommendations();
                break;
            case 4:
                await this.loadWeightRecommendations();
                break;
            case 5:
                this.displayProcessingSummary();
                break;
        }
    }
    
    // Utility Functions
    updateStatus(message) {
        document.getElementById('status-content').innerHTML = `<p>${message}</p>`;
    }
    
    updateSessionInfo() {
        document.getElementById('session-id').textContent = this.sessionId;
        document.getElementById('session-start').textContent = new Date().toLocaleTimeString();
    }
    
    showLoading(message = 'Processing...') {
        document.getElementById('loading-message').textContent = message;
        document.getElementById('loading-overlay').style.display = 'flex';
    }
    
    hideLoading() {
        document.getElementById('loading-overlay').style.display = 'none';
    }
    
    showError(message) {
        document.getElementById('error-message').textContent = message;
        document.getElementById('error-modal').style.display = 'flex';
    }
    
    closeModal(modalId) {
        document.getElementById(modalId).style.display = 'none';
    }
    
    startNew() {
        location.reload();
    }
}

// Global function for closing modals
function closeModal(modalId) {
    document.getElementById(modalId).style.display = 'none';
}

// Initialize application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.preprocessor = new SurveyPreprocessor();
});
