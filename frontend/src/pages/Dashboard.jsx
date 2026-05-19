import { useEffect, useState, useRef } from 'react'
import { getJobs, startAgent } from '../api/agent'

const USER_ID = 'user_1'

const STATUS_COLORS = {
  applied: '#22c55e',
  matched: '#3b82f6',
  failed: '#ef4444',
  skipped: '#9ca3af',
  discovered: '#f59e0b',
}

export default function Dashboard() {
  const [jobs, setJobs] = useState([])
  const [log, setLog] = useState([])
  const [running, setRunning] = useState(false)

  const wsRef = useRef(null)

  const loadJobs = () =>
    getJobs(USER_ID).then(r => setJobs(r.data))

  useEffect(() => {
    loadJobs()

    const ws = new WebSocket(`ws://localhost:8000/api/ws/${USER_ID}`)
    wsRef.current = ws

    ws.onmessage = (e) => {
      const msg = JSON.parse(e.data)

      setLog(prev => [msg, ...prev].slice(0, 50))

      if (
        msg.type === 'job_applied' ||
        msg.type === 'job_matched'
      ) {
        loadJobs()
      }
    }

    return () => ws.close()
  }, [])

  const handleStart = async () => {
    setRunning(true)
    setLog([])

    try {
      await startAgent(USER_ID)
    } finally {
      setRunning(false)
    }
  }

  const stats = {
    total: jobs.length,
    applied: jobs.filter(j => j.status === 'applied').length,
    matched: jobs.filter(j => j.status === 'matched').length,
    failed: jobs.filter(j => j.status === 'failed').length,
  }

  return (
    <div
      style={{
        minHeight: '100vh',
        background: '#0f172a',
        color: 'white',
        padding: '40px',
        fontFamily: 'Arial',
      }}
    >
      {/* Header */}
      <div
        style={{
          maxWidth: '1200px',
          margin: '0 auto 30px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <div>
          <h1
            style={{
              margin: 0,
              fontSize: '34px',
              fontWeight: 'bold',
            }}
          >
            AI Job Agent
          </h1>

          <p
            style={{
              color: '#94a3b8',
              marginTop: '8px',
            }}
          >
            Automated job discovery & applications
          </p>
        </div>

        <button
          onClick={handleStart}
          disabled={running}
          style={{
            padding: '14px 22px',
            border: 'none',
            borderRadius: '12px',
            background: running ? '#475569' : '#7c3aed',
            color: 'white',
            cursor: 'pointer',
            fontWeight: 'bold',
            fontSize: '15px',
            boxShadow: '0 6px 18px rgba(124,58,237,0.35)',
          }}
        >
          {running ? 'Running Agent...' : 'Start Agent'}
        </button>
      </div>

      {/* Stats */}
      <div
        style={{
          maxWidth: '1200px',
          margin: '0 auto 30px',
          display: 'grid',
          gridTemplateColumns: 'repeat(4, 1fr)',
          gap: '18px',
        }}
      >
        {Object.entries(stats).map(([key, value]) => (
          <div
            key={key}
            style={{
              background: '#1e293b',
              padding: '24px',
              borderRadius: '18px',
              border: '1px solid #334155',
            }}
          >
            <p
              style={{
                margin: 0,
                color: '#94a3b8',
                fontSize: '14px',
                textTransform: 'capitalize',
              }}
            >
              {key}
            </p>

            <h2
              style={{
                marginTop: '10px',
                marginBottom: 0,
                fontSize: '36px',
              }}
            >
              {value}
            </h2>
          </div>
        ))}
      </div>

      {/* Main Grid */}
      <div
        style={{
          maxWidth: '1200px',
          margin: '0 auto',
          display: 'grid',
          gridTemplateColumns: '2fr 1fr',
          gap: '22px',
        }}
      >
        {/* Applications */}
        <div
          style={{
            background: '#111827',
            borderRadius: '20px',
            padding: '24px',
            border: '1px solid #1f2937',
          }}
        >
          <h2
            style={{
              marginTop: 0,
              marginBottom: '20px',
              fontSize: '22px',
            }}
          >
            Applications
          </h2>

          {jobs.length === 0 && (
            <div
              style={{
                padding: '30px',
                textAlign: 'center',
                color: '#94a3b8',
              }}
            >
              No applications yet
            </div>
          )}

          {jobs.map(job => (
            <div
              key={job.id}
              style={{
                background: '#1e293b',
                padding: '18px',
                borderRadius: '16px',
                marginBottom: '14px',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                border: '1px solid #334155',
              }}
            >
              <div>
                <h3
                  style={{
                    margin: 0,
                    marginBottom: '6px',
                    fontSize: '18px',
                  }}
                >
                  {job.title}
                </h3>

                <p
                  style={{
                    margin: 0,
                    color: '#94a3b8',
                    fontSize: '14px',
                  }}
                >
                  {job.company} • {job.location}
                </p>
              </div>

              <div style={{ textAlign: 'right' }}>
                <div
                  style={{
                    background: STATUS_COLORS[job.status] || '#475569',
                    color: 'white',
                    padding: '6px 12px',
                    borderRadius: '999px',
                    fontSize: '12px',
                    display: 'inline-block',
                    marginBottom: '8px',
                    textTransform: 'capitalize',
                  }}
                >
                  {job.status}
                </div>

                <p
                  style={{
                    margin: 0,
                    fontSize: '13px',
                    color: '#cbd5e1',
                  }}
                >
                  {job.match_score
                    ? `${Math.round(job.match_score * 100)}% Match`
                    : 'Pending'}
                </p>
              </div>
            </div>
          ))}
        </div>

        {/* Live Logs */}
        <div
          style={{
            background: '#111827',
            borderRadius: '20px',
            padding: '24px',
            border: '1px solid #1f2937',
            height: 'fit-content',
          }}
        >
          <h2
            style={{
              marginTop: 0,
              marginBottom: '20px',
              fontSize: '22px',
            }}
          >
            Live Logs
          </h2>

          <div
            style={{
              maxHeight: '600px',
              overflowY: 'auto',
            }}
          >
            {log.length === 0 && (
              <div
                style={{
                  color: '#94a3b8',
                  fontSize: '14px',
                }}
              >
                Waiting for agent activity...
              </div>
            )}

            {log.map((msg, index) => (
              <div
                key={index}
                style={{
                  background:
                    msg.type === 'error'
                      ? '#450a0a'
                      : '#1e293b',

                  padding: '12px',
                  borderRadius: '12px',
                  marginBottom: '10px',
                  border: '1px solid #334155',
                }}
              >
                <div
                  style={{
                    fontSize: '12px',
                    color:
                      msg.type === 'error'
                        ? '#f87171'
                        : '#cbd5e1',
                    marginBottom: '4px',
                  }}
                >
                  [{msg.type}]
                </div>

                <div
                  style={{
                    fontSize: '13px',
                    color: 'white',
                  }}
                >
                  {msg.company} — {msg.message}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}