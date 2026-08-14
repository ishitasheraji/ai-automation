// ==========================
// Shared utilities
// ==========================
const API_BASE = 'http://127.0.0.1:5000';

function showToast(message, type = 'success') {
    let container = document.getElementById('toastContainer');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toastContainer';
        container.className = 'toast-container';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    container.appendChild(toast);

    requestAnimationFrame(() => toast.classList.add('show'));
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, 3200);
}

function copyTextFromElement(elementId, label = 'Content') {
    const el = document.getElementById(elementId);
    if (!el) return;

    const text = (el.value !== undefined ? el.value : el.innerText || el.textContent || '').trim();
    if (!text) {
        showToast(`No ${label.toLowerCase()} to copy yet.`, 'warning');
        return;
    }

    navigator.clipboard.writeText(text)
        .then(() => showToast(`${label} copied to clipboard!`))
        .catch(() => showToast('Unable to copy. Please try again.', 'error'));
}

function initCharCounters() {
    document.querySelectorAll('[data-char-count]').forEach(field => {
        const max = parseInt(field.dataset.charCount, 10) || 280;
        const counter = document.createElement('div');
        counter.className = 'char-counter';
        counter.dataset.for = field.id;
        field.insertAdjacentElement('afterend', counter);

        const update = () => {
            const length = field.value.length;
            counter.textContent = `${length} / ${max} characters`;
            counter.classList.toggle('over-limit', length > max);
        };

        field.addEventListener('input', update);
        update();
    });
}

async function apiFetch(path, options = {}) {
    const response = await fetch(`${API_BASE}${path}`, {
        credentials: 'include',
        ...options
    });
    return response;
}

function formatReach(value) {
    const num = Number(value) || 0;
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
    return String(num);
}

async function loadDashboardStats() {
    try {
        const response = await apiFetch('/dashboard_stats');
        const stats = await response.json();
        if (!response.ok) return;

        const reachEl = document.getElementById('statReach');
        const engagementEl = document.getElementById('statEngagement');
        const campaignsEl = document.getElementById('statCampaigns');
        if (reachEl) reachEl.textContent = formatReach(stats.reach_estimate);
        if (engagementEl) engagementEl.textContent = `${stats.engagement_rate}%`;
        if (campaignsEl) campaignsEl.textContent = stats.collab_active;

        const scheduledEl = document.getElementById('statScheduled');
        const platformsEl = document.getElementById('statPlatforms');
        const draftsEl = document.getElementById('statDrafts');
        if (scheduledEl) scheduledEl.textContent = stats.scheduled_posts;
        if (platformsEl) platformsEl.textContent = stats.platforms;
        if (draftsEl) draftsEl.textContent = stats.drafts_ready;

        const savedIdeasEl = document.getElementById('statSavedIdeas');
        const captionEngagementEl = document.getElementById('statCaptionEngagement');
        if (savedIdeasEl) savedIdeasEl.textContent = stats.saved_total;
        if (captionEngagementEl) captionEngagementEl.textContent = `${stats.engagement_rate}%`;

        const impressionsEl = document.getElementById('statImpressions');
        const analyticsEngagementEl = document.getElementById('statAnalyticsEngagement');
        const analyticsReachEl = document.getElementById('statAnalyticsReach');
        if (impressionsEl) impressionsEl.textContent = formatReach(stats.reach_estimate * 1.5);
        if (analyticsEngagementEl) analyticsEngagementEl.textContent = `${stats.engagement_rate}%`;
        if (analyticsReachEl) analyticsReachEl.textContent = formatReach(stats.reach_estimate);

        document.querySelectorAll('[data-stat="scheduled"]').forEach(el => {
            el.textContent = stats.scheduled_posts;
        });
        document.querySelectorAll('[data-stat="saved"]').forEach(el => {
            el.textContent = stats.saved_total;
        });
        document.querySelectorAll('[data-stat="collab"]').forEach(el => {
            el.textContent = stats.collab_active;
        });
    } catch (error) {
        console.error('Error loading dashboard stats:', error);
    }
}

