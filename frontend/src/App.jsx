import {
  BrowserRouter,
  Routes,
  Route,
  Link,
  useLocation
} from 'react-router-dom'

import Dashboard from './pages/Dashboard'
import Profile from './pages/Profile'
import Companies from './pages/Companies'
import Jobs      from './pages/Jobs'    

function Navbar() {
  const location = useLocation()

  const links = [
    { path: '/', label: 'Dashboard' },
     { path: '/jobs',      label: 'Jobs' },
    { path: '/profile', label: 'Profile' },
    { path: '/companies', label: 'Companies' },
  ]

  return (
    <nav
      style={{
        position: 'sticky',
        top: 0,
        zIndex: 100,
        background: '#020617',
        borderBottom: '1px solid #1e293b',
        padding: '18px 40px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        boxShadow: '0 4px 20px rgba(0,0,0,0.25)',
      }}
    >
      {/* Logo */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '12px',
        }}
      >
        <div
          style={{
            width: '42px',
            height: '42px',
            borderRadius: '12px',
            background:
              'linear-gradient(135deg,#7c3aed,#3b82f6)',

            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'white',
            fontWeight: 'bold',
            fontSize: '18px',
            boxShadow: '0 6px 20px rgba(124,58,237,0.45)',
          }}
        >
          AI
        </div>

        <div>
          <div
            style={{
              color: 'white',
              fontWeight: 'bold',
              fontSize: '18px',
            }}
          >
            Job Agent
          </div>

          <div
            style={{
              color: '#94a3b8',
              fontSize: '12px',
            }}
          >
            Automated Applications
          </div>
        </div>
      </div>

      {/* Links */}
      <div
        style={{
          display: 'flex',
          gap: '14px',
        }}
      >
        {links.map(link => {
          const active =
            location.pathname === link.path

          return (
            <Link
              key={link.path}
              to={link.path}
              style={{
                textDecoration: 'none',
                padding: '10px 18px',
                borderRadius: '12px',

                background: active
                  ? 'linear-gradient(135deg,#7c3aed,#3b82f6)'
                  : 'transparent',

                color: active
                  ? 'white'
                  : '#cbd5e1',

                fontWeight: active
                  ? 'bold'
                  : '500',

                transition: '0.25s',
              }}
            >
              {link.label}
            </Link>
          )
        })}
      </div>
    </nav>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <div
        style={{
          minHeight: '100vh',
          background:
            'linear-gradient(to bottom,#020617,#0f172a)',
        }}
      >
        <Navbar />

        <Routes>
          <Route
            path="/"
            element={<Dashboard />}
          />

          <Route
            path="/profile"
            element={<Profile />}
          />

          <Route
            path="/companies"
            element={<Companies />}
          />
           <Route path="/jobs"      element={<Jobs />} />
        </Routes>
      </div>
    </BrowserRouter>
  )
}