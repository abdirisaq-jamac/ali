// EMS - Employee Management System JavaScript

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function () {
    initializeApp();
});

function initializeApp() {
    // Add active class to current nav link
    highlightActiveNav();

    // Initialize tooltips if Bootstrap is available
    if (typeof bootstrap !== 'undefined') {
        var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }

    // Handle attendance form status changes
    const statusSelect = document.getElementById('status-select');
    if (statusSelect) {
        statusSelect.addEventListener('change', handleStatusChange);
        // Trigger on page load
        handleStatusChange.call(statusSelect);
    }

    // Handle employee select changes
    const employeeSelect = document.getElementById('employee-select');
    if (employeeSelect) {
        employeeSelect.addEventListener('change', handleEmployeeChange);
    }

    // Auto-dismiss alerts after 5 seconds
    setTimeout(function () {
        const alerts = document.querySelectorAll('.alert');
        alerts.forEach(function (alert) {
            alert.style.animation = 'slideOut 0.5s ease-out';
            setTimeout(function () {
                alert.remove();
            }, 500);
        });
    }, 5000);

    // Add animation to stat cards
    animateStatCards();

    // Handle confirmation dialogs
    setupConfirmDialogs();
    // Add event listeners for time inputs
    const timeInInput = document.getElementById('time-in');
    const timeOutInput = document.getElementById('time-out');

    if (timeInInput) {
        timeInInput.addEventListener('change', calculateAttendance);
        timeInInput.addEventListener('input', calculateAttendance);
    }

    if (timeOutInput) {
        timeOutInput.addEventListener('change', calculateAttendance);
        timeOutInput.addEventListener('input', calculateAttendance);
    }
}

