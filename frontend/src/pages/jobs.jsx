import { useEffect, useState, useCallback } from 'react'
import {
  listJobs,
  getStats,
  updateStatus,
  deleteJob,
  retryJob,
} from '../api/jobs'

const USER_ID = 'user_1'

// ── palette matches your existing dark theme ──────────────────────
const C = {
  bg:       '#0f172a',
  surface:  '#111827',
  card:     '#1e293b',
  border:   '#334155',
  muted:    '#475569',
  text:     '#f1f5f9',
  sub:      '#94a3b8',
  purple:   '#7c3aed',
  blue:     '#3b82f6',
  green:    '#22c55e',
  yellow:   '#f59e0b',
  red:      '#ef4444',
  cyan:     '#06b6d4',
}

const STATUS_META = {
  applied:    { color: C.green,  bg: '#052e16', label: 'Applied' },
  matched:    { color: C.blue,   bg: '#0c1a2e', label: 'Matched' },
  tailored:   { color: C.cyan,   bg: '#0a1f22', label: 'Tailored' },
  discovered: { color: C.yellow, bg: '#1c1407', label: 'Discovered' },
  failed:     { color: C.red,    bg: '#1f0707', label: 'Failed' },
  skipped:    { color: C.muted,  bg: '#1a1f2e', label: 'Skipped' },
  withdrawn:  { color: '#a855f7',bg: '#1a0d26', label: 'Withdrawn' },
}

const SOURCE_META = {
  careers_page: { label: 'Careers', color: C.purple },
  linkedin:     { label: 'LinkedIn', color: '#0a66c2' },
  naukri:       { label: 'Naukri',   color: '#ef4444' },
  unknown:      { label: 'Other',    color: C.muted },
}

// ── tiny helpers ──────────────────────────────────────────────────
const Badge = ({ label, color, bg }) => (
  <span style={{
    display: 'inline-block',
    padding: '3px 10px',
    borderRadius: 999,
    fontSize: 11,
    fontWeight: 600,
    color,
    background: bg,
    border: `1px solid ${color}44`,
    letterSpacing: '0.03em',
    whiteSpace: 'nowrap',
  }}>
    {label}
  </span>
)

const ScoreRing = ({ score }) => {
  if (score == null) return <span style={{ color: C.muted, fontSize: 12 }}>—</span>
  const pct = Math.round(score * 100)
  const color = pct >= 80 ? C.green : pct >= 65 ? C.yellow : C.red
  return (
    <div style={{ textAlign: 'center' }}>
      <div style={{
        width: 44, height: 44, borderRadius: '50%',
        border: `3px solid ${color}`,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        fontSize: 12, fontWeight: 700, color,
      }}>
        {pct}%
      </div>
    </div>
  )
}

const StatCard = ({ label, value, color, sub }) => (
  <div style={{
    background: C.card,
    border: `1px solid ${C.border}`,
    borderRadius: 16,
    padding: '20px 24px',
  }}>
    <p style={{ margin: 0, color: C.sub, fontSize: 12, textTransform: 'uppercase',
      letterSpacing: '0.08em', marginBottom: 8 }}>
      {label}
    </p>
    <div style={{ display: 'flex', alignItems: 'baseline', gap: 6 }}>
      <span style={{ fontSize: 32, fontWeight: 700, color: color || C.text }}>
        {value ?? '—'}
      </span>
      {sub && <span style={{ fontSize: 12, color: C.muted }}>{sub}</span>}
    </div>
  </div>
)

