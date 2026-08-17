// EventFlow Frontend Interactivity
document.addEventListener('DOMContentLoaded', () => {
    // Dynamic search and filter on discovery page
    const searchInput = document.getElementById('search-input');
    const categoryPills = document.querySelectorAll('.category-pills .pill');
    const eventCards = document.querySelectorAll('.events-grid .event-card');

    let currentCategory = 'all';

    function filterEvents() {
        const query = searchInput ? searchInput.value.toLowerCase().trim() : '';

        eventCards.forEach(card => {
            const title = card.getAttribute('data-title') || '';
            const desc = card.getAttribute('data-desc') || '';
            const category = card.getAttribute('data-category') || '';

            const matchesSearch = title.includes(query) || desc.includes(query);
            const matchesCategory = (currentCategory === 'all') || (category.toLowerCase() === currentCategory.toLowerCase());

            if (matchesSearch && matchesCategory) {
                card.style.display = 'flex';
            } else {
                card.style.display = 'none';
            }
        });
    }

    if (searchInput) {
        searchInput.addEventListener('input', filterEvents);
    }

    if (categoryPills.length > 0) {
        categoryPills.forEach(pill => {
            pill.addEventListener('click', () => {
                categoryPills.forEach(p => p.classList.remove('active'));
                pill.classList.add('active');
                currentCategory = pill.getAttribute('data-category');
                filterEvents();
            });
        });
    }

    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            alert.style.transition = 'opacity 0.5s ease';
            setTimeout(() => alert.remove(), 500);
        }, 5000);
    });
});
