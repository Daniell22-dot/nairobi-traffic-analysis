// Contact Form Handling
document.addEventListener('DOMContentLoaded', function() {
    const contactForm = document.getElementById('contactForm');
    
    if (contactForm) {
        contactForm.addEventListener('submit', function(e) {
            e.preventDefault();
            
            // Get form data
            const formData = {
                name: document.getElementById('name').value,
                email: document.getElementById('email').value,
                subject: document.getElementById('subject').value,
                message: document.getElementById('message').value
            };
            
            // Simple validation
            if (validateForm(formData)) {
                // Here you would typically send the data to a server
                // For now, we'll show a success message and open email client
                showSuccessMessage();
                openEmailClient(formData);
            }
        });
    }
    
    // Add click handlers for quick contact buttons
    document.querySelectorAll('.btn-whatsapp, .btn-call, .btn-email').forEach(btn => {
        btn.addEventListener('click', function(e) {
            // Analytics tracking would go here
            console.log('Contact method clicked:', this.textContent.trim());
        });
    });
});

function validateForm(data) {
    if (!data.name || !data.email || !data.subject || !data.message) {
        alert('Please fill in all fields');
        return false;
    }
    
    if (!isValidEmail(data.email)) {
        alert('Please enter a valid email address');
        return false;
    }
    
    return true;
}

function isValidEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
}

function showSuccessMessage() {
    const form = document.getElementById('contactForm');
    const originalHTML = form.innerHTML;
    
    form.innerHTML = `
        <div style="text-align: center; padding: 2rem;">
            <i class="fas fa-check-circle" style="font-size: 3rem; color: #4CAF50; margin-bottom: 1rem;"></i>
            <h3 style="color: var(--primary-color); margin-bottom: 1rem;">Message Sent Successfully!</h3>
            <p style="color: var(--text-light);">Thank you for your message. I'll get back to you soon.</p>
            <button onclick="location.reload()" class="btn btn-primary" style="margin-top: 1rem;">
                Send Another Message
            </button>
        </div>
    `;
}

function openEmailClient(formData) {
    const subject = encodeURIComponent(formData.subject);
    const body = encodeURIComponent(`Name: ${formData.name}\nEmail: ${formData.email}\n\nMessage:\n${formData.message}`);
    window.location.href = `mailto:daniel.manyasa@student.dkut.ac.ke?subject=${subject}&body=${body}`;
}

// Smooth scrolling for anchor links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }
    });
});

// Animation for contact items
const observerOptions = {
    threshold: 0.1,
    rootMargin: '0px 0px -50px 0px'
};

const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.style.opacity = '1';
            entry.target.style.transform = 'translateY(0)';
        }
    });
}, observerOptions);

// Observe contact cards for animation
document.addEventListener('DOMContentLoaded', () => {
    const contactCards = document.querySelectorAll('.contact-card');
    contactCards.forEach(card => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        card.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
        observer.observe(card);
    });
});