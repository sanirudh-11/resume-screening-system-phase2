const API_BASE = 'http://127.0.0.1:8001';
const chatBox = document.getElementById('chatBox');
const userInput = document.getElementById('userInput');
const chatForm = document.getElementById('chatForm');
const sendBtn = document.getElementById('sendBtn');
const statusEl = document.getElementById('status');
const errorEl = document.getElementById('error');

let sessionId = 'sess_' + Math.random().toString(36).slice(2);

function addMsg(text, who, meta) {
  const div = document.createElement('div');
  div.className = 'msg ' + who;
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  // Bot replies may contain <b>/<i> tags from the knowledge base; user input is escaped.
  if (who === 'bot') {
    bubble.innerHTML = text;
  } else {
    bubble.textContent = text;
  }
  div.appendChild(bubble);
  if (meta) {
    const m = document.createElement('div');
    m.className = 'meta';
    m.textContent = meta;
    div.appendChild(m);
  }
  chatBox.appendChild(div);
  chatBox.scrollTop = chatBox.scrollHeight;
  return div;
}

function setStatus(text) {
  statusEl.textContent = text;
  errorEl.textContent = '';
}

function setError(text) {
  errorEl.textContent = text;
  statusEl.textContent = '';
}

async function loadStats() {
  try {
    const res = await fetch(`${API_BASE}/api/phase2/summary`);
    const data = await res.json();
    document.getElementById('statFacts').textContent = '-';
    document.getElementById('statRules').textContent = '-';
    document.getElementById('statCandidates').textContent = (data.candidates || []).length;
    document.getElementById('statJobs').textContent = (data.jobs || []).length;
  } catch (e) {
    // stats optional
  }
}

async function sendMessage(text) {
  if (!text.trim()) return;
  addMsg(text, 'user');
  userInput.value = '';
  setStatus('Thinking...');
  sendBtn.disabled = true;

  try {
    const res = await fetch(`${API_BASE}/api/phase2/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text, session_id: sessionId }),
    });
    if (!res.ok) throw new Error('Server error ' + res.status);
    const data = await res.json();
    addMsg(data.reply, 'bot', data.intent ? 'Intent: ' + data.intent : '');
    setStatus('Offline &#183; rule-based response');
  } catch (e) {
    setError('Could not reach the backend. Make sure the Phase 2 server is running: cd phase2 && python server.py');
    addMsg("I couldn't connect to the backend. Is the Phase 2 server running?", 'bot');
  } finally {
    sendBtn.disabled = false;
    userInput.focus();
  }
}

chatForm.addEventListener('submit', (e) => {
  e.preventDefault();
  const text = userInput.value.trim();
  if (!text) return;
  sendMessage(text);
});

document.querySelectorAll('.quick-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    sendMessage(btn.getAttribute('data-q'));
  });
});

// init
addMsg("Hi! I'm your <b>offline rule-based</b> resume screening assistant. Try: <i>'is Alice eligible for J1'</i> or <i>'skills of Bob'</i>.", 'bot');
loadStats();
userInput.focus();