// ── Detail modal ──────────────────────────────────────────────────
function JobModal({ job, onClose, onStatusChange }) {
  const [saving, setSaving] = useState(false)
  const [newStatus, setNewStatus] = useState(job.status)

  const handleSave = async () => {
    if (newStatus === job.status) return onClose()
    setSaving(true)
    await updateStatus(USER_ID, job.id, newStatus)
    onStatusChange(job.id, newStatus)
    setSaving(false)
    onClose()
  }

  const sm = STATUS_META[job.status] || STATUS_META.discovered
  const src = SOURCE_META[job.source] || SOURCE_META.unknown

  return (
    <div style={{
      position: 'fixed', inset: 0, zIndex: 999,
      background: 'rgba(0,0,0,0.75)', backdropFilter: 'blur(4px)',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      padding: 24,
    }} onClick={onClose}>
      <div style={{
        background: C.surface, border: `1px solid ${C.border}`,
        borderRadius: 24, padding: 32, width: '100%', maxWidth: 600,
        maxHeight: '85vh', overflowY: 'auto',
        boxShadow: '0 24px 60px rgba(0,0,0,0.6)',
      }} onClick={e => e.stopPropagation()}>

        {/* title row */}
        <div style={{ display: 'flex', justifyContent: 'space-between',
          alignItems: 'flex-start', marginBottom: 20 }}>
          <div>
            <h2 style={{ margin: 0, fontSize: 22, color: C.text }}>{job.title}</h2>
            <p style={{ margin: '6px 0 0', color: C.sub, fontSize: 14 }}>
              {job.company} &nbsp;·&nbsp; {job.location}
            </p>
          </div>
          <button onClick={onClose} style={{
            background: 'none', border: 'none', color: C.muted,
            fontSize: 22, cursor: 'pointer', lineHeight: 1,
          }}>×</button>
        </div>

        {/* badges row */}
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 20 }}>
          <Badge label={sm.label} color={sm.color} bg={sm.bg} />
          <Badge label={src.label} color={src.color} bg={`${src.color}22`} />
          {job.match_score != null && (
            <Badge
              label={`${Math.round(job.match_score * 100)}% match`}
              color={job.match_score >= 0.8 ? C.green : C.yellow}
              bg={job.match_score >= 0.8 ? '#052e16' : '#1c1407'}
            />
          )}
        </div>

        {/* apply URL */}
        <div style={{ marginBottom: 20 }}>
          <label style={labelSt}>Apply URL</label>
          <a href={job.apply_url} target="_blank" rel="noreferrer"
            style={{ color: C.blue, fontSize: 13, wordBreak: 'break-all' }}>
            {job.apply_url}
          </a>
        </div>

        {/* cover letter */}
        {job.cover_letter && (
          <div style={{ marginBottom: 20 }}>
            <label style={labelSt}>Cover Letter (AI Generated)</label>
            <div style={{
              background: C.card, borderRadius: 12, padding: 16,
              fontSize: 13, lineHeight: 1.7, color: C.sub,
              border: `1px solid ${C.border}`,
              maxHeight: 200, overflowY: 'auto',
            }}>
              {job.cover_letter}
            </div>
          </div>
        )}

        {/* description */}
        {job.description && (
          <div style={{ marginBottom: 20 }}>
            <label style={labelSt}>Job Description</label>
            <div style={{
              background: C.card, borderRadius: 12, padding: 16,
              fontSize: 13, lineHeight: 1.7, color: C.sub,
              border: `1px solid ${C.border}`,
              maxHeight: 180, overflowY: 'auto',
            }}>
              {job.description}
            </div>
          </div>
        )}

        {/* dates */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr',
          gap: 12, marginBottom: 24 }}>
          <div>
            <label style={labelSt}>Discovered</label>
            <p style={{ margin: 0, fontSize: 13, color: C.sub }}>
              {new Date(job.discovered_at).toLocaleString()}
            </p>
          </div>
          {job.applied_at && (
            <div>
              <label style={labelSt}>Applied</label>
              <p style={{ margin: 0, fontSize: 13, color: C.green }}>
                {new Date(job.applied_at).toLocaleString()}
              </p>
            </div>
          )}
          {job.confirmation_id && (
            <div>
              <label style={labelSt}>Confirmation ID</label>
              <p style={{ margin: 0, fontSize: 13, color: C.green }}>
                {job.confirmation_id}
              </p>
            </div>
          )}
        </div>

        {/* manual status override */}
        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          <select value={newStatus}
            onChange={e => setNewStatus(e.target.value)}
            style={{
              flex: 1, padding: '10px 14px', borderRadius: 10,
              background: C.card, border: `1px solid ${C.border}`,
              color: C.text, fontSize: 13, outline: 'none',
            }}>
            {Object.entries(STATUS_META).map(([k, v]) => (
              <option key={k} value={k}>{v.label}</option>
            ))}
          </select>
          <button onClick={handleSave} disabled={saving} style={{
            padding: '10px 20px', borderRadius: 10, border: 'none',
            background: C.purple, color: 'white', fontWeight: 600,
            fontSize: 13, cursor: 'pointer',
          }}>
            {saving ? 'Saving…' : 'Update'}
          </button>
        </div>
      </div>
    </div>
  )
}

