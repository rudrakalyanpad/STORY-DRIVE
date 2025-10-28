document.addEventListener('DOMContentLoaded', function() {
    // --- Element References ---
    const answerForm = document.querySelector('.answer-form');
    const typingIndicator = document.getElementById('typing-indicator');
    const conversationHistory = document.getElementById('conversation-history');
    const choicesContainer = document.getElementById('choices-container');
    const inputField = answerForm.querySelector('input[name="answer"]');
    const submitButton = answerForm.querySelector('button[type="submit"]');
    const accordion = document.getElementById('caseFileAccordion');
    const inventoryList = document.getElementById('inventory-list');
    const charactersList = document.getElementById('characters-list');

    // --- Modal Setup ---
    const infoModalEl = document.getElementById('infoModal');
    const infoModal = new bootstrap.Modal(infoModalEl);
    const infoModalLabel = document.getElementById('infoModalLabel');
    const infoModalBody = document.getElementById('infoModalBody');

    // --- On Page Load: Restore State ---
    const savedState = localStorage.getItem('gameState');
    if (savedState) {
        const data = JSON.parse(savedState);
        conversationHistory.innerHTML = ''; 
        data.conversation.forEach(message => {
            const messageEl = createMessageElement(message.role, message.role === 'user' ? 'You' : 'AI', message.content);
            conversationHistory.appendChild(messageEl);
        });
        updateUI(data);
        renderChoices(data.choices || []);
        scrollToBottom();
    }
    restoreAccordionState();

    // --- Accordion State Persistence ---
    function saveAccordionState() {
        const openItems = accordion.querySelectorAll('.accordion-collapse.show');
        const openIds = Array.from(openItems).map(item => item.id);
        localStorage.setItem('accordionState', JSON.stringify(openIds));
    }

    function restoreAccordionState() {
        const openIds = JSON.parse(localStorage.getItem('accordionState')) || [];
        if (openIds.length === 0) {
            const firstItem = accordion.querySelector('.accordion-collapse');
            const firstButton = accordion.querySelector('.accordion-button');
            if (firstItem) {
                firstItem.classList.add('show');
                firstButton.classList.remove('collapsed');
                firstButton.setAttribute('aria-expanded', 'true');
            }
            return;
        }
        accordion.querySelectorAll('.accordion-collapse').forEach(item => {
            const button = item.previousElementSibling.querySelector('button');
            if (openIds.includes(item.id)) {
                item.classList.add('show');
                button.classList.remove('collapsed');
                button.setAttribute('aria-expanded', 'true');
            } else {
                item.classList.remove('show');
                button.classList.add('collapsed');
                button.setAttribute('aria-expanded', 'false');
            }
        });
    }

    if (accordion) {
        accordion.addEventListener('shown.bs.collapse', saveAccordionState);
        accordion.addEventListener('hidden.bs.collapse', saveAccordionState);
    }

    // --- Modal Click Handling ---
    function handleDetailClick(event) {
        const target = event.target.closest('.clickable-list-item');
        if (!target) return;

        const type = target.dataset.type;
        const name = target.dataset.name;

        infoModalLabel.textContent = `Details: ${name}`;
        infoModalBody.innerHTML = '<p>Loading details...</p>';
        infoModal.show();

        fetch(`/details/${type}/${encodeURIComponent(name)}/`)
            .then(response => response.json())
            .then(data => {
                if (data.error) {
                    infoModalBody.innerHTML = `<p class="text-danger">${data.error}</p>`;
                } else {
                    infoModalBody.innerHTML = `<p>${data.description}</p>`;
                }
            })
            .catch(error => {
                console.error('Error fetching details:', error);
                infoModalBody.innerHTML = '<p class="text-danger">Could not load details. Please try again later.</p>';
            });
    }

    inventoryList.addEventListener('click', handleDetailClick);
    charactersList.addEventListener('click', handleDetailClick);

    // --- Handle Form Submission ---
    if (answerForm) {
        answerForm.addEventListener('submit', function(e) {
            e.preventDefault();
            const formData = new FormData(answerForm);
            const answer = formData.get('answer');
            if (!answer.trim()) return;

            submitButton.classList.add('btn-loading');
            submitButton.disabled = true;
            typingIndicator.style.display = 'flex';
            choicesContainer.innerHTML = '';
            scrollToBottom();

            const userMessage = createMessageElement('user', 'You', answer);
            userMessage.classList.add('new-message-enter');
            conversationHistory.appendChild(userMessage);
            inputField.value = '';
            scrollToBottom();
            setTimeout(() => userMessage.classList.remove('new-message-enter'), 10);

            fetch(answerForm.action, {
                method: 'POST',
                body: formData,
                headers: { 'X-CSRFToken': formData.get('csrfmiddlewaretoken') }
            })
            .then(response => response.json())
            .then(data => {
                if (data.game_state && data.game_state !== 'ongoing') {
                    localStorage.removeItem('gameState');
                    localStorage.removeItem('accordionState');
                    window.location.href = `/debrief/?result=${data.game_state}`;
                    return;
                }

                const aiContent = data.conversation[data.conversation.length - 1].content;
                const assistantMessage = createMessageElement('assistant', 'AI', aiContent);
                assistantMessage.classList.add('new-message-enter');
                conversationHistory.appendChild(assistantMessage);
                setTimeout(() => assistantMessage.classList.remove('new-message-enter'), 10);

                updateUI(data);
                renderChoices(data.choices || []);
                localStorage.setItem('gameState', JSON.stringify(data));
                scrollToBottom();
            })
            .catch(error => {
                console.error('Error fetching AI response:', error);
                const errorMessage = createMessageElement('assistant', 'System Error', 'Could not get a response. Please try again.');
                conversationHistory.appendChild(errorMessage);
            })
            .finally(() => {
                typingIndicator.style.display = 'none';
                submitButton.classList.remove('btn-loading');
                submitButton.disabled = false;
                scrollToBottom();
            });
        });
    }

    // --- Handle Keyboard Shortcuts for Choices ---
    document.addEventListener('keydown', function(e) {
        if (e.key >= '1' && e.key <= '9') {
            const choiceIndex = parseInt(e.key) - 1;
            const choiceButtons = choicesContainer.querySelectorAll('button');
            if (choiceIndex < choiceButtons.length) {
                e.preventDefault();
                choiceButtons[choiceIndex].click();
            }
        }
    });

    function renderChoices(choices) {
        choicesContainer.innerHTML = '';
        inputField.placeholder = 'What do you do next, detective?';
        inputField.disabled = false;
    }

    function createMessageElement(role, sender, content) {
        const messageEl = document.createElement('div');
        messageEl.className = `message ${role}`;
        messageEl.innerHTML = `
            <div class="message-bubble">
                <strong>${sender}:</strong>
                <p>${content}</p>
            </div>
        `;
        return messageEl;
    }

    function updateUI(data) {
        document.getElementById('difficulty').textContent = data.story_state.difficulty;
        document.getElementById('turn-counter').textContent = data.story_state.turn_counter;
        document.getElementById('hint-counter').textContent = data.story_state.hint_counter;
        document.getElementById('plot-complexity').textContent = data.story_state.plot_complexity;
        document.getElementById('phase').textContent = `${data.story_state.master_sequence_name} - Stage ${data.story_state.master_arc_stage}`;
        document.getElementById('cognitive-focus').textContent = data.story_state.cognitive_focus;

        inventoryList.innerHTML = '';
        if (data.story_state.inventory && data.story_state.inventory.length > 0) {
            data.story_state.inventory.forEach(item => {
                const li = document.createElement('li');
                li.className = 'list-group-item clickable-list-item';
                li.textContent = item;
                li.dataset.type = 'inventory';
                li.dataset.name = item;
                inventoryList.appendChild(li);
            });
        } else {
            const li = document.createElement('li');
            li.className = 'list-group-item';
            li.textContent = 'Your inventory is empty.';
            inventoryList.appendChild(li);
        }

        charactersList.innerHTML = '';
        if (data.story_state.characters && data.story_state.characters.length > 0) {
            data.story_state.characters.forEach(char => {
                const li = document.createElement('li');
                li.className = 'list-group-item clickable-list-item';
                li.innerHTML = `<strong>${char.name}</strong>: ${char.mood}`;
                li.dataset.type = 'character';
                li.dataset.name = char.name;
                charactersList.appendChild(li);
            });
        } else {
            const li = document.createElement('li');
            li.className = 'list-group-item';
            li.textContent = 'No characters present.';
            charactersList.appendChild(li);
        }

        document.getElementById('scene-location').textContent = data.story_state.scene_data.location;
        document.getElementById('scene-description').textContent = data.story_state.scene_data.detailed_description;
        const evidenceList = document.getElementById('evidence-list');
        evidenceList.innerHTML = '';
        if (data.story_state.scene_data.evidence && data.story_state.scene_data.evidence.length > 0) {
            data.story_state.scene_data.evidence.forEach(item => {
                const li = document.createElement('li');
                li.className = 'list-group-item';
                li.textContent = item;
                evidenceList.appendChild(li);
            });
        } else {
            const li = document.createElement('li');
            li.className = 'list-group-item';
            li.textContent = 'No evidence found at this scene.';
            evidenceList.appendChild(li);
        }
    }

    function scrollToBottom() {
        if (conversationHistory) {
            conversationHistory.scrollTop = conversationHistory.scrollHeight;
        }
    }

    scrollToBottom();
});