// Highlight active navigation link
function highlightActiveNav() {
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.nav-link');

    navLinks.forEach(function (link) {
        const linkPath = link.getAttribute('href');
        if (currentPath === linkPath || currentPath.startsWith(linkPath) && linkPath !== '/') {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });
}

// Handle attendance status change
function handleStatusChange() {
    const status = this.value;
    const timeInField = document.getElementById('time-in');
    const timeOutField = document.getElementById('time-out');

    if (!timeInField || !timeOutField) return;

    if (status === 'Absent') {
        timeInField.value = '';
        timeOutField.value = '';
        timeInField.disabled = true;
        timeOutField.disabled = true;
        timeInField.required = false;
        timeOutField.required = false;
        calculateAttendance(); // Recalculate for absent
    } else {
        timeInField.disabled = false;
        timeOutField.disabled = false;
        timeInField.required = true;
        timeOutField.required = true;
    }
}

// Handle employee selection change (for attendance form)
function handleEmployeeChange() {
    const employeeId = this.value;
    if (!employeeId) return;

    // Fetch employee info and display
    fetch(`/api/employee/${employeeId}/`)
        .then(response => response.json())
        .then(data => {
            displayEmployeeInfo(data);
        })
        .catch(error => {
            console.error('Error fetching employee info:', error);
        });
}

// Display employee information
function displayEmployeeInfo(data) {
    const container = document.getElementById('employee-info-display');
    if (!container) return;

    container.innerHTML = `
        <div class="card">
            <div class="d-flex align-items-center gap-3">
                ${data.image_url ? `<img src="${data.image_url}" class="employee-img-large" alt="${data.name}">` : '<div class="employee-img-large bg-primary text-white d-flex align-items-center justify-content-center"><i class="fas fa-user fa-3x"></i></div>'}
                <div>
                    <h4>${data.name}</h4>
                    <p class="text-secondary mb-1"><strong>ID:</strong> ${data.employee_id}</p>
                    <p class="text-secondary"><strong>Title:</strong> ${data.title}</p>
                </div>
            </div>
        </div>
    `;
}

// Animate stat cards on page load
function animateStatCards() {
    const statCards = document.querySelectorAll('.stat-card');
    statCards.forEach(function (card, index) {
        card.style.animationDelay = `${index * 0.1}s`;
        card.style.animation = 'fadeInUp 0.6s ease-out forwards';
    });
}

// Setup confirmation dialogs for delete actions
function setupConfirmDialogs() {
    const deleteButtons = document.querySelectorAll('[data-confirm]');
    deleteButtons.forEach(function (button) {
        button.addEventListener('click', function (e) {
            const message = this.getAttribute('data-confirm');
            if (!confirm(message)) {
                e.preventDefault();
            }
        });
    });
}

// Calculate attendance in real-time (for attendance form)
function calculateAttendance() {
    const timeIn = document.getElementById('time-in');
    const timeOut = document.getElementById('time-out');
    const statusSelect = document.getElementById('status-select');

    if (!timeIn || !timeOut || !statusSelect) return;

    const timeInValue = timeIn.value;
    const timeOutValue = timeOut.value;
    const statusValue = statusSelect.value;
    const totalHours = 4;

    if (statusValue === 'Absent') {
        displayAttendanceCalculation({
            present_hours: 0,
            absent_hours: totalHours,
            late_time: 0
        });
        return;
    }

    if (!timeInValue || !timeOutValue) return;

    // Parse times
    const [inHours, inMinutes] = timeInValue.split(':').map(Number);
    const [outHours, outMinutes] = timeOutValue.split(':').map(Number);

    const timeInDate = new Date(0, 0, 0, inHours, inMinutes);
    const timeOutDate = new Date(0, 0, 0, outHours, outMinutes);
    const workStart = new Date(0, 0, 0, 8, 0); // 8:00 AM

    // Fix for cross-day times or invalid ranges
    if (timeOutDate < timeInDate) {
        // Assume invalid if out time is before in time
        displayAttendanceCalculation({
            present_hours: 0,
            absent_hours: totalHours,
            late_time: 0
        });
        return;
    }

    // Calculate hours worked (in whole hours)
    const diffMs = timeOutDate - timeInDate;
    // Use Math.floor to get whole hours worked
    const hoursWorked = Math.floor(diffMs / (1000 * 60 * 60));

    // Calculate late time (in whole hours)
    const lateDiffMs = timeInDate - workStart;
    let lateHours = lateDiffMs > 0 ? Math.floor(lateDiffMs / (1000 * 60 * 60)) : 0;

    // Ignore negligible late time (less than 1 min)
    // Note: for display, we show whole hours (0, 1, etc.)
    // But we might want to flag it? For now, we match backend logic.

    // Calculate present and absent hours
    const presentHours = Math.min(hoursWorked, totalHours);
    const absentHours = Math.max(totalHours - presentHours, 0);

    displayAttendanceCalculation({
        present_hours: presentHours,
        absent_hours: absentHours,
        late_time: lateHours
    });
}

// Display attendance calculation results
function displayAttendanceCalculation(data) {
    const container = document.getElementById('attendance-calculation');
    if (!container) return;

    container.innerHTML = `
        <div class="card mt-3">
            <div class="card-header">
                <h5 class="card-title"><i class="fas fa-calculator"></i> Calculated Attendance</h5>
            </div>
            <div class="row">
                <div class="col">
                    <div class="stat-card success">
                        <div class="stat-icon"><i class="fas fa-check-circle"></i></div>
                        <div class="stat-value">${data.present_hours}</div>
                        <div class="stat-label">Present Hours</div>
                    </div>
                </div>
                <div class="col">
                    <div class="stat-card danger">
                        <div class="stat-icon"><i class="fas fa-times-circle"></i></div>
                        <div class="stat-value">${data.absent_hours}</div>
                        <div class="stat-label">Absent Hours</div>
                    </div>
                </div>
                <div class="col">
                    <div class="stat-card warning">
                        <div class="stat-icon"><i class="fas fa-clock"></i></div>
                        <div class="stat-value">${data.late_time}</div>
                        <div class="stat-label">Late Time (hrs)</div>
                    </div>
                </div>
            </div>
        </div>
    `;
}


// Print function
function printReport() {
    window.print();
}

// Export functions
function exportToPDF() {
    const params = new URLSearchParams(window.location.search);
    window.location.href = '/reports/export/pdf/?' + params.toString();
}

function exportToExcel() {
    const params = new URLSearchParams(window.location.search);
    window.location.href = '/reports/export/excel/?' + params.toString();
}

// Slide out animation for alerts
const slideOutKeyframes = `
    @keyframes slideOut {
        from {
            opacity: 1;
            transform: translateX(0);
        }
        to {
            opacity: 0;
            transform: translateX(100px);
        }
    }
`;

// Add animation to stylesheet
const style = document.createElement('style');
style.textContent = slideOutKeyframes;
document.head.appendChild(style);