// ── Main Jobs page ────────────────────────────────────────────────
export default function Jobs() {
  const [jobs,       setJobs]       = useState([])
  const [stats,      setStats]      = useState(null)
  const [loading,    setLoading]    = useState(true)
  const [selected,   setSelected]   = useState(null)   // job for modal

  // filters
  const [filterStatus, setFilterStatus] = useState('all')
  const [filterSource, setFilterSource] = useState('all')
  const [search,       setSearch]       = useState('')
  const [minScore,     setMinScore]     = useState(0)

  // ── data fetching ────────────────────────────────────────────────
  const load = useCallback(async () => {
    setLoading(true)
    const params = {}
    if (filterStatus !== 'all') params.status = filterStatus
    if (filterSource !== 'all') params.source = filterSource
    if (search.trim())          params.search = search.trim()
    if (minScore > 0)           params.min_score = minScore / 100

    const [jobsRes, statsRes] = await Promise.all([
      listJobs(USER_ID, params),
      getStats(USER_ID),
    ])
    setJobs(jobsRes.data)
    setStats(statsRes.data)
    setLoading(false)
  }, [filterStatus, filterSource, search, minScore])

  useEffect(() => { load() }, [load])

  // ── actions ──────────────────────────────────────────────────────
  const handleRetry = async (e, jobId) => {
    e.stopPropagation()
    await retryJob(USER_ID, jobId)
    load()
  }

  const handleDelete = async (e, jobId) => {
    e.stopPropagation()
    if (!window.confirm('Remove this job record?')) return
    await deleteJob(USER_ID, jobId)
    setJobs(prev => prev.filter(j => j.id !== jobId))
  }

  const handleStatusChange = (jobId, newStatus) => {
    setJobs(prev => prev.map(j =>
      j.id === jobId ? { ...j, status: newStatus } : j
    ))
  }

  // ── render ───────────────────────────────────────────────────────
  return (
    <div style={{
      minHeight: '100vh',
      background: C.bg,
      color: C.text,
      fontFamily: "'DM Sans', 'Segoe UI', sans-serif",
      padding: '40px 40px',
    }}>
      <div style={{ maxWidth: 1200, margin: '0 auto' }}>

        {/* ── Page header ── */}
        <div style={{ marginBottom: 32 }}>
          <h1 style={{ margin: 0, fontSize: 32, fontWeight: 700 }}>
            Applications
          </h1>
          <p style={{ margin: '8px 0 0', color: C.sub, fontSize: 14 }}>
            All jobs discovered, scored, and applied to by the agent
          </p>
        </div>

        {/* ── Stats strip ── */}
        {stats && (
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(7, 1fr)',
            gap: 12,
            marginBottom: 32,
          }}>
            <StatCard label="Total"      value={stats.total}      />
            <StatCard label="Discovered" value={stats.discovered} color={C.yellow} />
            <StatCard label="Matched"    value={stats.matched}    color={C.blue}   />
            <StatCard label="Tailored"   value={stats.tailored}   color={C.cyan}   />
            <StatCard label="Applied"    value={stats.applied}    color={C.green}  />
            <StatCard label="Failed"     value={stats.failed}     color={C.red}    />
            <StatCard
              label="Avg Score"
              value={stats.avg_match_score != null
                ? `${Math.round(stats.avg_match_score * 100)}%`
                : '—'}
              color={C.purple}
            />
          </div>
        )}

        {/* ── Source breakdown ── */}
        {stats?.by_source && Object.keys(stats.by_source).length > 0 && (
          <div style={{
            display: 'flex', gap: 12, marginBottom: 28, flexWrap: 'wrap',
          }}>
            {Object.entries(stats.by_source).map(([src, cnt]) => {
              const m = SOURCE_META[src] || SOURCE_META.unknown
              return (
                <div key={src} style={{
                  background: C.card, border: `1px solid ${C.border}`,
                  borderRadius: 12, padding: '10px 18px',
                  display: 'flex', alignItems: 'center', gap: 10,
                }}>
                  <div style={{
                    width: 8, height: 8, borderRadius: '50%',
                    background: m.color,
                  }} />
                  <span style={{ fontSize: 13, color: C.sub }}>{m.label}</span>
                  <span style={{ fontSize: 15, fontWeight: 700, color: C.text }}>
                    {cnt}
                  </span>
                </div>
              )
            })}
            {stats.applied_today > 0 && (
              <div style={{
                background: '#052e16', border: `1px solid ${C.green}44`,
                borderRadius: 12, padding: '10px 18px',
                display: 'flex', alignItems: 'center', gap: 8,
              }}>
                <span style={{ fontSize: 13, color: C.green }}>
                  ✓ {stats.applied_today} applied today
                </span>
              </div>
            )}
          </div>
        )}

        {/* ── Filters bar ── */}
        <div style={{
          background: C.surface, border: `1px solid ${C.border}`,
          borderRadius: 16, padding: '16px 20px',
          display: 'flex', gap: 12, alignItems: 'center',
          flexWrap: 'wrap', marginBottom: 24,
        }}>
          {/* search */}
          <input
            placeholder="Search title or company…"
            value={search}
            onChange={e => setSearch(e.target.value)}
            style={{
              flex: 1, minWidth: 200,
              padding: '10px 14px', borderRadius: 10,
              background: C.card, border: `1px solid ${C.border}`,
              color: C.text, fontSize: 13, outline: 'none',
            }}
          />

          {/* status filter */}
          <select value={filterStatus}
            onChange={e => setFilterStatus(e.target.value)}
            style={selSt}>
            <option value="all">All statuses</option>
            {Object.entries(STATUS_META).map(([k, v]) => (
              <option key={k} value={k}>{v.label}</option>
            ))}
          </select>

          {/* source filter */}
          <select value={filterSource}
            onChange={e => setFilterSource(e.target.value)}
            style={selSt}>
            <option value="all">All sources</option>
            <option value="careers_page">Careers pages</option>
            <option value="linkedin">LinkedIn</option>
            <option value="naukri">Naukri</option>
          </select>

          {/* min score */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span style={{ fontSize: 12, color: C.muted, whiteSpace: 'nowrap' }}>
              Min score
            </span>
            <input type="range" min={0} max={100} step={5}
              value={minScore}
              onChange={e => setMinScore(+e.target.value)}
              style={{ width: 90, accentColor: C.purple }}
            />
            <span style={{ fontSize: 12, color: C.text, width: 30 }}>
              {minScore > 0 ? `${minScore}%` : 'off'}
            </span>
          </div>

          {/* clear */}
          {(filterStatus !== 'all' || filterSource !== 'all'
            || search || minScore > 0) && (
            <button onClick={() => {
              setFilterStatus('all')
              setFilterSource('all')
              setSearch('')
              setMinScore(0)
            }} style={{
              padding: '8px 14px', borderRadius: 8, border: 'none',
              background: C.muted + '33', color: C.sub,
              fontSize: 12, cursor: 'pointer',
            }}>
              Clear
            </button>
          )}
        </div>

        {/* ── Jobs table ── */}
        {loading ? (
          <div style={{ textAlign: 'center', padding: '60px 0', color: C.muted }}>
            Loading jobs…
          </div>
        ) : jobs.length === 0 ? (
          <div style={{
            textAlign: 'center', padding: '80px 0', color: C.muted,
            background: C.surface, borderRadius: 20,
            border: `1px solid ${C.border}`,
          }}>
            <div style={{ fontSize: 40, marginBottom: 16 }}>🔍</div>
            <p style={{ margin: 0, fontSize: 16 }}>No jobs found</p>
            <p style={{ margin: '8px 0 0', fontSize: 13 }}>
              {filterStatus !== 'all' || filterSource !== 'all' || search
                ? 'Try adjusting your filters'
                : 'Start the agent from the Dashboard to discover jobs'}
            </p>
          </div>
        ) : (
          <div style={{
            background: C.surface, border: `1px solid ${C.border}`,
            borderRadius: 20, overflow: 'hidden',
          }}>
            {/* table header */}
            <div style={{
              display: 'grid',
              gridTemplateColumns: '2fr 1.4fr 1fr 0.8fr 0.8fr 100px',
              padding: '12px 20px',
              background: C.card,
              borderBottom: `1px solid ${C.border}`,
              fontSize: 11, fontWeight: 600,
              color: C.muted, textTransform: 'uppercase', letterSpacing: '0.07em',
            }}>
              <span>Role / Company</span>
              <span>Location</span>
              <span>Source</span>
              <span>Score</span>
              <span>Status</span>
              <span style={{ textAlign: 'right' }}>Actions</span>
            </div>

            {/* rows */}
            {jobs.map((job, i) => {
              const sm  = STATUS_META[job.status]  || STATUS_META.discovered
              const src = SOURCE_META[job.source]  || SOURCE_META.unknown
              const isLast = i === jobs.length - 1

              return (
                <div key={job.id}
                  onClick={() => setSelected(job)}
                  style={{
                    display: 'grid',
                    gridTemplateColumns: '2fr 1.4fr 1fr 0.8fr 0.8fr 100px',
                    padding: '16px 20px',
                    alignItems: 'center',
                    borderBottom: isLast ? 'none' : `1px solid ${C.border}22`,
                    cursor: 'pointer',
                    transition: 'background 0.15s',
                  }}
                  onMouseEnter={e => e.currentTarget.style.background = C.card}
                  onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
                >
                  {/* role + company */}
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 3 }}>
                      {job.title}
                    </div>
                    <div style={{ fontSize: 12, color: C.sub }}>{job.company}</div>
                  </div>

                  {/* location */}
                  <div style={{ fontSize: 13, color: C.sub }}>
                    {job.location || '—'}
                  </div>

                  {/* source badge */}
                  <div>
                    <Badge label={src.label} color={src.color} bg={`${src.color}22`} />
                  </div>

                  {/* score ring */}
                  <div><ScoreRing score={job.match_score} /></div>

                  {/* status badge */}
                  <div>
                    <Badge label={sm.label} color={sm.color} bg={sm.bg} />
                  </div>

                  {/* actions */}
                  <div style={{
                    display: 'flex', gap: 6, justifyContent: 'flex-end',
                  }}
                    onClick={e => e.stopPropagation()}>
                    {/* retry button — only for failed/skipped */}
                    {(job.status === 'failed' || job.status === 'skipped') && (
                      <button
                        title="Retry"
                        onClick={e => handleRetry(e, job.id)}
                        style={iconBtnSt('#065f46', C.green)}>
                        ↺
                      </button>
                    )}
                    {/* open link */}
                    {job.apply_url && (
                      <a href={job.apply_url} target="_blank" rel="noreferrer"
                        style={{ ...iconBtnSt('#0c1a2e', C.blue),
                          textDecoration: 'none', display: 'flex',
                          alignItems: 'center', justifyContent: 'center' }}>
                        ↗
                      </a>
                    )}
                    {/* delete */}
                    <button
                      title="Delete"
                      onClick={e => handleDelete(e, job.id)}
                      style={iconBtnSt('#1f0707', C.red)}>
                      ✕
                    </button>
                  </div>
                </div>
              )
            })}
          </div>
        )}

        {/* row count */}
        {!loading && jobs.length > 0 && (
          <p style={{ marginTop: 14, fontSize: 12, color: C.muted, textAlign: 'right' }}>
            Showing {jobs.length} jobs
          </p>
        )}
      </div>

      {/* ── Detail modal ── */}
      {selected && (
        <JobModal
          job={selected}
          onClose={() => setSelected(null)}
          onStatusChange={handleStatusChange}
        />
      )}
    </div>
  )
}

// ── shared micro-styles ───────────────────────────────────────────
const labelSt = {
  display: 'block',
  marginBottom: 6,
  fontSize: 11,
  fontWeight: 600,
  color: '#64748b',
  textTransform: 'uppercase',
  letterSpacing: '0.07em',
}

const selSt = {
  padding: '10px 14px',
  borderRadius: 10,
  background: '#1e293b',
  border: '1px solid #334155',
  color: '#f1f5f9',
  fontSize: 13,
  outline: 'none',
}

const iconBtnSt = (bg, color) => ({
  width: 28, height: 28,
  borderRadius: 7,
  border: `1px solid ${color}44`,
  background: bg,
  color,
  fontSize: 14,
  cursor: 'pointer',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  fontWeight: 700,
  lineHeight: 1,
})