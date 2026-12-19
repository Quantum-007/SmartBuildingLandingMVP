import { Link, useLocation } from 'react-router-dom'
import { Building2, Zap, Home, LayoutDashboard } from 'lucide-react'

const links = [
  { href: '/owner', label: 'Overview', icon: LayoutDashboard },
  { href: '/owner/energy', label: 'Energy Management', icon: Zap },
  { href: '/owner/neighborhood', label: 'Maryland Microgrid', icon: Home },
  { href: '/owner/simulation', label: 'Building Simulation', icon: Building2 },
]

export default function OwnerNav() {
  const location = useLocation()

  return (
    <div className="bg-white border-b border-gray-200">
      <div className="px-6 py-3 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex items-center gap-3">
          <Link to="/" className="flex items-center gap-2">
            <div className="p-2 rounded-xl bg-gradient-to-br from-blue-600 to-purple-600">
              <Building2 className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="text-sm font-bold text-gray-900">QuantumEstate</div>
              <div className="text-xs text-gray-500">Maryland campus operations</div>
            </div>
          </Link>
        </div>
        <nav className="flex flex-wrap gap-2" aria-label="Owner navigation">
          {links.map((link) => {
            const Icon = link.icon
            const active = link.href === '/owner'
              ? location.pathname === '/owner'
              : location.pathname.startsWith(link.href)
            return (
              <Link
                key={link.href}
                to={link.href}
                className={`inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  active ? 'bg-gray-900 text-white' : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                }`}
              >
                <Icon className="w-4 h-4" />
                {link.label}
              </Link>
            )
          })}
        </nav>
      </div>
    </div>
  )
}
