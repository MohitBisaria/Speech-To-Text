const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

const titleInput = document.querySelector("#titleInput");
const languageSelect = document.querySelector("#languageSelect");
const transcriptInput = document.querySelector("#transcriptInput");
const interimText = document.querySelector("#interimText");
const supportStatus = document.querySelector("#supportStatus");
const startButton = document.querySelector("#startButton");
const stopButton = document.querySelector("#stopButton");
const saveButton = document.querySelector("#saveButton");
const clearButton = document.querySelector("#clearButton");
const refreshButton = document.querySelector("#refreshButton");
const historyList = document.querySelector("#historyList");
const template = document.querySelector("#historyItemTemplate");

let recognition = null;
let editingId = null;
let finalTranscript = "";

function createRecognition() {
  if (!SpeechRecognition) {
    supportStatus.textContent = "Speech recognition is not supported in this browser. Use Chrome or Edge.";
    startButton.disabled = true;
    return null;
  }

  const instance = new SpeechRecognition();
  instance.continuous = true;
  instance.interimResults = true;
  instance.lang = languageSelect.value;

  instance.onstart = () => {
    supportStatus.textContent = "Listening...";
    supportStatus.classList.add("listening");
    startButton.disabled = true;
    stopButton.disabled = false;
  };

  instance.onend = () => {
    supportStatus.textContent = "Ready";
    supportStatus.classList.remove("listening");
    startButton.disabled = false;
    stopButton.disabled = true;
    interimText.textContent = "Interim speech will appear here while you speak.";
  };

  instance.onerror = (event) => {
    supportStatus.textContent = `Speech error: ${event.error}`;
  };

  instance.onresult = (event) => {
    let interimTranscript = "";

    for (let i = event.resultIndex; i < event.results.length; i += 1) {
      const result = event.results[i];
      const text = result[0].transcript;
      if (result.isFinal) {
        finalTranscript += `${text.trim()} `;
      } else {
        interimTranscript += text;
      }
    }

    transcriptInput.value = finalTranscript.trim();
    interimText.textContent = interimTranscript || "Listening for the next phrase...";
  };

  return instance;
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });

  if (!response.ok) {
    const message = response.statusText || "Request failed";
    throw new Error(message);
  }

  if (response.status === 204) {
    return null;
  }

  return response.json();
}

function getPayload() {
  return {
    title: titleInput.value.trim(),
    language: languageSelect.value,
    text: transcriptInput.value.trim(),
  };
}

function resetEditor() {
  editingId = null;
  titleInput.value = "New transcription";
  transcriptInput.value = "";
  finalTranscript = "";
  saveButton.textContent = "Save";
}

async function saveTranscript() {
  const payload = getPayload();
  if (!payload.title || !payload.text) {
    supportStatus.textContent = "Add a title and transcript before saving.";
    return;
  }

  if (editingId) {
    await requestJson(`/api/transcriptions/${editingId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  } else {
    await requestJson("/api/transcriptions", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  supportStatus.textContent = "Saved to database";
  resetEditor();
  await loadHistory();
}

function editItem(item) {
  editingId = item.id;
  titleInput.value = item.title;
  languageSelect.value = item.language;
  transcriptInput.value = item.text;
  finalTranscript = item.text ? `${item.text.trim()} ` : "";
  saveButton.textContent = "Update";
  transcriptInput.focus();
}

async function deleteItem(item) {
  const confirmed = window.confirm(`Delete "${item.title}"?`);
  if (!confirmed) {
    return;
  }

  await requestJson(`/api/transcriptions/${item.id}`, { method: "DELETE" });
  if (editingId === item.id) {
    resetEditor();
  }
  await loadHistory();
}

function formatDate(epochSeconds) {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(epochSeconds * 1000));
}

function renderHistory(items) {
  historyList.textContent = "";

  if (!items.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = "No saved transcriptions yet.";
    historyList.append(empty);
    return;
  }

  for (const item of items) {
    const node = template.content.firstElementChild.cloneNode(true);
    node.querySelector("h3").textContent = item.title;
    node.querySelector(".history-meta").textContent = `${item.language} · Updated ${formatDate(item.updated_at)}`;
    node.querySelector(".history-preview").textContent = item.text;
    node.querySelector(".edit-button").addEventListener("click", () => editItem(item));
    node.querySelector(".delete-button").addEventListener("click", () => deleteItem(item));
    historyList.append(node);
  }
}

async function loadHistory() {
  const items = await requestJson("/api/transcriptions");
  renderHistory(items);
}

startButton.addEventListener("click", () => {
  if (!recognition) {
    recognition = createRecognition();
  }
  if (!recognition) {
    return;
  }

  finalTranscript = transcriptInput.value ? `${transcriptInput.value.trim()} ` : "";
  recognition.lang = languageSelect.value;
  recognition.start();
});

stopButton.addEventListener("click", () => {
  if (recognition) {
    recognition.stop();
  }
});

saveButton.addEventListener("click", () => {
  saveTranscript().catch((error) => {
    supportStatus.textContent = error.message;
  });
});

clearButton.addEventListener("click", resetEditor);
refreshButton.addEventListener("click", () => loadHistory());

languageSelect.addEventListener("change", () => {
  if (recognition) {
    recognition.lang = languageSelect.value;
  }
});

if (SpeechRecognition) {
  supportStatus.textContent = "Ready";
} else {
  createRecognition();
}

loadHistory().catch((error) => {
  supportStatus.textContent = error.message;
});
