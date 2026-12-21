import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { Building2, Menu, X } from 'lucide-react'

const NAV_LINKS = [
  { to: '/product', label: 'Product' },
  { to: '/docs', label: 'Docs' },
  { to: '/features', label: 'Features' },
  { to: '/neighborhood', label: 'Maryland Microgrid' },
  { to: '/demo', label: 'Demo' },
  { to: '/contact', label: 'Contact' },
]

function navClass({ isActive }) {
  return isActive
    ? 'text-gray-900 font-medium'
    : 'text-gray-600 hover:text-gray-900 transition-colors'
}

export default function SiteHeader() {
  const [open, setOpen] = useState(false)

  return (
    <header className="border-b border-gray-100 bg-white sticky top-0 z-40">
      <div className="max-w-7xl mx-auto px-6 py-4">
        <div className="flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center space-x-3" onClick={() => setOpen(false)}>
            <div className="w-8 h-8 bg-gray-900 rounded-lg flex items-center justify-center">
              <Building2 className="w-5 h-5 text-white" />
            </div>
            <span className="text-xl font-semibold text-gray-900">QuantumEstate</span>
          </Link>
          <nav className="hidden md:flex items-center space-x-6" aria-label="Primary">
            {NAV_LINKS.map((link) => (
              <NavLink key={link.to} to={link.to} className={navClass}>
                {link.label}
              </NavLink>
            ))}
          </nav>
          <button
            type="button"
            className="md:hidden p-2 rounded-lg border border-gray-200 text-gray-700"
            aria-expanded={open}
            aria-label={open ? 'Close navigation' : 'Open navigation'}
            onClick={() => setOpen((value) => !value)}
          >
            {open ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
        {open && (
          <nav className="md:hidden mt-4 flex flex-col gap-3" aria-label="Mobile">
            {NAV_LINKS.map((link) => (
              <NavLink key={link.to} to={link.to} className={navClass} onClick={() => setOpen(false)}>
                {link.label}
              </NavLink>
            ))}
          </nav>
        )}
      </div>
    </header>
  )
}
