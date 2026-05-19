import { useEffect, useState } from 'react'
import { listCompanies, addCompany, deleteCompany } from '../api/companies'
import { startAgent } from '../api/agent'

const USER_ID = 'user_1'

export default function Companies() {
  const [companies, setCompanies] = useState([])
  const [newCo, setNewCo] = useState({
    name: '',
    careers_url: '',
    domain: '',
    tier: 'product'
  })

  const [discovering, setDiscovering] = useState(false)

  const load = () =>
    listCompanies(USER_ID).then(r => setCompanies(r.data))

  useEffect(() => {
    load()
  }, [])

  const handleDiscover = async () => {
    setDiscovering(true)
    await startAgent(USER_ID)

    setTimeout(() => {
      load()
      setDiscovering(false)
    }, 5000)
  }

  const handleAdd = async () => {
    await addCompany({
      ...newCo,
      user_id: USER_ID
    })

    setNewCo({
      name: '',
      careers_url: '',
      domain: '',
      tier: 'product'
    })

    load()
  }

  const handleDelete = async (id) => {
    await deleteCompany(id)
    load()
  }

  return (
    <div
      style={{
        maxWidth: '900px',
        margin: '40px auto',
        padding: '30px',
        background: '#111827',
        borderRadius: '16px',
        color: 'white',
        fontFamily: 'Arial'
      }}
    >
      {/* Header */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '25px'
        }}
      >
        <h1
          style={{
            margin: 0,
            fontSize: '28px'
          }}
        >
          Target Companies
        </h1>

        <button
          onClick={handleDiscover}
          disabled={discovering}
          style={{
            padding: '10px 18px',
            background: '#7c3aed',
            border: 'none',
            borderRadius: '10px',
            color: 'white',
            cursor: 'pointer',
            fontWeight: 'bold'
          }}
        >
          {discovering
            ? 'Discovering...'
            : 'Auto Discover'}
        </button>
      </div>

      {/* Form */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          gap: '12px',
          marginBottom: '25px',
          background: '#1f2937',
          padding: '20px',
          borderRadius: '14px'
        }}
      >
        <input
          placeholder="Company Name"
          value={newCo.name}
          onChange={(e) =>
            setNewCo(p => ({
              ...p,
              name: e.target.value
            }))
          }
          style={inputStyle}
        />

        <input
          placeholder="Careers URL"
          value={newCo.careers_url}
          onChange={(e) =>
            setNewCo(p => ({
              ...p,
              careers_url: e.target.value
            }))
          }
          style={inputStyle}
        />

        <input
          placeholder="Domain"
          value={newCo.domain}
          onChange={(e) =>
            setNewCo(p => ({
              ...p,
              domain: e.target.value
            }))
          }
          style={inputStyle}
        />

        <select
          value={newCo.tier}
          onChange={(e) =>
            setNewCo(p => ({
              ...p,
              tier: e.target.value
            }))
          }
          style={inputStyle}
        >
          <option value="product">Product</option>
          <option value="service">Service</option>
          <option value="startup">Startup</option>
        </select>

        <button
          onClick={handleAdd}
          style={{
            gridColumn: 'span 2',
            padding: '12px',
            background: '#2563eb',
            border: 'none',
            borderRadius: '10px',
            color: 'white',
            fontWeight: 'bold',
            cursor: 'pointer'
          }}
        >
          Add Company
        </button>
      </div>

      {/* Company List */}
      {companies.map(co => (
        <div
          key={co.id}
          style={{
            background: '#1f2937',
            padding: '18px',
            borderRadius: '14px',
            marginBottom: '12px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            border: '1px solid #374151'
          }}
        >
          <div>
            <h3
              style={{
                margin: 0,
                marginBottom: '6px'
              }}
            >
              {co.name}
            </h3>

            <p
              style={{
                margin: 0,
                fontSize: '13px',
                color: '#9ca3af'
              }}
            >
              {co.careers_url}
            </p>
          </div>

          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '10px'
            }}
          >
            <span
              style={{
                background: '#2563eb',
                padding: '5px 10px',
                borderRadius: '999px',
                fontSize: '12px'
              }}
            >
              {co.tier}
            </span>

            <span
              style={{
                background:
                  co.source === 'agent'
                    ? '#065f46'
                    : '#374151',

                padding: '5px 10px',
                borderRadius: '999px',
                fontSize: '12px'
              }}
            >
              {co.source}
            </span>

            <button
              onClick={() => handleDelete(co.id)}
              style={{
                background: '#dc2626',
                border: 'none',
                color: 'white',
                padding: '8px 12px',
                borderRadius: '8px',
                cursor: 'pointer'
              }}
            >
              Remove
            </button>
          </div>
        </div>
      ))}
    </div>
  )
}

const inputStyle = {
  padding: '12px',
  borderRadius: '10px',
  border: '1px solid #374151',
  background: '#111827',
  color: 'white',
  outline: 'none'
}