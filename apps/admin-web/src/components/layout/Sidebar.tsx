import {
  Boxes,
  LayoutDashboard,
  MapPinned,
  PackagePlus,
  Tags,
  Users,
  Wrench,
} from 'lucide-react'
import { NavLink } from 'react-router-dom'
import { cn } from '@/lib/utils'

const items = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/users', label: 'Users', icon: Users, end: false },
  { to: '/catalog/categories', label: 'Categories', icon: Tags, end: false },
  {
    to: '/catalog/subcategories',
    label: 'Subcategories',
    icon: Boxes,
    end: false,
  },
  { to: '/catalog/services', label: 'Services', icon: Wrench, end: false },
  { to: '/catalog/pricing', label: 'Pricing', icon: PackagePlus, end: false },
  { to: '/catalog/addons', label: 'Add-ons', icon: PackagePlus, end: false },
  { to: '/catalog/areas', label: 'Service Areas', icon: MapPinned, end: false },
]

export function Sidebar() {
  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-graphite-200 bg-white">
      <div className="border-b border-graphite-200 px-5 py-5">
        <p className="text-lg font-semibold text-brand-800">HomeAssist</p>
        <p className="text-xs text-graphite-500">Admin Console</p>
      </div>
      <nav className="flex flex-1 flex-col gap-1 p-3" aria-label="Admin">
        {items.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors',
                isActive
                  ? 'bg-brand-50 text-brand-800'
                  : 'text-graphite-600 hover:bg-graphite-50',
              )
            }
          >
            <Icon className="h-4 w-4" aria-hidden />
            {label}
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}
