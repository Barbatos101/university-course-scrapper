document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('scrapeForm');
    const submitBtn = document.getElementById('submitBtn');
    const spinner = document.getElementById('spinner');
    
    if (form) {
        form.addEventListener('submit', function() {
            // Show loading state
            if (submitBtn && spinner) {
                submitBtn.disabled = true;
                spinner.classList.remove('d-none');
                submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Extracting Information...';
            }
        });
    }
    
    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
});

// API usage example function
async function scrapeAPI(universityUrl, courseQuery) {
    try {
        const response = await fetch('/api/scrape', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                university_url: universityUrl,
                course_query: courseQuery
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            console.log('Course data:', data.data);
            return data.data;
        } else {
            console.error('Error:', data.error);
            return null;
        }
    } catch (error) {
        console.error('Request failed:', error);
        return null;
    }
}
