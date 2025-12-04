import json
from flask import Flask, render_template_string, request, session, redirect, url_for

app = Flask(__name__)
# A secret key is required to use sessions
app.secret_key = 'super_secret_quizlet_clone_key'

# This single template handles both the setup (Home) and the study interface.
# We use Tailwind CSS for styling and Vanilla JavaScript for the interactive elements.
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Flask Flashcards</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        /* Flashcard Flip Animation Styles */
        .perspective-1000 { perspective: 1000px; }
        .transform-style-3d { transform-style: preserve-3d; }
        .backface-hidden { backface-visibility: hidden; }
        .rotate-y-180 { transform: rotateY(180deg); }
        
        /* Smooth transition for the flip */
        .card-inner { transition: transform 0.6s; }
        
        /* Custom Scrollbar */
        ::-webkit-scrollbar { width: 8px; }
        ::-webkit-scrollbar-track { background: #f1f1f1; }
        ::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 4px; }
        ::-webkit-scrollbar-thumb:hover { background: #94a3b8; }
    </style>
</head>
<body class="bg-gray-50 min-h-screen text-gray-800 font-sans">

    <!-- Navbar -->
    <nav class="bg-white shadow-sm border-b border-gray-200">
        <div class="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
            <div class="flex justify-between h-16">
                <div class="flex items-center">
                    <a href="/" class="flex items-center">
                        <span class="text-2xl font-bold text-indigo-600">FlashQuiz</span>
                    </a>
                </div>
                <div class="flex items-center">
                    {% if mode == 'study' %}
                    <a href="/" class="text-sm font-medium text-gray-500 hover:text-indigo-600">New Set</a>
                    {% endif %}
                </div>
            </div>
        </div>
    </nav>

    <main class="max-w-4xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        
        <!-- SETUP MODE: Input Data -->
        {% if mode == 'setup' %}
        <div class="bg-white shadow rounded-lg p-6 md:p-10">
            <div class="text-center mb-8">
                <h1 class="text-3xl font-extrabold text-gray-900 mb-2">Create a new study set</h1>
                <p class="text-gray-500">Enter your terms and definitions below.</p>
            </div>

            <form action="/" method="POST" class="space-y-6">
                <div>
                    <label for="content" class="block text-sm font-medium text-gray-700 mb-2">
                        Format: <code>Term, Definition</code> (wrap Terms with commas in quotes: <code>"Term, with comma", Definition</code>)
                    </label>
                    <textarea 
                        name="content" 
                        id="content" 
                        rows="12" 
                        class="w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 border p-4 font-mono text-sm"
                        placeholder="Apple, A red fruit&#10;Banana, A yellow fruit&#10;&quot;heureux, heureuse&quot;, glücklich"
                        required
                    ></textarea>
                </div>
                <div class="flex justify-center">
                    <button type="submit" class="inline-flex items-center px-6 py-3 border border-transparent text-base font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 transition-colors">
                        Create Set
                    </button>
                </div>
            </form>
        </div>
        {% endif %}

        <!-- STUDY MODE: Interactive App -->
        {% if mode == 'study' %}
        
        <!-- Mode Switcher -->
        <div class="flex justify-center mb-8 bg-white p-1 rounded-lg shadow-sm w-fit mx-auto border border-gray-200">
            <button onclick="switchMode('flashcards')" id="btn-flashcards" class="px-6 py-2 rounded-md text-sm font-medium transition-all bg-indigo-100 text-indigo-700">
                Flashcards
            </button>
            <button onclick="switchMode('write')" id="btn-write" class="px-6 py-2 rounded-md text-sm font-medium text-gray-500 hover:text-gray-900 transition-all">
                Write
            </button>
            <button onclick="switchMode('list')" id="btn-list" class="px-6 py-2 rounded-md text-sm font-medium text-gray-500 hover:text-gray-900 transition-all">
                List
            </button>
        </div>

        <!-- APP CONTAINER -->
        <div id="app-container" class="relative">
            
            <!-- FLASHCARD VIEW -->
            <div id="view-flashcards" class="block">
                <div class="w-full aspect-[5/3] perspective-1000 cursor-pointer group" onclick="flipCard()">
                    <div id="card-inner" class="relative w-full h-full text-center transition-transform duration-500 transform-style-3d shadow-lg rounded-xl">
                        
                        <!-- Front -->
                        <div class="absolute w-full h-full backface-hidden bg-white border border-gray-200 rounded-xl flex items-center justify-center p-8">
                            <span id="fc-term" class="text-3xl font-medium text-gray-800"></span>
                            <span class="absolute top-4 left-4 text-xs font-bold text-gray-300 uppercase tracking-wider">Term</span>
                        </div>

                        <!-- Back -->
                        <div class="absolute w-full h-full backface-hidden bg-white border border-gray-200 rounded-xl flex items-center justify-center p-8 rotate-y-180">
                            <span id="fc-def" class="text-2xl text-gray-600"></span>
                            <span class="absolute top-4 left-4 text-xs font-bold text-gray-300 uppercase tracking-wider">Definition</span>
                        </div>
                    </div>
                </div>

                <!-- Controls -->
                <div class="flex items-center justify-between mt-8 px-4">
                    <button onclick="prevCard()" class="p-2 rounded-full hover:bg-gray-100 text-gray-500 transition-colors">
                        <svg class="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"></path></svg>
                    </button>
                    <span class="text-sm font-medium text-gray-400">
                        <span id="fc-current">1</span> / <span id="fc-total">0</span>
                    </span>
                    <button onclick="nextCard()" class="p-2 rounded-full hover:bg-gray-100 text-gray-500 transition-colors">
                        <svg class="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path></svg>
                    </button>
                </div>
            </div>

            <!-- WRITE VIEW -->
            <div id="view-write" class="hidden max-w-2xl mx-auto">
                
                <!-- Progress Bar -->
                <div class="w-full bg-gray-200 rounded-full h-2.5 mb-8">
                    <div id="write-progress" class="bg-indigo-600 h-2.5 rounded-full transition-all duration-300" style="width: 0%"></div>
                </div>

                <div class="bg-white shadow-lg rounded-xl p-8 border border-gray-200">
                    <div class="mb-2 text-xs font-bold text-gray-400 uppercase tracking-wider">Definition</div>
                    <div id="write-prompt" class="text-xl text-gray-800 mb-8 font-medium leading-relaxed"></div>
                    
                    <div id="write-feedback" class="hidden mb-6 p-4 rounded-md text-sm"></div>

                    <div class="relative">
                        <label for="write-input" class="block text-sm font-medium text-gray-700 mb-1">Your Answer</label>
                        <input type="text" id="write-input" class="w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 p-3 border" placeholder="Type the term..." autocomplete="off">
                        
                        <div class="mt-6 flex justify-between items-center">
                            <div class="text-sm text-gray-500">
                                Remaining: <span id="write-remaining" class="font-bold">0</span>
                            </div>
                            <div class="flex space-x-3">
                                <button onclick="overrideAnswer()" id="btn-override" class="hidden inline-flex items-center px-4 py-2 border border-yellow-300 text-sm font-medium rounded-md shadow-sm text-yellow-800 bg-yellow-50 hover:bg-yellow-100 focus:outline-none">
                                    I was right
                                </button>
                                <button onclick="checkAnswer()" id="btn-check" class="inline-flex items-center px-6 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500">
                                    Answer
                                </button>
                                <button onclick="nextWriteCard()" id="btn-next-write" class="hidden inline-flex items-center px-6 py-2 border border-gray-300 text-sm font-medium rounded-md shadow-sm text-gray-700 bg-white hover:bg-gray-50 focus:outline-none">
                                    Next Card
                                </button>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Finished State -->
                <div id="write-finished" class="hidden text-center py-10">
                    <div class="inline-flex items-center justify-center w-16 h-16 rounded-full bg-green-100 mb-4">
                        <svg class="w-8 h-8 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path></svg>
                    </div>
                    <h2 class="text-2xl font-bold text-gray-900 mb-2">Nicely done!</h2>
                    <p class="text-gray-500 mb-6">You've reviewed all the terms in this set.</p>
                    <button onclick="resetWriteMode()" class="text-indigo-600 font-medium hover:text-indigo-800">Study Again</button>
                </div>
            </div>

            <!-- LIST VIEW -->
            <div id="view-list" class="hidden">
                <div class="bg-white shadow-lg rounded-xl overflow-hidden border border-gray-200">
                    <table class="min-w-full divide-y divide-gray-200">
                        <thead class="bg-gray-50">
                            <tr>
                                <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider w-1/3">Term</th>
                                <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider w-2/3">Definition</th>
                            </tr>
                        </thead>
                        <tbody id="list-body" class="bg-white divide-y divide-gray-200">
                            <!-- Rows will be injected by JavaScript -->
                        </tbody>
                    </table>
                </div>
            </div>

        </div>
        {% endif %}

    </main>

    {% if mode == 'study' %}
    <script>
        // Data injected from Flask
        const cards = {{ cards | safe }};
        
        // --- Shared State ---
        let currentIndex = 0;
        let isFlipped = false;

        // --- Init ---
        document.addEventListener('DOMContentLoaded', () => {
            if(cards.length > 0) {
                updateFlashcard();
                initWriteMode();
            }
        });

        // --- Mode Switching ---
        function switchMode(mode) {
            const fcView = document.getElementById('view-flashcards');
            const wrView = document.getElementById('view-write');
            const listView = document.getElementById('view-list');
            
            const btnFc = document.getElementById('btn-flashcards');
            const btnWr = document.getElementById('btn-write');
            const btnList = document.getElementById('btn-list');

            // Utility to set active button state
            function setActiveButton(activeBtn) {
                [btnFc, btnWr, btnList].forEach(btn => {
                    if (btn === activeBtn) {
                        btn.classList.add('bg-indigo-100', 'text-indigo-700');
                        btn.classList.remove('text-gray-500', 'hover:text-gray-900');
                    } else {
                        btn.classList.remove('bg-indigo-100', 'text-indigo-700');
                        btn.classList.add('text-gray-500', 'hover:text-gray-900');
                    }
                });
            }

            // Hide all views initially
            [fcView, wrView, listView].forEach(view => view.classList.add('hidden'));

            if (mode === 'flashcards') {
                fcView.classList.remove('hidden');
                setActiveButton(btnFc);
            } else if (mode === 'write') {
                wrView.classList.remove('hidden');
                setActiveButton(btnWr);
            } else if (mode === 'list') {
                listView.classList.remove('hidden');
                setActiveButton(btnList);
                renderListView(); // Call function to populate list
            }
        }

        // --- Flashcard Logic ---
        function updateFlashcard() {
            const card = cards[currentIndex];
            document.getElementById('fc-term').textContent = card.term;
            document.getElementById('fc-def').textContent = card.def;
            document.getElementById('fc-current').textContent = currentIndex + 1;
            document.getElementById('fc-total').textContent = cards.length;
            
            // Reset flip
            isFlipped = false;
            document.getElementById('card-inner').classList.remove('rotate-y-180');
        }

        function flipCard() {
            isFlipped = !isFlipped;
            const cardInner = document.getElementById('card-inner');
            if (isFlipped) {
                cardInner.classList.add('rotate-y-180');
            } else {
                cardInner.classList.remove('rotate-y-180');
            }
        }

        function nextCard() {
            if (currentIndex < cards.length - 1) {
                currentIndex++;
                updateFlashcard();
            } else {
                // Loop back to start
                currentIndex = 0;
                updateFlashcard();
            }
        }

        function prevCard() {
            if (currentIndex > 0) {
                currentIndex--;
                updateFlashcard();
            } else {
                currentIndex = cards.length - 1;
                updateFlashcard();
            }
        }

        // --- Write Mode Logic ---
        let writeQueue = [];
        let currentWriteCard = null;
        let totalWriteCount = 0;
        let completedWriteCount = 0;
        let isAnsweredCorrectly = false; // Track if the current card was answered correctly (or overridden)

        function initWriteMode() {
            // Create a shuffled copy of cards
            writeQueue = [...cards].sort(() => Math.random() - 0.5);
            totalWriteCount = cards.length;
            completedWriteCount = 0;
            loadNextWriteCard();
        }

        function loadNextWriteCard() {
            const finishedDiv = document.getElementById('write-finished');
            const mainDiv = document.querySelector('#view-write > div.bg-white'); // main card container

            if (writeQueue.length === 0) {
                finishedDiv.classList.remove('hidden');
                mainDiv.classList.add('hidden');
                updateProgressBar();
                return;
            }

            finishedDiv.classList.add('hidden');
            mainDiv.classList.remove('hidden');

            currentWriteCard = writeQueue[0]; // Peek at first
            document.getElementById('write-prompt').textContent = currentWriteCard.def;
            
            const input = document.getElementById('write-input');
            input.value = '';
            input.disabled = false;
            input.focus();

            // Reset UI for new card
            document.getElementById('write-feedback').classList.add('hidden');
            document.getElementById('btn-check').classList.remove('hidden');
            document.getElementById('btn-next-write').classList.add('hidden');
            document.getElementById('btn-override').classList.add('hidden');
            document.getElementById('write-remaining').textContent = writeQueue.length;
            isAnsweredCorrectly = false;
            
            updateProgressBar();
        }

        // Helper: Standardize text to handle different apostrophe styles (smart quotes vs straight quotes)
        function normalizeText(text) {
            if (!text) return '';
            return text
                .toLowerCase()
                .trim()
                // Replace curly/smart quotes (’, ‘, etc) with standard straight quote (')
                .replace(/[\u2018\u2019\u201A\u201B\u2032\u2035]/g, "'");
        }

        function markCorrect() {
            const feedback = document.getElementById('write-feedback');
            
            // Mark as correct
            feedback.classList.remove('bg-red-50', 'text-red-800');
            feedback.classList.add('bg-green-50', 'text-green-800');
            feedback.innerHTML = `<strong>Correct!</strong> The answer is <em>${currentWriteCard.term}</em>.`;

            // Handle queue
            if (!isAnsweredCorrectly) {
                writeQueue.shift(); // Remove the card that was at the start
                completedWriteCount++;
            }
            isAnsweredCorrectly = true; // Prevents double counting if overridden after being incorrect
            
            // Update buttons
            document.getElementById('btn-check').classList.add('hidden');
            document.getElementById('btn-override').classList.add('hidden');
            document.getElementById('btn-next-write').classList.remove('hidden');
            document.getElementById('write-input').disabled = true;
            document.getElementById('btn-next-write').focus();

            updateProgressBar();
        }

        function checkAnswer() {
            const input = document.getElementById('write-input');
            const feedback = document.getElementById('write-feedback');
            
            // Compare normalized versions
            const userVal = normalizeText(input.value);
            const correctVal = normalizeText(currentWriteCard.term);

            feedback.classList.remove('hidden', 'bg-red-50', 'text-red-800', 'bg-green-50', 'text-green-800');

            if (userVal === correctVal) {
                markCorrect();
            } else {
                feedback.classList.add('bg-red-50', 'text-red-800');
                feedback.innerHTML = `<strong>Incorrect.</strong><br>You said: ${input.value}<br>Correct: <strong>${currentWriteCard.term}</strong>`;
                
                // Move to end of queue to try again later, but only if it wasn't already marked correct
                if (!isAnsweredCorrectly) {
                    const card = writeQueue.shift();
                    writeQueue.push(card);
                }
                
                // Show override and next buttons
                document.getElementById('btn-check').classList.add('hidden');
                document.getElementById('btn-override').classList.remove('hidden');
                document.getElementById('btn-next-write').classList.remove('hidden');
                document.getElementById('write-input').disabled = true;
                document.getElementById('btn-next-write').focus();
            }
            
            updateProgressBar();
        }
        
        function overrideAnswer() {
            // This function is only called when the answer was previously marked incorrect.
            markCorrect();
        }

        function nextWriteCard() {
            loadNextWriteCard();
        }

        function resetWriteMode() {
            initWriteMode();
        }

        function updateProgressBar() {
            const pct = (completedWriteCount / totalWriteCount) * 100;
            document.getElementById('write-progress').style.width = pct + '%';
        }

        // Enter key support for Write mode
        document.getElementById('write-input').addEventListener('keypress', function (e) {
            if (e.key === 'Enter') {
                if(!document.getElementById('btn-check').classList.contains('hidden')) {
                    checkAnswer();
                }
            }
        });

        // --- List View Logic ---
        function renderListView() {
            const listBody = document.getElementById('list-body');
            listBody.innerHTML = ''; // Clear previous content

            cards.forEach(card => {
                const row = document.createElement('tr');
                row.className = 'hover:bg-gray-50 transition-colors';
                row.innerHTML = `
                    <td class="px-6 py-4 whitespace-normal text-sm font-medium text-gray-900">${card.term}</td>
                    <td class="px-6 py-4 whitespace-normal text-sm text-gray-500">${card.def}</td>
                `;
                listBody.appendChild(row);
            });
        }
    </script>
    {% endif %}

</body>
</html>
"""

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        raw_content = request.form.get('content', '')
        cards = []
        
        # Parse the input text (Term, Definition)
        lines = raw_content.strip().split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            term = None
            definition = None

            # 1. Handle quoted terms: e.g., "Term, with comma", Definition
            if line.startswith('"'):
                # Find the closing quote of the term
                end_quote_index = line.find('"', 1)
                
                # Check if a comma follows the closing quote
                if end_quote_index > 0 and end_quote_index + 1 < len(line) and line[end_quote_index + 1] == ',':
                    # Term is everything inside the quotes (excluding the quotes)
                    term = line[1:end_quote_index].strip()
                    # Definition is everything after the comma (and space)
                    definition = line[end_quote_index + 2:].strip()
                
            # 2. Handle non-quoted terms (simple split)
            if not term and ',' in line:
                # split only on first comma
                parts = line.split(',', 1)
                term = parts[0].strip()
                definition = parts[1].strip()
            
            # Final clean up and append
            if term and definition:
                # Clean up definition: remove surrounding quotes if they exist (e.g., from the previous list)
                if definition.startswith('"') and definition.endswith('"'):
                    definition = definition[1:-1].strip() # Also strip whitespace inside quotes
                    
                cards.append({'term': term, 'def': definition})
        
        # Store in session to pass to study route
        session['cards'] = cards
        return redirect(url_for('study'))
        
    return render_template_string(HTML_TEMPLATE, mode='setup')

@app.route('/study')
def study():
    cards = session.get('cards', [])
    if not cards:
        return redirect(url_for('index'))
    return render_template_string(HTML_TEMPLATE, mode='study', cards=json.dumps(cards))

if __name__ == '__main__':
    app.run(debug=True, port=5000)