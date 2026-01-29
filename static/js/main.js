function fetchEvents() {
    fetch('/events')
        .then(response => response.json())
        .then(data => {
            const listContainer = document.getElementById('events-list');

            if (data.length === 0) {
                listContainer.innerHTML = '<div class="loading">No events found yet. Waiting for webhooks...</div>';
                return;
            }

            // Clear current list logic - typically we might want to append, but "display latest changes" 
            // usually implies showing the current state of the DB's latest 10.
            // Requirement: "The UI will keep pulling data... and display the latest changes"
            listContainer.innerHTML = '';

            data.forEach(event => {
                const card = document.createElement('div');
                card.className = 'event-card';

                let message = '';
                let tagClass = '';

                // Format: {author} pushed to {to_branch} on {timestamp}
                // Format: {author} submitted a pull request from {from_branch} to {to_branch} on {timestamp}
                // Format: {author} merged branch {from_branch} to {to_branch} on {timestamp}

                const author = `<span class="highlight">"${event.author}"</span>`;
                const toBranch = `<span class="highlight">"${event.to_branch}"</span>`;
                const fromBranch = `<span class="highlight">"${event.from_branch}"</span>`;
                const timestamp = event.timestamp;

                if (event.action === 'PUSH') {
                    tagClass = 'tag-push';
                    message = `${author} pushed to ${toBranch} on ${timestamp}`;
                } else if (event.action === 'PULL_REQUEST') {
                    tagClass = 'tag-pr';
                    message = `${author} submitted a pull request from ${fromBranch} to ${toBranch} on ${timestamp}`;
                } else if (event.action === 'MERGE') {
                    tagClass = 'tag-merge';
                    // Note: PDF example says: "Travis" merged branch "dev" to "master" on ...
                    message = `${author} merged branch ${fromBranch} to ${toBranch} on ${timestamp}`;
                }

                card.innerHTML = `
                    <div class="event-text">
                        <span class="tag ${tagClass}">${event.action.replace('_', ' ')}</span>
                        ${message}
                    </div>
                `;

                listContainer.appendChild(card);
            });
        })
        .catch(err => {
            console.error('Error fetching events:', err);
        });
}

// Initial fetch
fetchEvents();

// Poll every 15 seconds
setInterval(fetchEvents, 15000);
