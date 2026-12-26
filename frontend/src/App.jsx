import { useEffect, useState } from "react";
import "./App.css";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/v1";

// Local use only: a key placed in a frontend build is visible to anyone who
// can load the page, so it is not a secret.
const API_KEY = import.meta.env.VITE_API_KEY || "";

function apiFetch(url, options = {}) {
  const headers = { ...(options.headers || {}) };

  if (API_KEY) {
    headers["X-API-Key"] = API_KEY;
  }

  return fetch(url, { ...options, headers });
}

function App() {
  const [activePage, setActivePage] = useState("dashboard");
  const [tasks, setTasks] = useState([]);
  const [agents, setAgents] = useState([]);
  const [executions, setExecutions] = useState([]);
  const [documents, setDocuments] = useState([]);

  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");

  const [taskTitle, setTaskTitle] = useState("");
  const [taskDescription, setTaskDescription] = useState("");
  const [selectedAgent, setSelectedAgent] = useState("");

  const [editingTaskId, setEditingTaskId] = useState(null);
  const [editTaskTitle, setEditTaskTitle] = useState("");
  const [editTaskDescription, setEditTaskDescription] = useState("");
  const [editTaskAgent, setEditTaskAgent] = useState("");
  const [taskActionLoading, setTaskActionLoading] = useState(null);

  const [agentName, setAgentName] = useState("");
  const [agentRole, setAgentRole] = useState("");
  const [agentCapabilities, setAgentCapabilities] = useState("");

  const [ragQuestion, setRagQuestion] = useState("");
  const [ragAnswer, setRagAnswer] = useState("");
  const [ragLoading, setRagLoading] = useState(false);

  // State is only set inside promise callbacks, so the mount effect can call
  // this without setting state synchronously.
  function fetchData() {
    return Promise.all([
      apiFetch(`${API}/tasks`),
      apiFetch(`${API}/agents`),
      apiFetch(`${API}/execution`),
      apiFetch(`${API}/documents`),
    ])
      .then(async ([taskRes, agentRes, executionRes, documentRes]) => {
        if (
          !taskRes.ok ||
          !agentRes.ok ||
          !executionRes.ok ||
          !documentRes.ok
        ) {
          throw new Error("Unable to load backend data.");
        }

        setTasks(await taskRes.json());
        setAgents(await agentRes.json());

        const executionData = await executionRes.json();
        setExecutions(executionData.executions || executionData || []);

        setDocuments(await documentRes.json());
      })
      .catch((error) => setMessage(error.message))
      .finally(() => setLoading(false));
  }

  function refreshData() {
    setLoading(true);
    return fetchData();
  }

  useEffect(() => {
    fetchData();
  }, []);

  async function createTask(event) {
    event.preventDefault();

    if (!taskTitle.trim() || !taskDescription.trim()) {
      setMessage("Please enter a task title and description.");
      return;
    }

    try {
      const response = await apiFetch(`${API}/tasks`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          title: taskTitle,
          description: taskDescription,
          agent_id: selectedAgent ? Number(selectedAgent) : null,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to create task.");
      }

      setTaskTitle("");
      setTaskDescription("");
      setSelectedAgent("");
      setMessage("Task created successfully.");
      await refreshData();
    } catch (error) {
      setMessage(error.message);
    }
  }

  function startEditingTask(task) {
    setEditingTaskId(task.id);
    setEditTaskTitle(task.title || "");
    setEditTaskDescription(task.description || "");
    setEditTaskAgent(task.agent_id ? String(task.agent_id) : "");
    setMessage("");
  }

  function cancelEditingTask() {
    setEditingTaskId(null);
    setEditTaskTitle("");
    setEditTaskDescription("");
    setEditTaskAgent("");
  }

  async function updateTask(taskId) {
    if (!editTaskTitle.trim()) {
      setMessage("Task title cannot be empty.");
      return;
    }

    try {
      setTaskActionLoading(taskId);

      const response = await apiFetch(`${API}/tasks/${taskId}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          title: editTaskTitle,
          description: editTaskDescription,
          agent_id: editTaskAgent ? Number(editTaskAgent) : null,
        }),
      });

      const data =
        response.status === 204 ? null : await response.json();

      if (!response.ok) {
        throw new Error(data?.detail || "Failed to update task.");
      }

      cancelEditingTask();
      setMessage("Task updated successfully.");
      await refreshData();
    } catch (error) {
      setMessage(error.message);
    } finally {
      setTaskActionLoading(null);
    }
  }

  async function deleteTask(taskId) {
    const confirmed = window.confirm(
      "Are you sure you want to delete this task?"
    );

    if (!confirmed) {
      return;
    }

    try {
      setTaskActionLoading(taskId);

      const response = await apiFetch(`${API}/tasks/${taskId}`, {
        method: "DELETE",
      });

      if (!response.ok) {
        const data = await response.json().catch(() => null);
        throw new Error(data?.detail || "Failed to delete task.");
      }

      if (editingTaskId === taskId) {
        cancelEditingTask();
      }

      setMessage("Task deleted successfully.");
      await refreshData();
    } catch (error) {
      setMessage(error.message);
    } finally {
      setTaskActionLoading(null);
    }
  }

  async function executeTask(taskId) {
    try {
      setTaskActionLoading(taskId);
      setMessage("Executing task...");

      const response = await apiFetch(`${API}/execution/tasks/${taskId}`, {
        method: "POST",
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Task execution failed.");
      }

      setMessage("Task executed successfully.");
      await refreshData();
    } catch (error) {
      setMessage(error.message);
    } finally {
      setTaskActionLoading(null);
    }
  }

  async function createAgent(event) {
    event.preventDefault();

    if (!agentName.trim() || !agentRole.trim()) {
      setMessage("Agent name and role are required.");
      return;
    }

    try {
      const response = await apiFetch(`${API}/agents`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          name: agentName,
          role: agentRole,
          capabilities: agentCapabilities,
          description: `${agentRole} agent`,
        }),
      });

      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.detail || "Failed to create agent.");
      }

      setAgentName("");
      setAgentRole("");
      setAgentCapabilities("");
      setMessage("Agent created successfully.");
      await refreshData();
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function uploadDocument(event) {
    const file = event.target.files?.[0];

    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    try {
      setMessage("Uploading document...");

      const response = await apiFetch(`${API}/documents/upload`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Document upload failed.");
      }

      setMessage(`Document "${file.name}" uploaded successfully.`);
      await refreshData();
    } catch (error) {
      setMessage(error.message);
    }

    event.target.value = "";
  }

  async function askRAG(event) {
    event.preventDefault();

    if (!ragQuestion.trim()) {
      setMessage("Enter a question.");
      return;
    }

    setRagLoading(true);
    setRagAnswer("");

    try {
      const taskResponse = await apiFetch(`${API}/tasks`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          title: "RAG Question",
          description: ragQuestion,
          agent_id: selectedAgent ? Number(selectedAgent) : null,
        }),
      });

      if (!taskResponse.ok) {
        throw new Error("Could not create RAG task.");
      }

      const task = await taskResponse.json();

      const executionResponse = await apiFetch(
        `${API}/execution/tasks/${task.id}`,
        {
          method: "POST",
        }
      );

      const execution = await executionResponse.json();

      if (!executionResponse.ok) {
        throw new Error(
          execution.detail || execution.result || "RAG execution failed."
        );
      }

      setRagAnswer(execution.result || "No answer returned.");
      setMessage("RAG answer generated successfully.");
      await refreshData();
    } catch (error) {
      setMessage(error.message);
    } finally {
      setRagLoading(false);
    }
  }

  function renderDashboard() {
    return (
      <>
        <div className="hero">
          <div>
            <span className="eyebrow">AI OPERATIONS</span>
            <h1>Enterprise AI Dashboard</h1>
            <p>
              Manage intelligent agents, tasks, documents and AI executions
              from one platform.
            </p>
          </div>

          <div className="system-status">
            <span className="status-dot"></span>
            System Online
          </div>
        </div>

        <div className="stats-grid">
          <StatCard
            title="TOTAL TASKS"
            value={tasks.length}
            text="Managed AI tasks"
          />
          <StatCard
            title="ACTIVE AGENTS"
            value={agents.filter((a) => a.status === "active").length}
            text="Available agents"
          />
          <StatCard
            title="EXECUTIONS"
            value={executions.length}
            text="AI executions"
          />
          <StatCard
            title="DOCUMENTS"
            value={documents.length}
            text="Knowledge sources"
          />
        </div>

        <div className="dashboard-grid">
          <section className="panel">
            <div className="panel-header">
              <div>
                <span className="section-label">TASK PIPELINE</span>
                <h2>Recent Tasks</h2>
              </div>
              <button onClick={() => setActivePage("tasks")}>
                View All
              </button>
            </div>

            {tasks.length === 0 ? (
              <EmptyState text="No tasks available yet." />
            ) : (
              <div className="list">
                {tasks.slice(0, 5).map((task) => (
                  <div className="list-item" key={task.id}>
                    <div>
                      <strong>{task.title}</strong>
                      <span>{task.description}</span>
                    </div>
                    <Badge status={task.status} />
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="panel">
            <div className="panel-header">
              <div>
                <span className="section-label">AI EXECUTION</span>
                <h2>Latest Results</h2>
              </div>
              <button onClick={() => setActivePage("executions")}>
                History
              </button>
            </div>

            {executions.length === 0 ? (
              <EmptyState text="No executions yet." />
            ) : (
              <div className="list">
                {executions.slice(0, 5).map((execution) => (
                  <div className="list-item" key={execution.id}>
                    <div>
                      <strong>Execution #{execution.id}</strong>
                      <span>{execution.result || "No result"}</span>
                    </div>
                    <Badge status={execution.status} />
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </>
    );
  }

  function renderTasks() {
    return (
      <>
        <PageTitle
          eyebrow="TASK MANAGEMENT"
          title="AI Tasks"
          description="Create and execute enterprise tasks using intelligent agents."
        />

        <section className="panel form-panel">
          <div className="section-label">CREATE TASK</div>

          <form onSubmit={createTask} className="form-grid">
            <input
              value={taskTitle}
              onChange={(e) => setTaskTitle(e.target.value)}
              placeholder="Task title"
            />

            <select
              value={selectedAgent}
              onChange={(e) => setSelectedAgent(e.target.value)}
            >
              <option value="">Automatic agent selection</option>
              {agents.map((agent) => (
                <option key={agent.id} value={agent.id}>
                  {agent.name}
                </option>
              ))}
            </select>

            <textarea
              value={taskDescription}
              onChange={(e) => setTaskDescription(e.target.value)}
              placeholder="Describe what the AI should accomplish..."
              rows="4"
            />

            <button className="primary-button" type="submit">
              Create Task
            </button>
          </form>
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <span className="section-label">TASK LIST</span>
              <h2>All Tasks</h2>
            </div>
          </div>

          {tasks.length === 0 ? (
            <EmptyState text="No tasks created yet." />
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>TASK</th>
                    <th>STATUS</th>
                    <th>ACTION</th>
                  </tr>
                </thead>

                <tbody>
                  {tasks.map((task) => (
                    <tr key={task.id}>
                      <td>#{task.id}</td>

                      <td>
                        {editingTaskId === task.id ? (
                          <div className="task-edit-form">
                            <input
                              value={editTaskTitle}
                              onChange={(e) =>
                                setEditTaskTitle(e.target.value)
                              }
                              placeholder="Task title"
                            />

                            <textarea
                              value={editTaskDescription}
                              onChange={(e) =>
                                setEditTaskDescription(e.target.value)
                              }
                              placeholder="Task description"
                              rows="3"
                            />

                            <select
                              value={editTaskAgent}
                              onChange={(e) =>
                                setEditTaskAgent(e.target.value)
                              }
                            >
                              <option value="">
                                Automatic agent selection
                              </option>

                              {agents.map((agent) => (
                                <option key={agent.id} value={agent.id}>
                                  {agent.name}
                                </option>
                              ))}
                            </select>
                          </div>
                        ) : (
                          <>
                            <strong>{task.title}</strong>
                            <small>{task.description}</small>
                          </>
                        )}
                      </td>

                      <td>
                        <Badge status={task.status} />
                      </td>

                      <td>
                        {editingTaskId === task.id ? (
                          <div className="action-group">
                            <button
                              className="small-button"
                              onClick={() => updateTask(task.id)}
                              disabled={taskActionLoading === task.id}
                            >
                              {taskActionLoading === task.id
                                ? "Saving..."
                                : "Save"}
                            </button>

                            <button
                              className="small-button secondary-button"
                              onClick={cancelEditingTask}
                              disabled={taskActionLoading === task.id}
                            >
                              Cancel
                            </button>
                          </div>
                        ) : (
                          <div className="action-group">
                            <button
                              className="small-button"
                              onClick={() => startEditingTask(task)}
                              disabled={taskActionLoading === task.id}
                            >
                              Edit
                            </button>

                            <button
                              className="small-button"
                              onClick={() => executeTask(task.id)}
                              disabled={taskActionLoading === task.id}
                            >
                              {taskActionLoading === task.id
                                ? "Working..."
                                : "Execute"}
                            </button>

                            <button
                              className="small-button danger-button"
                              onClick={() => deleteTask(task.id)}
                              disabled={taskActionLoading === task.id}
                            >
                              Delete
                            </button>
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </>
    );
  }

  function renderAgents() {
    return (
      <>
        <PageTitle
          eyebrow="AGENT ORCHESTRATION"
          title="AI Agents"
          description="Configure intelligent agents and their capabilities."
        />

        <section className="panel form-panel">
          <div className="section-label">CREATE AGENT</div>

          <form onSubmit={createAgent} className="form-grid">
            <input
              value={agentName}
              onChange={(e) => setAgentName(e.target.value)}
              placeholder="Agent name"
            />

            <input
              value={agentRole}
              onChange={(e) => setAgentRole(e.target.value)}
              placeholder="Agent role"
            />

            <input
              value={agentCapabilities}
              onChange={(e) => setAgentCapabilities(e.target.value)}
              placeholder="Capabilities e.g. Python, SQL, RAG"
            />

            <button className="primary-button" type="submit">
              Create Agent
            </button>
          </form>
        </section>

        <div className="card-grid">
          {agents.map((agent) => (
            <div className="agent-card" key={agent.id}>
              <div className="agent-icon">AI</div>

              <div className="agent-info">
                <h3>{agent.name}</h3>
                <p>{agent.role}</p>
                <span>
                  {agent.capabilities || "General AI capabilities"}
                </span>
              </div>

              <Badge status={agent.status} />
            </div>
          ))}

          {agents.length === 0 && (
            <EmptyState text="No agents configured yet." />
          )}
        </div>
      </>
    );
  }

  function renderExecutions() {
    return (
      <>
        <PageTitle
          eyebrow="EXECUTION ENGINE"
          title="AI Executions"
          description="Monitor task execution history and generated results."
        />

        <section className="panel">
          {executions.length === 0 ? (
            <EmptyState text="No executions recorded yet." />
          ) : (
            <div className="execution-list">
              {executions.map((execution) => (
                <div className="execution-card" key={execution.id}>
                  <div>
                    <span className="execution-id">
                      EXECUTION #{execution.id}
                    </span>
                    <h3>Task #{execution.task_id}</h3>
                    <p>{execution.result || "No result available."}</p>
                  </div>

                  <Badge status={execution.status} />
                </div>
              ))}
            </div>
          )}
        </section>
      </>
    );
  }

  function renderDocuments() {
    return (
      <>
        <PageTitle
          eyebrow="KNOWLEDGE ENGINE"
          title="Documents & RAG"
          description="Upload enterprise knowledge and ask grounded AI questions."
        />

        <section className="rag-grid">
          <div className="panel">
            <span className="section-label">DOCUMENT INGESTION</span>
            <h2>Upload Knowledge</h2>
            <p className="muted">
              Supported formats: TXT, PDF and DOCX.
            </p>

            <label className="upload-box">
              <span>+</span>
              <strong>Choose document</strong>
              <small>Upload enterprise knowledge</small>
              <input
                type="file"
                accept=".txt,.pdf,.docx"
                onChange={uploadDocument}
              />
            </label>

            <div className="document-list">
              {documents.map((document) => (
                <div className="document-item" key={document.id}>
                  <div>
                    <strong>{document.filename}</strong>
                    <span>{document.status}</span>
                  </div>
                  <Badge status={document.status} />
                </div>
              ))}

              {documents.length === 0 && (
                <EmptyState text="No documents uploaded." />
              )}
            </div>
          </div>

          <div className="panel">
            <span className="section-label">
              RETRIEVAL AUGMENTED GENERATION
            </span>
            <h2>Ask Your Knowledge Base</h2>
            <p className="muted">
              Ask a question and receive an answer grounded in your uploaded
              enterprise documents.
            </p>

            <form onSubmit={askRAG}>
              <textarea
                className="rag-input"
                value={ragQuestion}
                onChange={(e) => setRagQuestion(e.target.value)}
                placeholder="Ask something about your documents..."
                rows="5"
              />

              <button className="primary-button" type="submit">
                {ragLoading ? "Generating..." : "Ask AI"}
              </button>
            </form>

            {ragAnswer && (
              <div className="answer-box">
                <span className="section-label">AI ANSWER</span>
                <p>{ragAnswer}</p>
              </div>
            )}
          </div>
        </section>
      </>
    );
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">E</div>
          <div>
            <strong>Enterprise AI</strong>
            <span>Operating System</span>
          </div>
        </div>

        <div className="model-badge">
          <span>●</span>
          RAG Enabled
          <strong>GPT OSS 20B</strong>
        </div>

        <nav>
          <span className="nav-title">AI OPERATIONS</span>

          <NavButton
            active={activePage === "dashboard"}
            onClick={() => setActivePage("dashboard")}
            icon="⌂"
          >
            Dashboard
          </NavButton>

          <NavButton
            active={activePage === "agents"}
            onClick={() => setActivePage("agents")}
            icon="◈"
          >
            Agents
          </NavButton>

          <NavButton
            active={activePage === "tasks"}
            onClick={() => setActivePage("tasks")}
            icon="✓"
          >
            Tasks
          </NavButton>

          <NavButton
            active={activePage === "executions"}
            onClick={() => setActivePage("executions")}
            icon="⚡"
          >
            Executions
          </NavButton>

          <NavButton
            active={activePage === "documents"}
            onClick={() => setActivePage("documents")}
            icon="▤"
          >
            Documents & RAG
          </NavButton>
        </nav>

        <div className="sidebar-footer">
          <span>PLATFORM STATUS</span>
          <div>
            <i></i>
            All systems operational
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <span className="topbar-label">ENTERPRISE AI PLATFORM</span>
            <strong>AI Operations Center</strong>
          </div>

          <button className="refresh-button" onClick={refreshData}>
            ↻ Refresh
          </button>
        </header>

        {message && (
          <div className="notification notification-info">
            <span>{message}</span>
            <button onClick={() => setMessage("")}>×</button>
          </div>
        )}

        {loading ? (
          <div className="loading-screen">
            <div className="loader"></div>
            Loading Enterprise AI Platform...
          </div>
        ) : (
          <div className="content">
            {activePage === "dashboard" && renderDashboard()}
            {activePage === "tasks" && renderTasks()}
            {activePage === "agents" && renderAgents()}
            {activePage === "executions" && renderExecutions()}
            {activePage === "documents" && renderDocuments()}
          </div>
        )}
      </main>
    </div>
  );
}

function StatCard({ title, value, text }) {
  return (
    <div className="stat-card">
      <span>{title}</span>
      <strong>{value}</strong>
      <small>{text}</small>
    </div>
  );
}

function PageTitle({ eyebrow, title, description }) {
  return (
    <div className="page-title">
      <span className="eyebrow">{eyebrow}</span>
      <h1>{title}</h1>
      <p>{description}</p>
    </div>
  );
}

function NavButton({ active, onClick, icon, children }) {
  return (
    <button
      className={`nav-button ${active ? "active" : ""}`}
      onClick={onClick}
    >
      <span>{icon}</span>
      {children}
    </button>
  );
}

function Badge({ status }) {
  const normalized = String(status || "unknown").toLowerCase();

  return (
    <span className={`badge badge-${normalized}`}>
      {normalized}
    </span>
  );
}

function EmptyState({ text }) {
  return <div className="empty-state">{text}</div>;
}

export default App;
