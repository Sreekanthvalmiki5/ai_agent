import { useState } from 'react'
import { setupProfile } from '../api/profile'

export default function Profile() {
  const [form, setForm] = useState({
    name: '',
    email: '',
    phone: '',
    skills: '',
    target_roles: '',
    experience_years: 3,
  })

  const [resume, setResume] = useState(null)
  const [photo, setPhoto] = useState(null)
  const [status, setStatus] = useState('')

  const handleSubmit = async () => {
    if (!resume) {
      return setStatus('Please upload your resume PDF')
    }

    setStatus('Saving...')

    const fd = new FormData()

    fd.append(
      'profile_data',
      JSON.stringify({
        ...form,
        user_id: 'user_1',
        skills: form.skills.split(',').map(s => s.trim()),
        target_roles: form.target_roles
          .split(',')
          .map(s => s.trim()),
      })
    )

    fd.append('resume', resume)

    if (photo) {
      fd.append('photo', photo)
    }

    try {
      await setupProfile(fd)
      setStatus('Profile saved successfully!')
    } catch (e) {
      setStatus('Error: ' + e.message)
    }
  }

  return (
    <div
      style={{
        minHeight: '100vh',
        background: '#0f172a',
        padding: '40px',
        color: 'white',
        fontFamily: 'Arial',
      }}
    >
      <div
        style={{
          maxWidth: '800px',
          margin: '0 auto',
          background: '#111827',
          borderRadius: '24px',
          padding: '40px',
          border: '1px solid #1f2937',
          boxShadow: '0 10px 30px rgba(0,0,0,0.25)',
        }}
      >
        {/* Header */}
        <div style={{ marginBottom: '35px' }}>
          <h1
            style={{
              margin: 0,
              fontSize: '34px',
              fontWeight: 'bold',
            }}
          >
            Your Profile
          </h1>

          <p
            style={{
              color: '#94a3b8',
              marginTop: '10px',
            }}
          >
            Configure your resume, skills and target roles
          </p>
        </div>

        {/* Basic Fields */}
        {[
          ['name', 'Full Name', 'text'],
          ['email', 'Email Address', 'email'],
          ['phone', 'Phone Number', 'tel'],
        ].map(([key, label, type]) => (
          <div
            key={key}
            style={{
              marginBottom: '22px',
            }}
          >
            <label
              style={{
                display: 'block',
                marginBottom: '8px',
                color: '#cbd5e1',
                fontSize: '14px',
              }}
            >
              {label}
            </label>

            <input
              type={type}
              value={form[key]}
              onChange={(e) =>
                setForm(prev => ({
                  ...prev,
                  [key]: e.target.value,
                }))
              }
              style={inputStyle}
            />
          </div>
        ))}

        {/* Skills */}
        <div style={{ marginBottom: '22px' }}>
          <label style={labelStyle}>
            Skills
          </label>

          <input
            value={form.skills}
            onChange={(e) =>
              setForm(prev => ({
                ...prev,
                skills: e.target.value,
              }))
            }
            placeholder="Python, FastAPI, PostgreSQL, AWS"
            style={inputStyle}
          />
        </div>

        {/* Roles */}
        <div style={{ marginBottom: '22px' }}>
          <label style={labelStyle}>
            Target Roles
          </label>

          <input
            value={form.target_roles}
            onChange={(e) =>
              setForm(prev => ({
                ...prev,
                target_roles: e.target.value,
              }))
            }
            placeholder="Backend Engineer, SDE, AI Engineer"
            style={inputStyle}
          />
        </div>

        {/* Experience */}
        <div style={{ marginBottom: '30px' }}>
          <label style={labelStyle}>
            Years of Experience
          </label>

          <input
            type="number"
            min="0"
            max="30"
            value={form.experience_years}
            onChange={(e) =>
              setForm(prev => ({
                ...prev,
                experience_years: +e.target.value,
              }))
            }
            style={{
              ...inputStyle,
              width: '120px',
            }}
          />
        </div>

        {/* Resume Upload */}
        <div style={uploadBox}>
          <label style={uploadTitle}>
            Upload Resume (PDF)
          </label>

          <input
            type="file"
            accept=".pdf"
            onChange={(e) =>
              setResume(e.target.files[0])
            }
          />

          {resume && (
            <div
              style={{
                marginTop: '12px',
                color: '#22c55e',
                fontSize: '14px',
              }}
            >
              ✓ {resume.name}
            </div>
          )}
        </div>

        {/* Photo Upload */}
        <div style={uploadBox}>
          <label style={uploadTitle}>
            Profile Photo (Optional)
          </label>

          <input
            type="file"
            accept="image/*"
            onChange={(e) =>
              setPhoto(e.target.files[0])
            }
          />

          {photo && (
            <div
              style={{
                marginTop: '18px',
              }}
            >
              <img
                src={URL.createObjectURL(photo)}
                alt="preview"
                style={{
                  width: '90px',
                  height: '90px',
                  borderRadius: '50%',
                  objectFit: 'cover',
                  border: '3px solid #7c3aed',
                }}
              />
            </div>
          )}
        </div>

        {/* Submit */}
        <button
          onClick={handleSubmit}
          style={{
            width: '100%',
            marginTop: '20px',
            padding: '16px',
            border: 'none',
            borderRadius: '14px',
            background: '#7c3aed',
            color: 'white',
            fontSize: '16px',
            fontWeight: 'bold',
            cursor: 'pointer',
            boxShadow: '0 8px 24px rgba(124,58,237,0.35)',
          }}
        >
          Save Profile & Resume
        </button>

        {/* Status */}
        {status && (
          <div
            style={{
              marginTop: '22px',
              padding: '14px',
              borderRadius: '12px',
              background: status.startsWith('Error')
                ? '#450a0a'
                : '#052e16',

              color: status.startsWith('Error')
                ? '#f87171'
                : '#4ade80',

              fontSize: '14px',
            }}
          >
            {status}
          </div>
        )}
      </div>
    </div>
  )
}

const inputStyle = {
  width: '100%',
  padding: '14px',
  borderRadius: '14px',
  border: '1px solid #334155',
  background: '#1e293b',
  color: 'white',
  fontSize: '15px',
  outline: 'none',
  boxSizing: 'border-box',
}

const labelStyle = {
  display: 'block',
  marginBottom: '8px',
  color: '#cbd5e1',
  fontSize: '14px',
}

const uploadBox = {
  marginBottom: '24px',
  padding: '22px',
  borderRadius: '16px',
  background: '#1e293b',
  border: '1px dashed #475569',
}

const uploadTitle = {
  display: 'block',
  marginBottom: '12px',
  fontSize: '15px',
  color: '#cbd5e1',
}