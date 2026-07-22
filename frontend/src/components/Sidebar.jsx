import React from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, Building2, FileText, LogOut, Flame, Users,
} from 'lucide-react'

const navItems = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/clients', icon: Building2, label: 'Clientes Elite' },
  { to: '/reports', icon: FileText, label: 'Relatórios' },
  { to: '/users', icon: Users, label: 'Usuários' },
]

export default function Sidebar({ user, onLogout }) {
  const navigate = useNavigate()

  return (
    <aside className="w-64 bg-sc-black-card border-r border-white/[0.06] flex flex-col shrink-0">
      {/* Logo */}
      <div className="p-6 border-b border-white/[0.06]">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-sc-red rounded-xl flex items-center justify-center">
            <Flame className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-wider">SALES<span className="font-black">CLUB</span></div>
            <div className="text-[10px] text-sc-gray tracking-widest uppercase">Intelligence</div>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-4 py-3 rounded-xl text-sm transition-all ${
                isActive
                  ? 'bg-sc-red/10 text-sc-red font-semibold'
                  : 'text-sc-gray hover:text-sc-white hover:bg-white/[0.04]'
              }`
            }
          >
            <Icon className="w-[18px] h-[18px]" />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* User */}
      <div className="p-4 border-t border-white/[0.06]">
        <div className="flex items-center justify-between">
          <div className="min-w-0">
            <div className="text-xs font-medium text-sc-white truncate">
              {user?.full_name}
            </div>
            <div className="text-[10px] text-sc-gray truncate">{user?.email}</div>
          </div>
          <button
            onClick={() => { onLogout(); navigate('/login') }}
            className="p-2 text-sc-gray hover:text-sc-red transition-colors rounded-lg hover:bg-white/[0.04]"
            title="Sair"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </aside>
  )
}