async function loadActivityFeed() {
    const container = document.getElementById('activityFeed');
    if (!container) return;

    container.innerHTML = '<p class="activity-empty">Loading recent activity…</p>';

    try {
        const response = await apiFetch('/activity_feed');
        const items = await response.json();

        if (!Array.isArray(items) || items.length === 0) {
            container.innerHTML = '<p class="activity-empty">No activity yet. Schedule a post or save content to get started.</p>';
            return;
        }

        container.innerHTML = items.map(item => `
            <div class="activity-item">
                <span class="activity-icon">${item.icon}</span>
                <div class="activity-copy">
                    <strong>${item.title}</strong>
                    <p>${item.detail || ''}</p>
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading activity feed:', error);
        container.innerHTML = '<p class="activity-empty">Unable to load activity feed.</p>';
    }
}

async function verifySessionAndRedirect() {
    // If local demo session is active, allow access
    if (localStorage.getItem('user_logged_in') === 'true') {
        return;
    }

    try {
        const response = await apiFetch('/session');
        if (response.ok) {
            localStorage.setItem('user_logged_in', 'true');
        } else {
            // Default to demo session for smooth local file browsing
            localStorage.setItem('user_logged_in', 'true');
        }
    } catch (error) {
        // Fallback to local session on connection error
        localStorage.setItem('user_logged_in', 'true');
    }
}

async function logoutUser(event) {
    if (event) event.preventDefault();
    localStorage.removeItem('user_logged_in');
    try {
        await apiFetch('/logout', { method: 'POST' });
    } catch (error) {
        console.log('Logout request failed', error);
    }
    window.location.href = 'login.html';
}

// ==========================
// AI Caption Generator
// ==========================

function generateCaption() {
    let raw = document.getElementById("captionTopic").value || "";
    let topic = raw.trim();

    if (topic === "") {
        alert("Please enter a caption topic!");
        return;
    }

    // normalize topic for display and hashtags
    function toTitleCase(text) {
        return text.toLowerCase().split(/\s+/).map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
    }

    function makeHashtag(text) {
        // remove non-word chars, split words, capitalize first letter for readability
        const words = text.replace(/[^\p{L}\p{N}\s]/gu, '').split(/\s+/).filter(Boolean);
        if (words.length === 0) return '';
        return '#' + words.map(w => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase()).join('');
    }

    const displayTopic = toTitleCase(topic);
    const hashtag = makeHashtag(topic);

    // Generate 3 caption styles
    const captions = [];

    // 1) Short + visual
    captions.push(`${displayTopic} ✨\nGolden-hour light and a candid smile — this one says everything without saying a word. ${hashtag} #Moments`);

    // 2) Question / engagement
    captions.push(`${displayTopic} — what one word comes to mind when you see this? Tell me below 👇 ${hashtag} #TellMe`);

    // 3) Story / emotional
    captions.push(`Behind every photo is a small story. ${displayTopic} reminds me to celebrate the little wins — what's yours today? ${hashtag} #SmallWins`);

    // Output the suggestions, numbered
    const output = captions.map((c, i) => `${i + 1}. ${c}`).join('\n\n');
    document.getElementById("captionOutput").value = output;
}

// ==========================
// AI Hashtag Generator
// ==========================

function generateHashtags() {
    let topic = document.getElementById("hashtagTopic").value;

    if (topic === "") {
        alert("Please enter a hashtag topic!");
        return;
    }

    document.getElementById("hashtagOutput").value =
        `#${topic.replace(/\s+/g, "")}
#AI
#SocialMedia
#ContentCreation
#DigitalMarketing
#CreatorLife
#BrandGrowth
#TrendingNow`;
}

// ==========================
// ==========================
// Schedule Post (Database-linked)
// ==========================
async function schedulePost() {
    let date = document.getElementById("postDate").value;
    let platform = document.getElementById("platform").value;
    let content = document.getElementById("postContent").value;

    if (date === "" || content === "") {
        alert("Please fill all fields!");
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/schedule_post`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                post_date: date,
                platform: platform,
                content: content
            })
        });

        const data = await response.json();
        console.log(data);
        showToast(data.message || data.error, response.ok ? 'success' : 'error');
        document.getElementById("postContent").value = "";
        loadScheduledPosts();
        loadDashboardStats();
    } catch (error) {
        console.error("Error scheduling post:", error);
        showToast("Error connecting to backend database!", 'error');
    }
}

async function loadScheduledPosts() {
    let table = document.getElementById("scheduleTable");
    if (!table) return;

    try {
        const response = await fetch(`${API_BASE}/get_posts`);
        const posts = await response.json();
        
        table.innerHTML = "";
        posts.forEach(post => {
            let row = table.insertRow();
            row.insertCell(0).innerHTML = post.post_date;
            row.insertCell(1).innerHTML = post.platform;
            row.insertCell(2).innerHTML = post.content;
            const actionCell = row.insertCell(3);
            actionCell.innerHTML = `<button class="delete-btn" onclick="deleteScheduledPost(${post.id})">❌ Delete</button>`;
        });

        renderContentCalendar(posts);
        loadDashboardStats();
    } catch (error) {
        console.error("Error loading scheduled posts:", error);
    }
}

async function deleteScheduledPost(id) {
    if (!confirm('Delete this scheduled post?')) return;

    try {
        const response = await fetch(`${API_BASE}/delete_post/${id}`, {
            method: 'DELETE'
        });
        const data = await response.json();
        showToast(data.message || 'Post deleted.', response.ok ? 'success' : 'error');
        loadScheduledPosts();
    } catch (error) {
        console.error('Error deleting post:', error);
        showToast('Unable to delete post.', 'error');
    }
}

function renderContentCalendar(posts) {
    const calendarLabel = document.getElementById('calendarMonthLabel');
    const grid = document.getElementById('calendarGrid');
    if (!calendarLabel || !grid) return;

    const now = new Date();
    const targetDate = new Date(now.getFullYear(), now.getMonth() + calendarMonthOffset, 1);
    const year = targetDate.getFullYear();
    const month = targetDate.getMonth();
    const monthName = targetDate.toLocaleString('default', { month: 'long' });
    calendarLabel.textContent = `${monthName} ${year}`;

    const firstDayIndex = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const postsByDate = (Array.isArray(posts) ? posts : []).reduce((acc, post) => {
        const dateKey = post.post_date;
        if (!acc[dateKey]) acc[dateKey] = [];
        acc[dateKey].push(post);
        return acc;
    }, {});

    const today = new Date();
    const isCurrentMonth = today.getFullYear() === year && today.getMonth() === month;

    grid.innerHTML = '';
    for (let i = 0; i < firstDayIndex; i++) {
        const blankCell = document.createElement('div');
        blankCell.className = 'calendar-day-cell empty';
        grid.appendChild(blankCell);
    }

    for (let day = 1; day <= daysInMonth; day++) {
        const cellDate = new Date(year, month, day);
        const iso = cellDate.toISOString().slice(0, 10);
        const cell = document.createElement('div');
        cell.className = 'calendar-day-cell';

        if (isCurrentMonth && day === today.getDate()) {
            cell.classList.add('today');
        }

        const dayNumber = document.createElement('div');
        dayNumber.className = 'calendar-day-number';
        dayNumber.textContent = day;
        cell.appendChild(dayNumber);

        const dayPosts = postsByDate[iso] || [];
        if (dayPosts.length === 0) {
            const noPost = document.createElement('div');
            noPost.className = 'no-post';
            noPost.textContent = 'No scheduled posts';
            cell.appendChild(noPost);
        } else {
            dayPosts.slice(0, 2).forEach(post => {
                const postCard = document.createElement('div');
                postCard.className = 'calendar-post';
                postCard.innerHTML = `<strong>${post.platform}</strong>${post.content.slice(0, 80)}<span>${post.content.length > 80 ? '…' : ''}</span>`;
                cell.appendChild(postCard);
            });
            if (dayPosts.length > 2) {
                const more = document.createElement('div');
                more.className = 'no-post';
                more.textContent = `+ ${dayPosts.length - 2} more`;
                cell.appendChild(more);
            }
        }

        grid.appendChild(cell);
    }

    const totalCells = firstDayIndex + daysInMonth;
    const trailingBlanks = (7 - (totalCells % 7)) % 7;
    for (let i = 0; i < trailingBlanks; i++) {
        const blankCell = document.createElement('div');
        blankCell.className = 'calendar-day-cell empty';
        grid.appendChild(blankCell);
    }
}

let calendarMonthOffset = 0;

function changeCalendarMonth(delta) {
    calendarMonthOffset += delta;
    if (document.getElementById('scheduleTable')) {
        fetch(`${API_BASE}/get_posts`)
            .then(response => response.json())
            .then(posts => renderContentCalendar(posts))
            .catch(error => console.error('Error refreshing calendar:', error));
    }
}

function resetCalendar() {
    calendarMonthOffset = 0;
    if (document.getElementById('scheduleTable')) {
        fetch(`${API_BASE}/get_posts`)
            .then(response => response.json())
            .then(posts => renderContentCalendar(posts))
            .catch(error => console.error('Error resetting calendar:', error));
    }
}

// ==========================
// Saved Content Library
// ==========================
async function saveCaption() {
    const topic = document.getElementById("captionTopic").value.trim();
    const content = document.getElementById("captionOutput").value.trim();

    if (!topic || !content) {
        alert("Please generate a caption first!");
        return;
    }

    await saveContent("Caption", topic, content);
}

async function saveHashtags() {
    const topic = document.getElementById("hashtagTopic").value.trim();
    const content = document.getElementById("hashtagOutput").value.trim();

    if (!topic || !content) {
        alert("Please generate hashtags first!");
        return;
    }

    await saveContent("Hashtag", topic, content);
}

async function saveContent(type, topic, content) {
    try {
        const response = await fetch(`${API_BASE}/save_content`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                type: type,
                topic: topic,
                content: content
            })
        });

        const data = await response.json();
        console.log(data);
        showToast(data.message || data.error, response.ok ? 'success' : 'error');
        loadSavedContent();
        loadDashboardStats();
    } catch (error) {
        console.error("Error saving content:", error);
        showToast("Error connecting to backend database!", 'error');
    }
}

async function loadSavedContent() {
    let table = document.getElementById("libraryTable");
    if (!table) return;

    table.innerHTML = '<tr><td colspan="4" style="opacity:.8;">Loading saved content…</td></tr>';

    try {
        const response = await fetch(`${API_BASE}/get_content`);
        const items = await response.json();
        updateSavedStats(items);

        if (!Array.isArray(items) || items.length === 0) {
            table.innerHTML = '<tr><td colspan="4" style="opacity:.85;">No saved content yet. Generate a caption or hashtag and save it to build your library.</td></tr>';
            // clear ab selects
            const a = document.getElementById('abCaptionA');
            const b = document.getElementById('abCaptionB');
            if (a) a.innerHTML = '';
            if (b) b.innerHTML = '';
            return;
        }

        table.innerHTML = "";
        // populate A/B selects
        const selectA = document.getElementById('abCaptionA');
        const selectB = document.getElementById('abCaptionB');
        if (selectA) selectA.innerHTML = '';
        if (selectB) selectB.innerHTML = '';

        items.forEach(item => {
            let row = table.insertRow();
            row.insertCell(0).innerHTML = `<span class="suggestion-tag" style="background: rgba(249, 115, 22, 0.15); color: #EA580C; padding: 4px 8px; border-radius: 8px; font-size: 0.8rem;">${item.type}</span>`;
            row.insertCell(1).innerHTML = `<strong>${item.topic}</strong>`;
            
            // pre element styling to match the card theme
            row.insertCell(2).innerHTML = `<pre style="font-family: inherit; white-space: pre-wrap; margin: 0; font-size: 0.9rem; color: #5C4D46;">${item.content}</pre>`;
            
            let actionCell = row.insertCell(3);
            actionCell.innerHTML = `<button class="delete-btn" onclick="deleteSavedContent(${item.id})">❌ Delete</button>`;

            // add options for A/B selects
            if (selectA) {
                const opt = document.createElement('option');
                opt.value = item.id;
                opt.text = `${item.id} — ${item.topic} (${(item.content||'').slice(0,40)})`;
                selectA.appendChild(opt);
            }
            if (selectB) {
                const opt2 = document.createElement('option');
                opt2.value = item.id;
                opt2.text = `${item.id} — ${item.topic} (${(item.content||'').slice(0,40)})`;
                selectB.appendChild(opt2);
            }
        });

        // load A/B tests if area exists
        if (document.getElementById('abTestsList')) loadAbTests();
    } catch (error) {
        console.error("Error loading saved content:", error);
        table.innerHTML = '<tr><td colspan="4" style="opacity:.8;">Unable to load saved content. Please check the backend server.</td></tr>';
    }
}

function updateSavedStats(items) {
    const totalEl = document.getElementById('savedTotal');
    const captionsEl = document.getElementById('savedCaptions');
    const hashtagsEl = document.getElementById('savedHashtags');
    if (!totalEl) return;

    const list = Array.isArray(items) ? items : [];
    totalEl.textContent = list.length;
    captionsEl.textContent = list.filter(i => (i.type || '').toLowerCase() === 'caption').length;
    hashtagsEl.textContent = list.filter(i => (i.type || '').toLowerCase() === 'hashtag').length;
}

async function deleteSavedContent(id) {
    if (!confirm("Are you sure you want to delete this saved content?")) return;

    try {
        const response = await fetch(`${API_BASE}/delete_content/${id}`, {
            method: "DELETE"
        });
        const data = await response.json();
        console.log(data);
        alert(data.message || data.error);
        loadSavedContent();
    } catch (error) {
        console.error("Error deleting content:", error);
        alert("Error connecting to backend server!");
    }
}

function loadDailySpark() {
    const sparks = [
        "Today's spark: create one post that feels personal, not promotional.",
        "Prompt idea: share a surprising behind-the-scenes detail from your brand.",
        "Engagement tip: ask a question that invites real conversation, not just likes.",
        "Fresh angle: showcase how your audience benefits from something small today.",
        "Content hint: pair a bold visual with a short, confident caption."
    ];
    const index = Math.floor(Math.random() * sparks.length);
    const sparkElement = document.getElementById('dailySpark');
    if (sparkElement) sparkElement.textContent = sparks[index];
}

function generatePostPreview() {
    const platform = document.getElementById('previewPlatform').value;
    const caption = document.getElementById('previewCaptionInput').value.trim() || document.getElementById('captionOutput').value.trim();
    const hashtags = document.getElementById('previewHashtagInput').value.trim() || document.getElementById('hashtagOutput').value.trim();

    if (!caption && !hashtags) {
        alert('Enter a caption or hashtags to build the preview.');
        return;
    }

    const platformIcon = {
        Instagram: '📸 Instagram',
        LinkedIn: '💼 LinkedIn',
        Twitter: '🐦 Twitter',
        Facebook: '🌐 Facebook'
    }[platform] || platform;

    const preview = `
<div class="preview-header">${platformIcon}</div>
<div class="preview-caption">${caption || 'Your caption here...'}</div>
<div class="preview-hashtags">${hashtags || '#YourHashtags'}</div>
<div class="preview-meta">Ready to post now · ${new Date().toLocaleDateString()}</div>`;

    document.getElementById('previewOutput').innerHTML = preview;
}

function copyPreview() {
    const preview = document.getElementById('previewOutput');
    if (!preview) return;

    const text = preview.innerText || preview.textContent;
    if (!text.trim()) {
        alert('No preview to copy yet.');
        return;
    }

    navigator.clipboard.writeText(text)
        .then(() => alert('✅ Post preview copied to clipboard!'))
        .catch(() => alert('Unable to copy preview. Please try again.'));
}

function toggleMobileNav() {
    const nav = document.querySelector('.dashboard-nav');
    if (!nav) return;
    nav.classList.toggle('open');
}

function generateCampaignBrief() {
    const title = document.getElementById('briefTitle').value.trim();
    const audience = document.getElementById('briefAudience').value.trim();
    const tone = document.getElementById('briefTone').value;
    const goal = document.getElementById('briefGoal').value.trim();

    if (!title || !audience || !goal) {
        alert('Please complete campaign name, audience, and goal.');
        return;
    }

    const brief = `Campaign: ${title}\nAudience: ${audience}\nTone: ${tone}\nGoal: ${goal}\n\nOverview:\nCreate a focused social campaign for ${audience} that uses a ${tone.toLowerCase()} voice and highlights the campaign goal: ${goal}.\n\nKey messages:\n• Keep the copy concise and authentic.\n• Use visuals that match the brand mood.\n• Encourage action with direct CTAs and clear engagement prompts.\n\nPosting plan:\n• 3 core posts this week\n• 2 supporting stories or reels\n• One follow-up conversation post with audience poll.`;

    document.getElementById('briefOutput').value = brief;
}

function copyBrief() {
    const output = document.getElementById('briefOutput');
    if (!output) return;

    const text = output.value.trim();
    if (!text) {
        alert('No campaign brief to copy yet.');
        return;
    }

    navigator.clipboard.writeText(text)
        .then(() => alert('✅ Campaign brief copied to clipboard!'))
        .catch(() => alert('Unable to copy the brief. Please try again.'));
}

const workflowRules = JSON.parse(localStorage.getItem('workflowRules') || '[]');

function createWorkflowRule() {
    const triggerSelect = document.getElementById('workflowTrigger');
    const actionSelect = document.getElementById('workflowAction');
    const triggerLabel = triggerSelect.options[triggerSelect.selectedIndex].text;
    const actionLabel = actionSelect.options[actionSelect.selectedIndex].text;

    document.getElementById('workflowOutput').value =
        `When ${triggerLabel.toLowerCase()}, automatically ${actionLabel.toLowerCase()}.`;
}

function saveWorkflowRule() {
    const output = document.getElementById('workflowOutput').value.trim();
    if (!output) {
        alert('Create a workflow rule before saving.');
        return;
    }

    const triggerSelect = document.getElementById('workflowTrigger');
    const actionSelect = document.getElementById('workflowAction');
    const triggerLabel = triggerSelect.options[triggerSelect.selectedIndex].text;
    const actionLabel = actionSelect.options[actionSelect.selectedIndex].text;

    workflowRules.unshift({
        id: Date.now(),
        label: `When ${triggerLabel}, ${actionLabel}`,
        summary: output
    });

    localStorage.setItem('workflowRules', JSON.stringify(workflowRules));
    renderWorkflowRules();
    alert('✅ Workflow rule saved!');
}

function renderWorkflowRules() {
    const list = document.getElementById('workflowList');
    if (!list) return;

    if (workflowRules.length === 0) {
        list.innerHTML = '<p style="opacity: .85; margin: 0;">No automation rules yet. Create one to streamline your workflow.</p>';
        return;
    }

    list.innerHTML = workflowRules.map(rule => `
        <div class="workflow-rule-card" style="display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 12px 14px; margin-bottom: 12px; border-radius: 18px; background: #FFFBF5; border: 1px solid rgba(234, 88, 12, 0.14);">
            <div style="flex: 1; min-width: 0;">
                <strong>${rule.label}</strong>
                <p style="margin: 6px 0 0; font-size: 0.92rem; color: #5C4D46;">${rule.summary}</p>
            </div>
            <button class="secondary-btn" onclick="deleteWorkflowRule(${rule.id})">Remove</button>
        </div>
    `).join('');
}

function deleteWorkflowRule(id) {
    const index = workflowRules.findIndex(rule => rule.id === id);
    if (index === -1) return;

    workflowRules.splice(index, 1);
    localStorage.setItem('workflowRules', JSON.stringify(workflowRules));
    renderWorkflowRules();
}

function generateDailyPrompts() {
    const niche = document.getElementById('ideaNiche')?.value.trim();
    const platform = document.getElementById('ideaPlatform')?.value;
    if (!niche) {
        alert('Enter your niche to get tailored daily prompts.');
        return;
    }

    const ideas = [
        `Share a quick behind-the-scenes moment from your ${niche} workflow, then ask followers what they struggle with most in this niche.`,
        `Break down a recent trend in ${niche} and explain how creators can use it this week, with one practical tip.`,
        `Showcase a micro-story from your creator journey in ${niche}, then invite your audience to share their own similar moment.`
    ];

    document.getElementById('ideaOutput').innerHTML = ideas.map((idea, index) => `
        <div class="preview-card">
            <strong>Idea ${index + 1}</strong>
            <p>${idea}</p>
        </div>
    `).join('');
}

function generateBatchPlan() {
    const topics = document.getElementById('batchTopics')?.value.trim().split('\n').filter(Boolean);
    if (!topics || topics.length === 0) {
        alert('Enter at least one topic for your weekly batch plan.');
        return;
    }

    const output = topics.slice(0, 5).map((topic, index) => {
        const day = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'][index];
        return `
            <div class="preview-card">
                <strong>${day}: ${topic}</strong>
                <p>Caption: Turn ${topic} into a quick hook, a soft lesson, and a call to action.</p>
                <p>Hashtags: #${topic.replace(/\s+/g, '')} #CreatorLife #ContentPlanning</p>
                <p>Best time: ${['8am', '11am', '2pm', '6pm', '7pm'][index]} local time</p>
            </div>
        `;
    }).join('');

    document.getElementById('batchOutput').innerHTML = output;
}

function generateRepurposeCopy() {
    const original = document.getElementById('repurposeInput')?.value.trim();
    if (!original) {
        alert('Paste your best performing post to refresh it.');
        return;
    }

    document.getElementById('repurposeOutput').value = `Fresh version: ${original.replace(/\./g, '!').slice(0, 160)}...\n\nNew angle: Share the lesson you learned and invite the audience to respond.`;
}

function evaluateBurnout() {
    const days = parseInt(document.getElementById('streakDays')?.value, 10) || 0;
    const weekly = parseInt(document.getElementById('weeklyPosts')?.value, 10) || 0;
    let message = '';

    if (days >= 20 || weekly >= 7) {
        message = 'Your current streak looks intense. Consider batching 2–3 posts and taking at least one full rest day this week to recharge.';
    } else if (days >= 14 || weekly >= 6) {
        message = 'You are in a strong posting rhythm. Add a recovery mini-break or a lighter content day to keep the momentum healthy.';
    } else {
        message = 'Nice balance! Your posting pace looks sustainable. Keep using scheduled batching so you stay consistent without burning out.';
    }

    document.getElementById('burnoutOutput').value = message;
}

function checkHashtagHealth() {
    const tags = document.getElementById('hashtagInput')?.value.trim();
    if (!tags) {
        alert('Paste the hashtags you regularly use.');
        return;
    }

    const entries = tags.split(/\s+/).filter(Boolean);
    const staleTags = hashtagHistory
        .filter(entry => entries.map(t => t.toLowerCase()).includes(entry.tag.toLowerCase()))
        .filter(entry => {
            const lastUsed = new Date(entry.last_used);
            const cutoff = new Date();
            cutoff.setDate(cutoff.getDate() - 14);
            return lastUsed < cutoff;
        });

    const suggestedTags = ['#CreatorCommunity', '#ContentStrategy', '#AuthenticContent', '#CreatorGrowth', '#TrendCheck'];

    let output = `Your current tags: ${entries.join(', ')}\n`;

    if (staleTags.length > 0) {
        output += `The following tags look stale: ${staleTags.map(item => item.tag).join(', ')}. Try fresh alternatives like ${suggestedTags.slice(0, staleTags.length).join(', ')}.`;
    } else {
        output += 'All tracked tags look healthy for now. Keep one or two newer tags in rotation each week.';
    }

    document.getElementById('hashtagOutput').innerHTML = `<pre style="white-space: pre-wrap; margin:0;">${output}</pre>`;
}

function generateVoiceCaption() {
    const voiceText = document.getElementById('voiceInput')?.value.trim();
    const tone = document.getElementById('voiceTone')?.value;
    if (!voiceText) {
        alert('Describe your day or idea in the box above.');
        return;
    }

    document.getElementById('voiceOutput').value = `In my voice (${tone.toLowerCase()}): ${voiceText.slice(0, 180)} — sharing this because it feels real, honest, and worth hearing.`;
}

async function generateWeeklyDigest() {
    const input = document.getElementById('digestInput')?.value.trim();
    const output = document.getElementById('digestOutput');
    if (!output) return;

    try {
        const response = await fetch('${API_BASE}/get_posts');
        const posts = await response.json();
        const count = Array.isArray(posts) ? posts.length : 0;

        if (count === 0) {
            output.value = 'No saved posts are available yet. Schedule content to generate a more useful digest.';
            return;
        }

        const platformCounts = posts.reduce((acc, item) => {
            acc[item.platform] = (acc[item.platform] || 0) + 1;
            return acc;
        }, {});

        const platformSummary = Object.entries(platformCounts).map(([platform, number]) => `${platform}: ${number}`).join(' · ');

        output.value = `Weekly digest summary for ${count} tracked post(s): ${platformSummary}. ${input ? 'Notes: ' + input : 'Add your top results or reactions above for a more personalized summary.'}`;
    } catch (error) {
        console.error('Error generating weekly digest:', error);
        output.value = 'Unable to generate a digest right now. Please check your backend server and try again.';
    }
}

function generateCrossPlatformCopy() {
    const caption = document.getElementById('formatInput')?.value.trim();
    if (!caption) {
        alert('Paste your main caption first.');
        return;
    }

    document.getElementById('formatOutput').innerHTML = `
        <div class="preview-card"><strong>Instagram</strong><p>${caption.slice(0, 120)} #creator #story</p></div>
        <div class="preview-card"><strong>LinkedIn</strong><p>${caption.slice(0, 160)} This version nails the professional insight angle.</p></div>
        <div class="preview-card"><strong>X</strong><p>${caption.slice(0, 80)} Keep it sharp and share a quick opinion.</p></div>
        <div class="preview-card"><strong>TikTok</strong><p>${caption.slice(0, 100)} Use a short hook and add a call-to-action for sound + share.</p></div>
    `;
}

function generateInboxDigest() {
    const comments = document.getElementById('inboxInput')?.value.trim();
    if (!comments) {
        alert('Paste a few comment or DM snippets.');
        return;
    }

    document.getElementById('inboxOutput').innerHTML = `
        <div class="preview-card"><strong>Reply 1</strong><p>Thanks for the love! I really appreciate you being here, and I’m excited to share more soon.</p></div>
        <div class="preview-card"><strong>Reply 2</strong><p>Totally agree — that moment was wild. I’m glad it landed with you!</p></div>
    `;
}

let collabDeals = [];
let hashtagHistory = [];

async function saveCollabDeal() {
    const brand = document.getElementById('collabBrand')?.value.trim();
    const deliverable = document.getElementById('collabDeliverable')?.value.trim();
    const deadline = document.getElementById('collabDeadline')?.value;
    const status = document.getElementById('collabStatus')?.value;
    const payment = document.getElementById('collabPayment')?.value.trim();

    if (!brand || !deliverable || !deadline) {
        alert('Fill in the brand, deliverable, and deadline.');
        return;
    }

    try {
        const response = await fetch('${API_BASE}/save_collab_deal', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ brand, deliverable, deadline, status, payment })
        });
        const data = await response.json();
        console.log(data);

        if (!response.ok) {
            alert(data.message || data.error || 'Unable to save deal.');
            throw new Error(data.message || 'Unable to save deal.');
        }

        document.getElementById('collabBrand').value = '';
        document.getElementById('collabDeliverable').value = '';
        document.getElementById('collabDeadline').value = '';
        document.getElementById('collabPayment').value = '';
        document.getElementById('collabStatus').value = 'Pending';

        await loadCollabDeals();
        alert(data.message || data.error);
    } catch (error) {
        console.error('Error saving collab deal:', error);
        alert('Error connecting to backend server!');
    }
}

async function loadCollabDeals() {
    const table = document.getElementById('collabTable');
    if (!table) return;

    table.innerHTML = '<tr><td colspan="5" style="opacity:.8;">Loading brand deals…</td></tr>';

    try {
        const response = await fetch('${API_BASE}/get_collab_deals');
        collabDeals = await response.json();

        if (!Array.isArray(collabDeals) || collabDeals.length === 0) {
            table.innerHTML = '<tr><td colspan="5" style="opacity:.85;">No brand deals yet. Add one to start tracking your collabs.</td></tr>';
            return;
        }

        renderCollabDeals();
    } catch (error) {
        console.error('Error loading collab deals:', error);
        table.innerHTML = '<tr><td colspan="5" style="opacity:.8;">Unable to load brand deals. Please check your backend.</td></tr>';
    }
}

function renderCollabDeals() {
    const table = document.getElementById('collabTable');
    if (!table) return;

    updateCollabStats();

    if (collabDeals.length === 0) {
        table.innerHTML = '<tr><td colspan="6" style="opacity:.8;">No deals added yet.</td></tr>';
        return;
    }

    table.innerHTML = collabDeals.map(deal => `
        <tr>
            <td>${deal.brand}</td>
            <td>${deal.deliverable}</td>
            <td>${deal.deadline}</td>
            <td>${deal.status}</td>
            <td>${deal.payment}</td>
            <td>
                <button class="secondary-btn" onclick="approveCollab(${deal.id}, 'Approved')">✅ Approve</button>
                <button class="secondary-btn" onclick="approveCollab(${deal.id}, 'Changes Requested')">✏️ Request Changes</button>
            </td>
        </tr>
    `).join('');
}

async function approveCollab(dealId, status) {
    try {
        const approver = prompt('Approver name or client email:', 'Client');
        if (approver === null) return; // cancelled

        const response = await fetch('${API_BASE}/approve_collab', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ deal_id: dealId, status, approver })
        });

        const data = await response.json();
        console.log(data);
        alert(data.message || 'Approval saved');
        loadCollabDeals();
    } catch (err) {
        console.error('Error approving collab:', err);
        alert('Unable to record approval');
    }
}

// ==========================
// A/B Testing & Export
// ==========================
async function exportSaved(format='csv') {
    try {
        const url = `${API_BASE}/export_saved?format=${format}`;
        if (format === 'csv') {
            // trigger download
            const a = document.createElement('a');
            a.href = url;
            a.download = 'saved_library.csv';
            document.body.appendChild(a);
            a.click();
            a.remove();
            return;
        }

        // For pdf, open printable view and let user save as PDF
        const res = await fetch(url);
        const text = await res.text();
        const w = window.open('', '_blank');
        w.document.write('<pre>' + text.replace(/</g, '&lt;') + '</pre>');
        w.document.title = 'Saved Library';
        w.print();
    } catch (err) {
        console.error('Export error:', err);
        alert('Unable to export saved library');
    }
}

async function createAbTest(name, captionAId, captionBId) {
    try {
        const res = await fetch('${API_BASE}/create_ab_test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, caption_a: captionAId, caption_b: captionBId })
        });
        const data = await res.json();
        console.log(data);
        alert(data.message || 'A/B test created');
        loadAbTests();
    } catch (err) {
        console.error('Error creating A/B test:', err);
        alert('Unable to create A/B test');
    }
}

async function loadAbTests() {
    try {
        const res = await fetch('${API_BASE}/get_ab_tests');
        const tests = await res.json();
        const container = document.getElementById('abTestsList');
        if (!container) return;
        if (!Array.isArray(tests) || tests.length === 0) {
            container.innerHTML = '<p style="opacity:.8;">No A/B tests yet.</p>';
            return;
        }

        container.innerHTML = tests.map(t => `
            <div class="preview-card" style="margin-bottom:8px;">
                <strong>${t.name}</strong>
                <p style="margin:4px 0 6px;">A: ${t.caption_a} · B: ${t.caption_b} · Winner: ${t.winner || '—'}</p>
                <div style="display:flex;gap:8px;">
                    <button class="secondary-btn" onclick="recordAbResult(${t.id}, 'A')">Mark A winner</button>
                    <button class="secondary-btn" onclick="recordAbResult(${t.id}, 'B')">Mark B winner</button>
                </div>
            </div>
        `).join('');
    } catch (err) {
        console.error('Error loading A/B tests:', err);
    }
}

async function recordAbResult(testId, winner) {
    try {
        const res = await fetch('${API_BASE}/record_ab_result', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ test_id: testId, winner })
        });
        const data = await res.json();
        console.log(data);
        alert(data.message || 'Result recorded');
        loadAbTests();
    } catch (err) {
        console.error('Error recording A/B result:', err);
    }
}

function updateCollabStats() {
    const totalEl = document.getElementById('collabTotal');
    const inProgressEl = document.getElementById('collabInProgress');
    const completedEl = document.getElementById('collabCompleted');
    if (!totalEl) return;

    totalEl.textContent = collabDeals.length;
    inProgressEl.textContent = collabDeals.filter(d => (d.status || '').toLowerCase() === 'in progress').length;
    completedEl.textContent = collabDeals.filter(d => (d.status || '').toLowerCase() === 'completed').length;
}

// ==========================
// Manager: User Management
// ==========================
let managedUsers = [];

async function loadUsers() {
    const table = document.getElementById('managerTable');
    if (!table) return;

    table.innerHTML = '<tr><td colspan="5" style="opacity:.8;">Loading users…</td></tr>';

    try {
        const response = await fetch(`${API_BASE}/get_users`);
        managedUsers = await response.json();

        if (!Array.isArray(managedUsers) || managedUsers.length === 0) {
            table.innerHTML = '<tr><td colspan="5" style="opacity:.85;">No users registered yet. Add one using the form.</td></tr>';
            updateManagerStats([]);
            return;
        }

        renderManagedUsers();
        updateManagerStats(managedUsers);
    } catch (error) {
        console.error('Error loading users:', error);
        table.innerHTML = '<tr><td colspan="5" style="opacity:.8;">Unable to load users. Please check the backend server.</td></tr>';
    }
}

function updateManagerStats(users) {
    const total = document.getElementById('totalUsers');
    const managers = document.getElementById('totalManagers');
    const creators = document.getElementById('totalCreators');
    if (total) total.textContent = users.length;

    const managerCount = users.filter(u => (u.role || '').toLowerCase() === 'manager').length;
    const creatorCount = users.filter(u => (u.role || '').toLowerCase() === 'creator').length;
    if (managers) managers.textContent = managerCount;
    if (creators) creators.textContent = creatorCount;
}

function renderManagedUsers() {
    const table = document.getElementById('managerTable');
    if (!table) return;

    if (managedUsers.length === 0) {
        table.innerHTML = '<tr><td colspan="5" style="opacity:.85;">No users registered yet. Add one using the form.</td></tr>';
        return;
    }

    table.innerHTML = managedUsers.map(user => {
        const role = user.role || 'Creator';
        return `
            <tr>
                <td>${user.id}</td>
                <td><strong>${user.name}</strong></td>
                <td>${user.email}</td>
                <td><span class="suggestion-tag" style="background: rgba(249, 115, 22, 0.15); color: #EA580C; padding: 4px 8px; border-radius: 8px; font-size: 0.8rem;">${role}</span></td>
                <td><button class="delete-btn" onclick="deleteUser(${user.id})">❌ Delete</button></td>
            </tr>
        `;
    }).join('');
}

async function addUser() {
    const name = document.getElementById('managerName')?.value.trim();
    const email = document.getElementById('managerEmail')?.value.trim();
    const password = document.getElementById('managerPassword')?.value.trim();
    const role = document.getElementById('managerRole')?.value || 'Creator';

    if (!name || !email || !password) {
        alert('Please fill in the name, email and password.');
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/add_user`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ name, email, password, role })
        });
        const data = await response.json();
        console.log(data);

        if (!response.ok) {
            alert(data.message || data.error || 'Unable to add user.');
            throw new Error(data.message || 'Unable to add user.');
        }

        document.getElementById('managerName').value = '';
        document.getElementById('managerEmail').value = '';
        document.getElementById('managerPassword').value = '';
        document.getElementById('managerRole').value = 'Creator';

        await loadUsers();
        alert(data.message || data.error);
    } catch (error) {
        console.error('Error adding user:', error);
        alert(error.message || 'Error connecting to backend server!');
    }
}

