// JavaScript for Simple RDBMS web interface

// Utility functions
function showToast(message, type = 'success') {
    // Remove existing toasts
    const existingToasts = document.querySelectorAll('.toast');
    existingToasts.forEach(toast => toast.remove());
    
    // Create toast
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <div class="toast-content">
            <i class="fas fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'}"></i>
            <span>${message}</span>
        </div>
        <button class="toast-close" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    // Add styles
    toast.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: ${type === 'success' ? '#27ae60' : '#e74c3c'};
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 6px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        display: flex;
        justify-content: space-between;
        align-items: center;
        min-width: 300px;
        z-index: 1000;
        animation: slideIn 0.3s ease;
    `;
    
    document.body.appendChild(toast);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (toast.parentElement) {
            toast.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => toast.remove(), 300);
        }
    }, 5000);
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
@keyframes slideIn {
    from {
        transform: translateX(100%);
        opacity: 0;
    }
    to {
        transform: translateX(0);
        opacity: 1;
    }
}

@keyframes slideOut {
    from {
        transform: translateX(0);
        opacity: 1;
    }
    to {
        transform: translateX(100%);
        opacity: 0;
    }
}

.toast-content {
    display: flex;
    align-items: center;
    gap: 10px;
}

.toast-close {
    background: none;
    border: none;
    color: white;
    cursor: pointer;
    font-size: 1rem;
    margin-left: 1rem;
    opacity: 0.8;
}

.toast-close:hover {
    opacity: 1;
}
`;
document.head.appendChild(style);

// Table operations
async function loadTableData(tableName) {
    const response = await fetch(`/table/${tableName}`);
    return await response.json();
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', function() {
    // Add syntax highlighting to code blocks
    document.querySelectorAll('pre code').forEach(block => {
        // Simple SQL syntax highlighting
        const sql = block.textContent;
        let highlighted = sql;
        
        // Keywords (simplified)
        const keywords = [
            'SELECT', 'FROM', 'WHERE', 'INSERT', 'INTO', 'VALUES',
            'UPDATE', 'SET', 'DELETE', 'CREATE', 'TABLE', 'DROP',
            'PRIMARY', 'KEY', 'UNIQUE', 'NOT', 'NULL', 'AND', 'OR',
            'JOIN', 'ON', 'ORDER', 'BY', 'ASC', 'DESC', 'LIMIT',
            'INTEGER', 'FLOAT', 'STRING', 'TEXT', 'BOOLEAN', 'DATETIME'
        ];
        
        keywords.forEach(keyword => {
            const regex = new RegExp(`\\b(${keyword})\\b`, 'gi');
            highlighted = highlighted.replace(regex, '<span class="sql-keyword">$1</span>');
        });
        
        // Strings
        highlighted = highlighted.replace(/'([^']*)'/g, '<span class="sql-string">\'$1\'</span>');
        
        // Numbers
        highlighted = highlighted.replace(/\b(\d+\.?\d*)\b/g, '<span class="sql-number">$1</span>');
        
        // Comments
        highlighted = highlighted.replace(/--.*$/gm, '<span class="sql-comment">$&</span>');
        
        block.innerHTML = highlighted;
    });
    
    // Add styles for syntax highlighting
    const highlightStyles = document.createElement('style');
    highlightStyles.textContent = `
        .sql-keyword { color: #c678dd; font-weight: bold; }
        .sql-string { color: #98c379; }
        .sql-number { color: #d19a66; }
        .sql-comment { color: #5c6370; font-style: italic; }
    `;
    document.head.appendChild(highlightStyles);
});