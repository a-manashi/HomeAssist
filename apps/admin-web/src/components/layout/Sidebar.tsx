import { LayoutDashboard, Settings, Users } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import { cn } from '@/lib/utils'

const items = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/users', label: 'Users', icon: Users, disabled: true },
  { to: '/settings', label: 'Settings', icon: Settings, disabled: true },
]

export function Sidebar() {
  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-graphite-200 bg-white">
      <div className="border-b border-graphite-200 px-5 py-5">
        <p className="text-lg font-semibold text-brand-800">HomeAssist</p>
        <p className="text-xs text-graphite-500">Admin Console</p>
      </div>
      <nav className="flex flex-1 flex-col gap-1 p-3" aria-label="Admin">
        {items.map(({ to, label, icon: Icon, disabled }) => (
          <NavLink
            key={to}
            to={to}
            onClick={(event) => {
              if (disabled) event.preventDefault()
            }}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors',
                disabled && 'cursor-not-allowed opacity-50',
                isActive && !disabled
                  ? 'bg-brand-50 text-brand-800'
                  : 'text-graphite-600 hover:bg-graphite-50',
              )
            }
          >
            <Icon className="h-4 w-4" aria-hidden />
            {label}
            {disabled ? (
              <span className="ml-auto text-[10px] uppercase tracking-wide text-graphite-400">
                Later
              </span>
            ) : null}
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}