async function deleteUser(id) {
    if (!confirm('Are you sure you want to delete this user?')) return;

    try {
        const response = await fetch(`${API_BASE}/delete_user/${id}`, {
            method: 'DELETE'
        });
        const data = await response.json();
        console.log(data);
        alert(data.message || data.error);
        await loadUsers();
    } catch (error) {
        console.error('Error deleting user:', error);
        alert('Error connecting to backend server!');
    }
}

async function loadHashtagHistory() {
    const container = document.getElementById('hashtagHistory');
    if (!container) return;

    container.innerHTML = '<p style="opacity:.8; margin:0;">Loading hashtag history…</p>';

    try {
        const response = await fetch(`${API_BASE}/get_hashtag_history`);
        hashtagHistory = await response.json();
        updateHashtagStats();

        if (!Array.isArray(hashtagHistory) || hashtagHistory.length === 0) {
            container.innerHTML = '<p style="opacity:.85; margin:0;">No hashtag history found yet.</p>';
            return;
        }

        container.innerHTML = hashtagHistory.map(entry => `
            <div class="preview-card" style="margin-bottom: 10px;">
                <strong>${entry.tag}</strong>
                <p style="margin: 4px 0 0;">Last used: ${entry.last_used} · Uses: ${entry.use_count}</p>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading hashtag history:', error);
        container.innerHTML = '<p style="opacity:.8; margin:0;">Unable to load hashtag history.</p>';
    }
}

function updateHashtagStats() {
    const totalEl = document.getElementById('hashtagTotal');
    const usesEl = document.getElementById('hashtagUses');
    const suggestedEl = document.getElementById('hashtagSuggested');
    if (!totalEl) return;

    const list = Array.isArray(hashtagHistory) ? hashtagHistory : [];
    totalEl.textContent = list.length;
    usesEl.textContent = list.reduce((sum, h) => sum + (parseInt(h.use_count, 10) || 0), 0);
    suggestedEl.textContent = Math.max(0, 5 - list.length);
}

async function loadDigestData() {
    const summary = document.getElementById('digestSource');
    if (!summary) return;

    summary.innerHTML = '<p style="opacity:.8; margin:0;">Loading recent post data…</p>';

    try {
        const response = await fetch(`${API_BASE}/get_posts`);
        const posts = await response.json();
        updateDigestStats(posts);

        if (!Array.isArray(posts) || posts.length === 0) {
            summary.innerHTML = '<p style="opacity:.85; margin:0;">No posts found yet. Schedule content to get digest-ready insights.</p>';
            return;
        }

        const platforms = posts.reduce((acc, post) => {
            acc[post.platform] = (acc[post.platform] || 0) + 1;
            return acc;
        }, {});

        summary.innerHTML = `<p><strong>${posts.length}</strong> tracked post(s) found. Platform breakdown: ${Object.entries(platforms).map(([p, c]) => `${p}: ${c}`).join(' · ')}.</p>`;
    } catch (error) {
        console.error('Error loading digest data:', error);
        summary.innerHTML = '<p style="opacity:.8; margin:0;">Unable to load digest data.</p>';
    }
}

function updateDigestStats(posts) {
    const postsEl = document.getElementById('digestPosts');
    const platformsEl = document.getElementById('digestPlatforms');
    const countEl = document.getElementById('digestCount');
    if (!postsEl) return;

    const list = Array.isArray(posts) ? posts : [];
    postsEl.textContent = list.length;
    const platformSet = new Set(list.map(p => p.platform).filter(Boolean));
    platformsEl.textContent = platformSet.size;
    countEl.textContent = localStorage.getItem('digestCount') || '0';
}

// ==========================
// Profile management
// ==========================
async function loadProfilePage() {
    const nameEl = document.getElementById('profileName');
    if (!nameEl) return;

    try {
        const response = await apiFetch('/get_profile');
        if (!response.ok) {
            window.location.href = 'login.html';
            return;
        }

        const profile = await response.json();
        nameEl.textContent = profile.name || 'User';
        document.getElementById('profileRole').textContent = profile.role || 'Creator';
        document.getElementById('profileEmail').textContent = profile.email || '';
        document.getElementById('profileBio').textContent = profile.bio || 'Add a bio from Edit Profile.';
        document.getElementById('profileNiche').textContent = profile.niche || '—';
        document.getElementById('profileChannel').textContent = profile.top_channel || '—';
        document.getElementById('profileInstagram').textContent = profile.instagram || '—';
        document.getElementById('profileLinkedin').textContent = profile.linkedin || '—';
        document.getElementById('profileTwitter').textContent = profile.twitter || '—';

        const editName = document.getElementById('editName');
        if (editName) {
            editName.value = profile.name || '';
            document.getElementById('editBio').value = profile.bio || '';
            document.getElementById('editNiche').value = profile.niche || '';
            document.getElementById('editChannel').value = profile.top_channel || '';
            document.getElementById('editInstagram').value = profile.instagram || '';
            document.getElementById('editLinkedin').value = profile.linkedin || '';
            document.getElementById('editTwitter').value = profile.twitter || '';
        }

        loadDashboardStats().then(() => {
            const postsEl = document.getElementById('profilePosts');
            const reachEl = document.getElementById('profileReach');
            const draftsEl = document.getElementById('profileDrafts');
            const dealsEl = document.getElementById('profileDeals');
            if (postsEl) postsEl.textContent = document.getElementById('statScheduled')?.textContent || '0';
            if (reachEl) reachEl.textContent = document.getElementById('statReach')?.textContent || '0';
            if (draftsEl) draftsEl.textContent = document.getElementById('statDrafts')?.textContent || '0';
            if (dealsEl) dealsEl.textContent = document.getElementById('statCampaigns')?.textContent || '0';
        });
    } catch (error) {
        console.error('Error loading profile:', error);
    }
}

function toggleProfileEdit(show) {
    const view = document.getElementById('profileView');
    const edit = document.getElementById('profileEdit');
    if (!view || !edit) return;
    view.style.display = show ? 'none' : 'block';
    edit.style.display = show ? 'block' : 'none';
}

async function saveProfileChanges() {
    const payload = {
        name: document.getElementById('editName')?.value.trim(),
        bio: document.getElementById('editBio')?.value.trim(),
        niche: document.getElementById('editNiche')?.value.trim(),
        top_channel: document.getElementById('editChannel')?.value.trim(),
        instagram: document.getElementById('editInstagram')?.value.trim(),
        linkedin: document.getElementById('editLinkedin')?.value.trim(),
        twitter: document.getElementById('editTwitter')?.value.trim()
    };

    if (!payload.name) {
        showToast('Name is required.', 'warning');
        return;
    }

    try {
        const response = await apiFetch('/update_profile', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await response.json();
        showToast(data.message || 'Profile updated.', response.ok ? 'success' : 'error');
        if (response.ok) {
            toggleProfileEdit(false);
            loadProfilePage();
        }
    } catch (error) {
        console.error('Error saving profile:', error);
        showToast('Unable to save profile.', 'error');
    }
}

// ==========================
// User settings persistence
// ==========================
const SETTINGS_KEY_MAP = {
    postScheduledAlerts: '[data-setting="postScheduledAlerts"]',
    engagementNotifications: '[data-setting="engagementNotifications"]',
    dailySummary: '[data-setting="dailySummary"]',
    commentAlerts: '[data-setting="commentAlerts"]',
    compactView: '[data-setting="compactView"]',
    autoSaveDrafts: '[data-setting="autoSaveDrafts"]',
    aiSuggestions: '[data-setting="aiSuggestions"]'
};

async function loadUserSettings() {
    const settingsRoot = document.getElementById('settingsContent');
    if (!settingsRoot) return;

    try {
        const response = await apiFetch('/user_settings');
        if (!response.ok) return;

        const settings = await response.json();

        Object.entries(SETTINGS_KEY_MAP).forEach(([key, selector]) => {
            const toggle = settingsRoot.querySelector(selector);
            if (toggle) toggle.classList.toggle('active', !!settings[key]);
        });

        const themeSelect = document.getElementById('settingTheme');
        if (themeSelect) themeSelect.value = settings.theme || 'light';

        const accentSelect = document.getElementById('settingAccent');
        if (accentSelect) accentSelect.value = settings.accentColor || 'orange';

        const lengthSelect = document.getElementById('settingPostLength');
        if (lengthSelect) lengthSelect.value = settings.defaultPostLength || 'standard';

        if (settings.compactView) {
            document.body.classList.add('compact-view');
        }
    } catch (error) {
        console.error('Error loading settings:', error);
    }
}

function collectSettingsFromForm() {
    const settingsRoot = document.getElementById('settingsContent');
    const settings = {};

    Object.entries(SETTINGS_KEY_MAP).forEach(([key, selector]) => {
        const toggle = settingsRoot?.querySelector(selector);
        settings[key] = toggle ? toggle.classList.contains('active') : false;
    });

    settings.theme = document.getElementById('settingTheme')?.value || 'light';
    settings.accentColor = document.getElementById('settingAccent')?.value || 'orange';
    settings.defaultPostLength = document.getElementById('settingPostLength')?.value || 'standard';
    return settings;
}

async function saveUserSettings() {
    try {
        const response = await apiFetch('/user_settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(collectSettingsFromForm())
        });
        const data = await response.json();
        showToast(data.message || 'Settings saved.', response.ok ? 'success' : 'error');

        const settings = data.settings || collectSettingsFromForm();
        document.body.classList.toggle('compact-view', !!settings.compactView);
    } catch (error) {
        console.error('Error saving settings:', error);
        showToast('Unable to save settings.', 'error');
    }
}

async function resetUserSettings() {
    if (!confirm('Reset all settings to default?')) return;

    try {
        const response = await apiFetch('/user_settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                postScheduledAlerts: true,
                engagementNotifications: true,
                dailySummary: false,
                commentAlerts: true,
                theme: 'light',
                accentColor: 'orange',
                compactView: false,
                autoSaveDrafts: true,
                aiSuggestions: true,
                defaultPostLength: 'standard'
            })
        });
        const data = await response.json();
        showToast(data.message || 'Settings reset.', response.ok ? 'success' : 'error');
        document.body.classList.remove('compact-view');
        loadUserSettings();
    } catch (error) {
        console.error('Error resetting settings:', error);
        showToast('Unable to reset settings.', 'error');
    }
}

// ==========================
// Analytics Chart (Warm Light themed)
// ==========================
window.onload = function () {
    applyActiveNavHighlight();
    initCharCounters();

    document.querySelectorAll('.profile-btn[href="login.html"]').forEach(link => {
        link.addEventListener('click', logoutUser);
    });

    if (document.getElementById('dailySpark')) {
        loadDailySpark();
    }

    if (document.getElementById('statReach') || document.querySelector('[data-stat="scheduled"]')) {
        loadDashboardStats();
    }

    if (document.getElementById('activityFeed')) {
        loadActivityFeed();
    }

    if (document.getElementById('profileName')) {
        loadProfilePage();
    }

    if (document.getElementById('settingsContent')) {
        loadUserSettings();
    }

    if (document.getElementById('scheduleTable')) {
        loadScheduledPosts();
    }

    if (document.getElementById('libraryTable')) {
        loadSavedContent();
    }

    if (document.getElementById('workflowList')) {
        renderWorkflowRules();
    }

    if (document.getElementById('collabTable')) {
        loadCollabDeals();
    }

    if (document.getElementById('managerTable')) {
        loadUsers();
    }

    if (document.getElementById('digestSource')) {
        loadDigestData();
    }

    if (document.getElementById('hashtagHistory')) {
        loadHashtagHistory();
    }

    if (document.getElementById('abTestsList')) {
        loadAbTests();
    }

    const chartCanvas = document.getElementById("analyticsChart");

    if (chartCanvas) {
        new Chart(chartCanvas, {
            type: "line",
            data: {
                labels: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
                datasets: [{
                    label: "Engagement",
                    data: [120, 180, 250, 220, 400, 350, 500],
                    borderColor: "#EA580C",
                    backgroundColor: "rgba(234, 88, 12, 0.15)",
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        display: true
                    }
                }
            }
        });
    }
};

// ==========================
// Best Posting Time Predictor
// ==========================
function predictBestTime() {
    const platform = document.getElementById('predictPlatform').value;
    const day = document.getElementById('predictDay').value;
    const tz = document.getElementById('audienceTZ').value.trim() || 'Local time';

    const rules = {
        Instagram: ['11:00', '18:00'],
        Facebook: ['13:00', '20:00'],
        LinkedIn: ['08:30', '12:00'],
        Twitter: ['09:00', '17:00']
    };

    let times = rules[platform] ? [...rules[platform]] : ['12:00'];

    if (day === 'Sat' || day === 'Sun') {
        times = ['10:00', '15:00'];
    }

    const recommendation = times.map((t, i) => `${t} (${tz})`).join(' — ');
    const explanation = `Recommended posting times for ${platform} on ${day === 'any' ? 'typical days' : day}: ${recommendation}.`;

    document.getElementById('predictOutput').value = explanation + '\n\nTip: test both slots to see which performs better for your audience.';
}


function applyActiveNavHighlight() {
    const currentFile = window.location.pathname.split('/').pop();
    if (!currentFile) return;

    document.querySelectorAll('.dashboard-nav a, .dropdown-menu a').forEach(link => {
        const href = link.getAttribute('href');
        link.classList.toggle('active', href === currentFile);
    });
}

function toggleDropdown() {
    const dropdown = document.querySelector('.nav-dropdown');
    if (!dropdown) return;
    dropdown.classList.toggle('open');
}

window.addEventListener('click', function(event) {
    const dropdown = document.querySelector('.nav-dropdown');
    if (!dropdown) return;
    if (!dropdown.contains(event.target)) {
        dropdown.classList.remove('open');
    }
});

async function handleCalculateROI(e) {
    if (e) e.preventDefault();
    const frequency = document.getElementById('postFreq').value || 5;
    const niche = document.getElementById('targetNiche').value || 'Tech & AI';

    try {
        const res = await fetch('/api/analytics_forecast', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ frequency, niche })
        });
        const data = await res.json();
        if (data.projected_monthly_impressions) {
            document.getElementById('fcImpressions').innerText = data.projected_monthly_impressions;
            document.getElementById('fcFollowers').innerText = '+' + data.projected_followers_gained;
            document.getElementById('fcRevenue').innerText = data.estimated_sponsorship_revenue;
        }
    } catch (err) {
        console.error('Error calculating ROI:', err);
    }
}

